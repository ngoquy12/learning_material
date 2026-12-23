"""Áp hệ thiết kế KS26 (cùng slide bài giảng) cho một trang bài đọc đã sinh.
Dùng: python apply_design.py reading.html --eyebrow "IT-301 · Session 01 · Lesson 02"
Chạy lại nhiều lần vẫn an toàn: phần đã áp được thay mới, không chồng thêm."""
import html as html_lib
import re, sys, pathlib

HERE = pathlib.Path(__file__).resolve().parent
CSS_PATH = HERE / "ks26_design.css"
if not CSS_PATH.exists():
    CSS_PATH = HERE.parent / "reference" / "ks26_design.css"

FONTS = ('<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800'
         '&family=JetBrains+Mono:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap" rel="stylesheet" />')

# Bảng màu "slate" và "sky" được thay bằng tông ấm của slide, nên mọi lớp Tailwind cũ tự đổi theo.
TW = ('<script>tailwind.config = { theme: { extend: { colors: { '
      'rikkei: { red: "#be111c", darkred: "#90000a" }, '
      'slate: { 50: "#fbf8f7", 100: "#f7f4f3", 200: "#e7dfde", 300: "#d6cccb", 400: "#a49b9c", 500: "#706b70", '
      '600: "#4d484c", 700: "#3a363a", 800: "#262428", 900: "#171719" }, '
      'sky: { 50: "#fdf3f2", 100: "#fbe9e8", 200: "#f3c9c6", 300: "#e9a29d", 400: "#d9625b", 500: "#be111c", '
      '600: "#a50f18", 700: "#8a0e16", 800: "#700b12", 900: "#5a0a0f" } }, '
      'fontFamily: { sans: ["Inter", "system-ui", "sans-serif"], montserrat: ["Space Grotesk", "Inter", "sans-serif"], '
      'display: ["Space Grotesk", "Inter", "sans-serif"], mono: ["JetBrains Mono", "monospace"] } } } };</script>')


def apply(html: str, eyebrow: str = "") -> str:
    """Nhận trang của md_to_reading_html.py và trang của pipeline (thẻ link, script viết trên nhiều dòng)."""
    css = CSS_PATH.read_text(encoding="utf-8")
    # Chỉ sửa <head> và khối tiêu đề, không đụng tới nội dung bài (bài về Tailwind, HTML có thể chứa chính các chuỗi này).
    head, sep, body = html.partition("</head>")
    head = re.sub(r'<link\s+href="https://fonts\.googleapis\.com/css2\?family=Inter[^"]*"\s+rel="stylesheet"\s*/>', lambda m: FONTS, head, count=1)
    head = re.sub(r'<script>\s*tailwind\.config\s*=.*?</script>', lambda m: TW, head, count=1, flags=re.S)
    head = re.sub(r'\s*<link\s+rel="stylesheet"\s+href="https://cdnjs\.cloudflare\.com/ajax/libs/highlight\.js/[^"]*/styles/[^"]*"\s*/>', '', head)
    head = re.sub(r'<style id="ks26-design">.*?</style>\n?', '', head, flags=re.S)
    if sep:
        head += f'<style id="ks26-design">\n{css}</style>\n'
    label = f'<div class="ks-eyebrow">{html_lib.escape(eyebrow, quote=False)}</div>' if eyebrow else ""
    body = re.sub(r'(<div\s+class="border-b border-slate-200 pb-6 mb-8">\s*)(?:<div class="ks-eyebrow">.*?</div>)?(<h1)',
                  lambda m: m.group(1) + label + m.group(2), body, count=1)
    return head + sep + body


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--eyebrow", default="", help='ví dụ: "IT-301 · Session 01 · Lesson 02"')
    a = ap.parse_args()
    for f in a.files:
        p = pathlib.Path(f)
        p.write_text(apply(p.read_text(encoding="utf-8"), a.eyebrow), encoding="utf-8")
        print("đã áp thiết kế:", p)
