"""Kiểm tra một bài đọc tiếng Trung (reading.html): cấu trúc, dấu thanh pinyin, chế độ sáng, từ cấm, nút nghe.

  python goi_ky_nang_hoc_lieu/skills/chinese_lesson_generator/scripts/check_chinese_reading.py reading.html --type ngu_am
  python goi_ky_nang_hoc_lieu/skills/chinese_lesson_generator/scripts/check_chinese_reading.py reading.html --type bai_khoa [--max-words 2000]

Lỗi (mã thoát 1): thiếu h1 hoặc h1 có tiền tố "Lesson 01 -"; thiếu khối "Sau bài này"; mục lục trỏ tới id không có;
ít hơn 5 mục h2 đánh số; thiếu phần tự kiểm tra bằng <details>; ký tự ▶ (cổng harness coi là emoji); bảng thiếu khung overflow-x-auto; pinyin ghi số thanh (ni3); bảng từ vựng thiếu cột pinyin
hoặc có hàng pinyin rỗng; quy tắc chế độ sáng bị vi phạm (prefers-color-scheme: dark, lớp dark:); emoji; thẻ [NOTE];
từ cấm (core/harness/text_rules.py khi chạy trong repo); cụm viện dẫn nguồn ("trên slide", "trong video"); nút thiếu type.
Cảnh báo: số câu tự kiểm tra khác 5; thiếu lang="zh-CN"; nút nghe không gọi giọng zh-CN hoặc thiếu lời nhắc tham khảo;
vượt số từ; chữ phồn thể thường gặp ngoài đoạn nói về phồn thể.

Script KHÔNG kiểm tra đúng sai của pinyin, số nét, nghĩa hay đáp án: phải đối chiếu tay với giáo trình.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from bs4 import BeautifulSoup

HERE = Path(__file__).resolve().parent
_REPO = next((p for p in [HERE, *HERE.parents] if (p / "core" / "harness" / "text_rules.py").exists()), None)
if _REPO is not None and str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))
try:  # chạy trong repo thì dùng danh sách chung; ngoài repo thì dùng bản dự phòng nhỏ
    from core.harness import text_rules as _tr
except Exception:  # pragma: no cover
    _tr = None

HANZI = re.compile(r"[一-鿿]")
# Chỉ các chữ có dấu thanh pinyin mà tiếng Việt không có (tiếng Việt đã dùng à á è é ì í ò ó ù ú).
TONE_MARKS = set("āǎēěīǐōǒūǔǖǘǚǜ")
PINYIN_TONE_DIGIT = re.compile(r"\b[a-züÜ]{1,6}[1-5]\b")
REFERRAL = ("trên slide", "ở slide", "trong slide", "trong video", "theo video", "theo bài giảng", "trong bài giảng",
            "theo lời giảng viên", "ở phần trên", "trong bài đọc")
# Một số chữ phồn thể hay gặp (chỉ để cảnh báo); đoạn nói về phồn thể được miễn.
TRADITIONAL = set("媽馬學們這個國時來說話對謝認識語漢說請問會幫從點開關門間")


def visible_text(soup: BeautifulSoup) -> str:
    for tag in soup(["script", "style"]):
        tag.decompose()
    return soup.get_text(" ", strip=True)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):  # Windows: console mặc định cp1252 không in được tiếng Việt
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("html")
    ap.add_argument("--type", choices=["ngu_am", "bai_khoa", "ngu_phap"], required=True)
    ap.add_argument("--max-words", type=int, default=2000, help="Ngưỡng cảnh báo số từ tiếng Việt (mặc định 2000)")
    args = ap.parse_args()

    raw = Path(args.html).read_text(encoding="utf-8")
    errors: list[str] = []
    warns: list[str] = []

    soup = BeautifulSoup(raw, "html.parser")
    style_and_script = " ".join(t.get_text() for t in soup(["style", "script"]))
    low_all = raw.lower()

    # --- chế độ sáng ---
    if re.search(r"prefers-color-scheme\s*:\s*dark", low_all):
        errors.append("Có prefers-color-scheme: dark; bài đọc chỉ dùng chế độ sáng.")
    if re.search(r'class="[^"]*\bdark:', raw):
        errors.append("Có lớp dark:*; bài đọc chỉ dùng chế độ sáng.")

    # --- tiêu đề ---
    h1 = soup.find("h1")
    if h1 is None:
        errors.append("Thiếu h1.")
    else:
        t = h1.get_text(" ", strip=True)
        if re.match(r"^(lesson|bài)\s*\d+\s*[-–:]", t, re.I):
            errors.append(f"h1 có tiền tố số bài: {t!r}.")
        if not HANZI.search(t):
            warns.append("h1 không có chữ Hán; bài tiếng Trung nên có tiêu đề chữ Hán dạng span đứng trước.")

    # --- khối mục tiêu ---
    if "sau bài này" not in raw.lower():
        errors.append('Thiếu khối "Sau bài này, bạn có thể:".')

    # --- mục h2 đánh số và mục lục ---
    h2s = [h.get_text(" ", strip=True) for h in soup.find_all("h2")]
    numbered = [h for h in h2s if re.match(r"^\d+\.\s", h)]
    min_sections = {"bai_khoa": 9, "ngu_am": 10}.get(args.type, 5)
    if len(numbered) < 5:
        errors.append(f"Chỉ có {len(numbered)} mục h2 đánh số (cần ít nhất 5).")
    elif len(numbered) < min_sections:
        warns.append(f"Có {len(numbered)} mục h2 đánh số; bài kiểu {args.type} trong khóa mẫu có {min_sections}.")
    ids = {el.get("id") for el in soup.find_all(id=True)}
    for a in soup.find_all("a", href=True):
        h = a["href"]
        if h.startswith("#") and len(h) > 1 and h[1:] not in ids:
            errors.append(f"Mục lục trỏ tới #{h[1:]} nhưng không có id đó.")
    if any(a.get("href") == "#" for a in soup.find_all("a")):
        errors.append('Có href="#".')

    # --- tự kiểm tra ---
    n_details = len(soup.find_all("details"))
    if n_details == 0:
        errors.append("Thiếu phần tự kiểm tra bằng <details> (5 câu).")
    elif n_details != 5:
        warns.append(f"Có {n_details} phần tử <details>; phần tự kiểm tra chuẩn có 5 câu.")

    # --- bảng pinyin / từ vựng ---
    for ti, table in enumerate(soup.find_all("table"), 1):
        head = [c.get_text(" ", strip=True).lower() for c in (table.find("tr").find_all(["th", "td"]) if table.find("tr") else [])]
        if "pinyin" in " ".join(head):
            pi = next(i for i, h in enumerate(head) if "pinyin" in h)
            for ri, row in enumerate(table.find_all("tr")[1:], 1):
                cells = row.find_all(["td", "th"])
                if len(cells) <= pi or not cells[pi].get_text(strip=True):
                    errors.append(f"Bảng {ti}, hàng {ri}: ô pinyin rỗng.")
        if any("vựng" in h or h == "từ" for h in head) and not any("pinyin" in h for h in head):
            errors.append(f"Bảng {ti} có cột từ nhưng thiếu cột pinyin.")

    # --- văn bản ---
    text = visible_text(BeautifulSoup(raw, "html.parser"))
    if PINYIN_TONE_DIGIT.search(text):
        errors.append(f"Pinyin ghi số thanh (ví dụ {PINYIN_TONE_DIGIT.search(text).group(0)!r}); dùng dấu thanh (nǐ).")
    if HANZI.search(text) and not any(ch in TONE_MARKS for ch in text):
        errors.append("Có chữ Hán nhưng không có chữ pinyin mang dấu thanh nào.")
    if not re.search(r'lang="zh', raw):
        warns.append('Không có lang="zh-CN" trên phần chữ Hán.')

    low = text.lower()
    for phrase in REFERRAL:
        if phrase in low:
            errors.append(f'Viện dẫn nguồn: "{phrase}".')

    if _tr is not None:
        for w in _tr.find_banned_words(text):
            errors.append(f'Từ cấm: "{w}".')
        if _tr.find_emoji(text):
            errors.append("Có emoji.")
        if _tr.find_bracket_tags(text):
            errors.append("Có thẻ ngoặc vuông viết hoa kiểu [NOTE].")
    else:
        if re.search("[\U0001F300-\U0001FAFF☀-➿]", text):
            errors.append("Có emoji.")
        if re.search(r"\[[A-ZÀ-Ỹ][A-ZÀ-Ỹ ]{1,19}\]", text):
            errors.append("Có thẻ ngoặc vuông viết hoa kiểu [NOTE].")

    # --- điều cổng harness của dự án bắt thêm ---
    if "▶" in text:
        errors.append("Có ký tự ▶ (cổng harness coi là emoji); dùng biểu tượng Phosphor (ph-bold ph-speaker-high) cho nút nghe.")
    for ti, table in enumerate(soup.find_all("table"), 1):
        if not any("overflow-x-auto" in " ".join(p.get("class", [])) for p in table.parents):
            errors.append(f"Bảng {ti} thiếu khung div.overflow-x-auto.")

    # --- nút ---
    for b in soup.find_all("button"):
        if not b.get("type"):
            errors.append(f"Nút thiếu type: {b.get_text(strip=True)[:30]!r}.")
    listen = [b for b in soup.find_all("button") if "nghe" in b.get_text(" ", strip=True).lower()]
    if listen:
        if "speechsynthesis" not in style_and_script.lower() or "zh" not in style_and_script.lower():
            warns.append("Có nút nghe nhưng script không gọi giọng đọc zh-CN (speechSynthesis).")
        if "tham khảo" not in low:
            warns.append('Có nút nghe dùng giọng trình duyệt nhưng thiếu lời nhắc "chỉ để tham khảo".')

    # --- chữ phồn thể ngoài đoạn nói về phồn thể ---
    if "phồn thể" not in low:
        trad = sorted({c for c in text if c in TRADITIONAL})
        if trad:
            warns.append("Chữ có thể là phồn thể ngoài đoạn nói về phồn thể: " + " ".join(trad))

    # --- số từ ---
    prose = HANZI.sub(" ", text)
    words = len(re.findall(r"[A-Za-zÀ-ỹ]+", prose))
    if words > args.max_words:
        warns.append(f"{words} từ (không tính chữ Hán), vượt ngưỡng {args.max_words}; bài đọc giới hạn 15 phút.")

    print(f"{args.html}: {len(numbered)} mục, {n_details} details, ~{words} từ")
    for e in errors:
        print("LỖI:", e)
    for w in warns:
        print("CẢNH BÁO:", w)
    if not errors:
        print("Đạt các kiểm tra tự động. Vẫn phải đối chiếu tay pinyin, số nét, nghĩa và đáp án với giáo trình.")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
