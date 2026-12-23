# Ghép, xếp vị trí đáp án, kiểm tra và xuất ngân hàng trắc nghiệm theo template import LMS.
# Cách dùng:
#   python kiem_trac_nghiem.py build <tag> <ra.xlsx> <a.json> [b.json ...]   ghép JSON nguồn rồi xuất xlsx + md
#   python kiem_trac_nghiem.py check <file.xlsx>                            chỉ kiểm tra một file đã có
# JSON nguồn: list {"topic","difficulty","content","correct","wrong":[3],"explanation"}.
# Quy tắc kiểm (chuẩn rikkei-hackathon-exam mục 8): 4 phương án, không trùng; đáp án đúng không dài nhất
# và không quá 1,6 lần trung bình nhiễu; câu hỏi kết thúc bằng ? hoặc :; không có cụm cấm; vị trí đáp án
# chia đều, không quá 2 câu liên tiếp cùng vị trí; mọi ô văn bản lưu dạng chuỗi (không công thức, không ô lỗi).
import json
import random
import re
import sys
import zipfile

import openpyxl
from openpyxl.styles import Alignment, Font

HEADER = ["STT", "Content", "Image Url", "Audio Url", "Tag", "Explanation", "Difficulty",
          "Option 1", "Option 2", "Option 3", "Option 4", "Option 5", "Correct Answer"]
CUM_CAM = ["theo bài", "bài đọc", "trong bài", "được nêu", "nhắc tới", "nhắc đến", "đề cập", "case study",
           "bài giảng", "tất cả đều", "cả a và b", "không đáp án nào", "không có đáp án", "khấu hao",
           "nhé", "hãy cùng", "khám phá", "tuyệt vời", "thú vị là", "gotcha", "bẫy"]


def loi_cau(q):
    loi = []
    noi = q["content"].rstrip()
    if not (noi.endswith("?") or noi.endswith(":")):
        loi.append("câu hỏi không kết thúc bằng ? hoặc :")
    pa = [q["correct"]] + list(q["wrong"])
    if len(pa) != 4 or len(set(p.strip().lower() for p in pa)) != 4:
        loi.append("không đủ 4 phương án khác nhau")
    dai = [len(p) for p in q["wrong"]]
    if len(q["correct"]) > max(dai):
        loi.append("đáp án đúng dài nhất")
    if len(q["correct"]) > 1.6 * sum(dai) / len(dai):
        loi.append("đáp án đúng dài hơn 1,6 lần trung bình nhiễu")
    if len(q["correct"]) > 6 and q["correct"].lower() in noi.lower():
        loi.append("lộ nguyên văn đáp án trong câu hỏi")
    toan_bo = " ".join([noi, q.get("explanation", "")] + pa).lower()
    for c in CUM_CAM:
        if re.search(r"(?<!\w)" + re.escape(c) + r"(?!\w)", toan_bo):
            loi.append("có cụm cấm: " + c)
    if q.get("difficulty") not in ("EASY", "MEDIUM", "HARD"):
        loi.append("Difficulty sai")
    return loi


def xep_vi_tri(n, seed=301):
    """Dãy vị trí 1..4 chia đều, không quá 2 vị trí liên tiếp giống nhau."""
    rnd = random.Random(seed)
    while True:
        tui = [1, 2, 3, 4] * (n // 4) + [1, 2, 3, 4][: n % 4]
        rnd.shuffle(tui)
        kq = []
        ok = True
        while tui:
            chon = [v for v in tui if not (len(kq) >= 2 and kq[-1] == kq[-2] == v)]
            if not chon:
                ok = False
                break
            v = rnd.choice(chon)
            tui.remove(v)
            kq.append(v)
        if ok:
            return kq


def build(tag, ra, nguon):
    cau = []
    for f in nguon:
        cau += json.load(open(f, encoding="utf-8"))
    cau.sort(key=lambda q: (q["topic"], ["EASY", "MEDIUM", "HARD"].index(q["difficulty"])))
    tong_loi = 0
    for i, q in enumerate(cau, 1):
        for l in loi_cau(q):
            print(f"Câu {i} ({q['topic']}): {l}")
            tong_loi += 1
    vi_tri = xep_vi_tri(len(cau))
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Trắc nghiệm"
    ws.append(HEADER)
    md = [f"# Ngân hàng trắc nghiệm ({len(cau)} câu, tag {tag})", ""]
    for i, (q, v) in enumerate(zip(cau, vi_tri), 1):
        pa = list(q["wrong"])
        pa.insert(v - 1, q["correct"])
        ws.append([i, q["content"], None, None, tag, q["explanation"], q["difficulty"]] + pa + [None, str(v)])
        md += [f"## Câu {i} – {q['topic']} – {q['difficulty']}", "", q["content"], ""]
        md += [f"{'*' if k + 1 == v else '-'} {k + 1}. {p}" for k, p in enumerate(pa)]
        md += ["", f"Đáp án: {v}. Giải thích: {q['explanation']}", ""]
    for row in ws.iter_rows(min_row=2):
        for c in row:
            if c.value is not None and c.column != 1:
                c.data_type = "s"
            c.alignment = Alignment(wrap_text=True, vertical="top")
    for c in ws[1]:
        c.font = Font(bold=True)
    for col, w in zip("ABCDEFGHIJKLM", [6, 60, 10, 10, 14, 50, 10, 30, 30, 30, 30, 10, 10]):
        ws.column_dimensions[col].width = w
    wb.save(ra)
    with open(ra.rsplit(".", 1)[0] + ".md", "w", encoding="utf-8") as f:
        f.write("\n".join(md))
    print(f"Đã ghi {ra} ({len(cau)} câu); lỗi nội dung: {tong_loi}")
    check(ra)


def check(path):
    wb = openpyxl.load_workbook(path)
    ws = wb["Trắc nghiệm"]
    assert [c.value for c in ws[1]] == HEADER, "sai tiêu đề cột"
    vt = []
    loi = 0
    for r in ws.iter_rows(min_row=2, values_only=True):
        q = {"content": r[1], "explanation": r[5], "difficulty": r[6]}
        dung = int(r[12])
        pa = list(r[7:11])
        q["correct"] = pa[dung - 1]
        q["wrong"] = [p for k, p in enumerate(pa) if k != dung - 1]
        for l in loi_cau(q):
            print(f"Câu {r[0]}: {l}")
            loi += 1
        vt.append(dung)
    dem = {k: vt.count(k) for k in (1, 2, 3, 4)}
    chuoi = max(len(m.group(0)) for m in re.finditer(r"(\d)\1*", "".join(map(str, vt))))
    with zipfile.ZipFile(path) as z:
        xml = "".join(z.read(n).decode("utf-8") for n in z.namelist() if n.startswith("xl/worksheets/"))
    co_cong_thuc = "<f>" in xml or 't="e"' in xml
    print(f"Kiểm tra {path}: {len(vt)} câu; vị trí đáp án {dem}; dài nhất cùng vị trí liên tiếp {chuoi}; "
          f"ô công thức/lỗi: {'CÓ' if co_cong_thuc else 'không'}; lỗi nội dung {loi}")
    return loi == 0 and chuoi <= 2 and not co_cong_thuc


if __name__ == "__main__":
    if sys.argv[1] == "build":
        build(sys.argv[2], sys.argv[3], sys.argv[4:])
    else:
        sys.exit(0 if check(sys.argv[2]) else 1)
