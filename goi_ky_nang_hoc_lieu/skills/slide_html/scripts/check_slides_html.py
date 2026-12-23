"""Kiểm tra slides.html (bài giảng chiếu trên lớp): vừa khung, lỗi console, phong cách bị cấm, cỡ chữ.

  python goi_ky_nang_hoc_lieu/skills/slide_html/scripts/check_slides_html.py slides.html [--viewports 1366x768,1920x1080,1280x720]
                                                         [--shots thư_mục_ảnh] [--clicks 15]

Với từng độ phân giải: kích hoạt lần lượt từng slide bằng go(i), đo chiều cao nội dung so với khung (tràn DỌC
là lỗi hay gặp nhất), bấm thử các nút trong slide và đo lại sau mỗi lần bấm. Cần Playwright và Chrome.
Mã thoát 1 nếu có LỖI.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import List

HERE = Path(__file__).resolve().parent
_REPO = next((p for p in [HERE, *HERE.parents] if (p / "core" / "harness" / "text_rules.py").exists()), None)
if _REPO is not None and str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))
try:
    from core.code_style import find_non_english_identifiers_in_html  # noqa: E402
    from core.harness.text_rules import (  # noqa: E402
        find_all_caps, find_banned_words, find_bracket_tags, find_emoji,
    )
    from core.harness.runners.browser import (  # noqa: E402,F401
        CHROME_PATHS, CLICKABLE_JS, MEASURE_JS, SMALL_FONT_JS, TOLERANCE_PX, ToolUnavailable, measure_slides,
    )
except ImportError as _exc:
    raise SystemExit(f"Không nạp được core.harness ({_exc}): chạy script bên trong kho dự án.")

# Nguồn DUY NHẤT của các ngưỡng và kiểm tĩnh slides.html: cổng core/harness/gates/slide_html.py gọi lại các hàm dưới đây.
BANNED_STYLE = ["backdrop-filter", "linear-gradient", "radial-gradient", "glass-card", "gradient-text",
                "animate-pulse", "animate-bounce", "blur(", "neon"]
MIN_FONT_ERROR_PX = 16  # nhãn tối thiểu 16px (lỗi dưới ngưỡng); chữ nội dung nên từ 18px (khung đã đặt sẵn)
SLIDE_COUNT_RANGE = (15, 20)  # AGENTS.md: 15-20 slide mỗi buổi
_PLACEHOLDER_RE = re.compile(r"\{\{\s*[\w.\-]+\s*\}\}")
_HREF_HASH_RE = re.compile(r"""href\s*=\s*["']#["']""")
_UPPERCASE_CSS_RE = re.compile(r"text-transform\s*:\s*uppercase", re.I)


def _soup_without(html: str, names: List[str]):
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    if names:
        for tag in soup.find_all(names):
            tag.decompose()
    return soup


def _visible_text(html: str, drop: List[str]) -> str:
    return _soup_without(html, drop).get_text(" ")


def slide_count_warning(total: int):
    low, high = SLIDE_COUNT_RANGE
    if low <= total <= high:
        return None
    return (f"{total} slide; AGENTS.md quy định {low}-{high} slide mỗi buổi "
            f"(buổi nhiều lesson có thể nhiều hơn, cần lý do)")


def static_errors(html: str) -> List[str]:
    """Các lỗi tĩnh của slides.html (không cần trình duyệt). Cổng harness và script cùng dùng hàm này."""
    out: List[str] = []
    if _PLACEHOLDER_RE.search(str(_soup_without(html, ["pre", "code", "script"]))):
        out.append("Còn chỗ giữ chỗ {{...}} chưa thay")
    if _HREF_HASH_RE.search(str(_soup_without(html, ["pre", "code"]))):
        out.append('Có thẻ <a href="#">')
    for token in BANNED_STYLE:
        if token in html:
            out.append(f"Có phong cách bị cấm '{token}' (kính mờ, gradient, hoạt ảnh nhấp nháy)")
    prose = _visible_text(html, ["script", "style", "pre", "code"])
    visible = _visible_text(html, ["script", "style"])
    if find_emoji(visible):
        out.append("Có emoji hoặc ký tự biểu tượng trong nội dung")
    for word in find_banned_words(visible):
        out.append(f"Có từ bị cấm '{word}'")
    for tag in sorted(set(find_bracket_tags(prose))):
        out.append(f"Có thẻ ngoặc vuông kiểu {tag}")
    caps = find_all_caps(prose)
    classes = {c for el in _soup_without(html, []).find_all(class_=True) for c in el.get("class", [])}
    if caps or _UPPERCASE_CSS_RE.search(html) or "uppercase" in classes:
        shown = f": {caps[0]}" if caps else " (text-transform: uppercase hoặc lớp uppercase)"
        out.append(f"Có chữ IN HOA hiển thị{shown}; nhãn viết hoa chữ đầu câu")
    bad_names = find_non_english_identifiers_in_html(html, any_pre=True)
    if bad_names:
        out.append(
            "Mã nguồn trong slide đặt tên biến/hàm bằng tiếng Việt: " + ", ".join(f"`{n}`" for n in bad_names[:12])
            + ". Định danh phải bằng tiếng Anh đúng quy ước ngôn ngữ."
        )
    out += quiz_answer_errors(html)
    return out


def quiz_answer_errors(html: str) -> List[str]:
    """Slide câu hỏi nhanh (nút gọi quizPick) phải có `data-correct` là một chữ cái phương án của chính slide đó."""
    out: List[str] = []
    soup = _soup_without(html, [])
    for el in soup.find_all(attrs={"data-correct": True}):
        letters = sorted(set(re.findall(r"quizPick\([^)]*,\s*'([A-Z])'\)", str(el))))
        correct = str(el.get("data-correct") or "").strip()
        if letters and correct not in letters:
            name = el.get("id") or "?"
            out.append(f"Slide câu hỏi `{name}`: data-correct='{correct}' không phải một phương án ({', '.join(letters)}); "
                       "chọn đúng sẽ vẫn báo sai. Ghi rõ chữ cái đáp án đúng trong dòng đáp án của outline")
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("html")
    parser.add_argument("--viewports", default="1366x768,1920x1080,1280x720")
    parser.add_argument("--shots", default=None, help="Thư mục lưu ảnh từng slide ở độ phân giải đầu tiên")
    parser.add_argument("--clicks", type=int, default=15, help="Số nút tối đa bấm thử mỗi slide")
    args = parser.parse_args()

    path = Path(args.html).resolve()
    source = path.read_text(encoding="utf-8", errors="replace")
    errors: List[str] = []
    warnings: List[str] = []

    # --- kiểm tĩnh (cùng hàm với cổng harness) ---
    errors.extend(static_errors(source))

    viewports = [tuple(map(int, v.lower().split("x"))) for v in args.viewports.split(",")]
    shots_dir = Path(args.shots) if args.shots else None
    if shots_dir:
        shots_dir.mkdir(parents=True, exist_ok=True)
        for old in shots_dir.glob("slide_*.png"):
            old.unlink()

    try:
        m = measure_slides(path, viewports=viewports, clicks=args.clicks, shots_dir=shots_dir)
    except ToolUnavailable as exc:
        raise SystemExit(f"Không đo được slide: {exc}")
    total = m["slides"]
    small = {k: v for k, v in m["font_sizes"].items() if float(k) < MIN_FONT_ERROR_PX}
    if small:
        errors.append(f"Chữ nhỏ hơn {MIN_FONT_ERROR_PX}px: " + ", ".join(f"{k}px x{v}" for k, v in sorted(small.items())))
    if not m["has_go"]:
        errors.append("không có hàm go(i) để chuyển slide")
    for w, h in viewports:
        tag = f"{w}x{h}"
        for o in m["horizontal_overflow"]:
            if o["viewport"] == tag:
                errors.append(f"[{tag}] slide {o['slide']}: tràn ngang")
        seen = [o for o in m["slide_overflow"] if o["viewport"] == tag]
        if seen:
            detail = ", ".join(f"slide {o['slide']} (+{o['over_px']}px, {o['state']})" for o in seen[:12])
            more = "" if len(seen) <= 12 else f" và {len(seen) - 12} slide khác"
            errors.append(f"[{tag}] {len(seen)}/{total} slide tràn dọc: {detail}{more}")
        for msg in m["console_errors"]:
            if msg.startswith(f"[{tag}] "):
                errors.append(f"[{tag}] lỗi console: {msg[len(tag) + 3:]}")

    count_warning = slide_count_warning(total)
    if count_warning:
        warnings.append(count_warning)

    if shots_dir:
        try:
            from PIL import Image
            files = sorted(shots_dir.glob("slide_*.png"))
            for k in range(0, len(files), 6):
                group = files[k:k + 6]
                rows = (len(group) + 1) // 2
                sheet = Image.new("RGB", (1600, 450 * rows), "white")
                for j, f in enumerate(group):
                    sheet.paste(Image.open(f).convert("RGB").resize((800, 450)), ((j % 2) * 800, (j // 2) * 450))
                out = shots_dir / f"sheet_{k // 6 + 1}.png"
                sheet.save(out)
                print("ẢNH", out)
        except Exception as exc:  # noqa: BLE001
            warnings.append(f"không ghép được ảnh: {exc}")

    print(f"Đã kiểm {total} slide ở {len(viewports)} độ phân giải.")
    for w in warnings:
        print("CẢNH BÁO", w)
    for e in errors:
        print("LỖI", e)
    print(f"{len(errors)} lỗi, {len(warnings)} cảnh báo")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
