"""Ước lượng thời gian đọc một bài đọc KS26 từ reading.md (docs/ks26/KS26_AI_FIRST.md mục 1A).

    python dem_thoi_luong.py <reading.md> [<reading.md> ...] [--first]

Cách đếm (chốt 2026-11-05):
  - Từ văn bản: mọi cụm có chữ hoặc số, KHÔNG tính khối mã (```...```), khối kết quả, chú thích HTML,
    đường dẫn URL và ký hiệu Markdown. Bảng, tiêu đề, câu tự kiểm tra, khối "Học cùng AI" có tính.
  - Dòng mã: dòng không trống trong các khối mã (khung chạy, mã tĩnh, mã sai, lệnh terminal, cấu hình,
    kết quả ghi lại); không tính khối kết quả `text`.
  - Dòng công thức (hồ sơ toan_du_lieu): mỗi dòng không trống trong khối công thức hiển thị `$$ ... $$`
    tính như một dòng mã; khối công thức không tính vào số từ văn bản.
  - Thời gian ước lượng (sinh viên trung bình):
        từ văn bản / 150  +  dòng mã / 20  +  0,5 phút × số khung chạy  +  2 phút mô phỏng
  - Tiêu chí chính: thời gian ước lượng ≤ 15 phút (lesson đầu môn, có khối định hướng: ≤ 16 phút).
  - Văn bản: mục tiêu 1.000-1.300 từ, trần 1.400 (lesson đầu môn: trần 1.700). Tối đa 3 khung chạy, 1 mô phỏng.
Thoát mã 1 nếu có bài vượt giới hạn.
"""
import re
import sys
from pathlib import Path

WPM, LPM, SANDBOX_MIN, SIM_MIN, MAX_MIN = 150, 20, 0.5, 2.0, 15.0


def measure(md: str):
    sandboxes = len(re.findall(r"<!--\s*sandbox", md))
    has_sim = bool(re.search(r"^###\s*2\.4\.?\s", md, re.M))
    blocks = re.findall(r"^```([^\n]*)\n(.*?)^```", md, re.M | re.S)
    code_lines = sum(sum(1 for ln in body.split("\n") if ln.strip())
                     for lang, body in blocks if lang.strip() not in ("text", "txt", "output"))
    math_blocks = re.findall(r"^\$\$\s*\n?(.*?)\$\$\s*$", md, re.M | re.S)
    code_lines += sum(sum(1 for ln in body.split("\n") if ln.strip()) for body in math_blocks)
    prose = re.sub(r"^```[^\n]*\n.*?^```", " ", md, flags=re.M | re.S)
    prose = re.sub(r"^\$\$.*?\$\$\s*$", " ", prose, flags=re.M | re.S)
    prose = re.sub(r"<!--.*?-->", " ", prose, flags=re.S)
    prose = re.sub(r"\]\([^)]*\)", "]", prose)
    prose = re.sub(r"https?://\S+", " ", prose)
    words = len(re.findall(r"[0-9A-Za-zÀ-ỹĐđ_]+", prose))
    minutes = words / WPM + code_lines / LPM + SANDBOX_MIN * sandboxes + (SIM_MIN if has_sim else 0)
    return words, code_lines, sandboxes, has_sim, minutes


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    first = "--first" in sys.argv
    max_words, max_min = (1700, 16.0) if first else (1400, MAX_MIN)
    bad = 0
    for p in args:
        w, c, s, sim, m = measure(Path(p).read_text(encoding="utf-8"))
        issues = []
        if w > max_words:
            issues.append(f"văn bản {w} > {max_words} từ")
        if s > 3:
            issues.append(f"{s} khung chạy > 3")
        if m > max_min:
            issues.append(f"{m:.1f} phút > {max_min:.0f}")
        bad += bool(issues)
        note = " (trên mục tiêu 1.300)" if not first and 1300 < w <= max_words else ""
        print(f"{w:5d} từ{note} | {c:3d} dòng mã | {s} khung chạy | mô phỏng {'có' if sim else 'không'} | ~{m:4.1f} phút | "
              f"{'ĐẠT' if not issues else 'VƯỢT: ' + '; '.join(issues)} | {p}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
