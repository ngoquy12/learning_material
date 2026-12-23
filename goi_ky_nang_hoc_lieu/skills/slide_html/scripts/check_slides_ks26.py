"""Kiểm tra slide bài giảng trên lớp KS26 (khung ks26_slide_frame.html).

Dùng:
    python check_slides_ks26.py "<.../Bai giang tren lop/slides.html>" --shots "<thư mục ảnh>" \
        --forbid "Rikkei Learn,chị Lan,anh Hùng"

--forbid: tên nhân vật, bối cảnh, mã dữ liệu của bài đọc và video e-learning. Slide trên lớp dùng ví dụ
xuyên suốt riêng nên không được chứa các chuỗi này.

Kiểm tra:
  LỖI   còn {{...}}, emoji, từ cấm, href="#", chuỗi bị cấm (--forbid), lỗi JavaScript,
        slide tràn khung (dọc hoặc ngang) ở 1366x768, 1920x1080, 1280x720,
        một phần (data-chapter 01-09) không có nhãn "Ví dụ thực tiễn".
  CẢNH BÁO  câu mở đầu (hero-sub) có dạng liệt kê / tổng hợp kiến thức; số slide ngoài 18-30.
Ảnh: mỗi slide một ảnh ở 1366x768 và các ảnh ghép sheet_N.png (6 slide một ảnh) để tự xem.
Không có Playwright thì báo rõ và thoát mã 2: không được báo là đã kiểm tra.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

BANNED = ["nhé", "bẫy lập trình", "bẫy cú pháp", "bẫy logic", "bẫy lỗi", "thần thánh", "bí kíp", "tất tần tật",
          "bảo bối", "thân mến", "thực chiến", "gotcha", "anti-pattern", "khám phá", "tuyệt vời", "chinh phục",
          "bứt phá", "làm chủ", "giải mã", "hành trình", "hãy cùng", "như vậy chúng ta thấy", "thú vị là"]
EMOJI = re.compile("[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F000-\U0001F2FF]")
SUMMARY_HINTS = ["hệ thống lại", "tổng hợp", "toàn bộ kiến thức", "bốn bài học", "các bài học"]
SIZES = [(1366, 768), (1920, 1080), (1280, 720)]
# Dấu hiệu khung KS26: <main id="deck"> chứa các <section class="slide" ... data-chapter="...">.
# Khung mặc định (slides_frame.html) dùng <div class="slide"> và hàm go(i), không có hai dấu hiệu này.
_DECK_RE = re.compile(r"<main\b[^>]*\bid=[\"']deck[\"']")
_CHAPTER_SECTION_RE = re.compile(r"<section\s+class=[\"']slide[\"'][^>]*\bdata-chapter=")


class BrowserUnavailable(RuntimeError):
    """Không có Playwright hoặc trình duyệt: chưa kiểm tra tràn khung (script thoát mã 2, cổng harness báo skipped)."""


def is_ks26_deck(html: str) -> bool:
    """True nếu slides.html dựng trên khung KS26 (ks26_slide_frame.html)."""
    return bool(_DECK_RE.search(html) and _CHAPTER_SECTION_RE.search(html))


def structure_checks(html: str) -> tuple[list[str], list[str], dict[str, int]]:
    """Kiểm cấu trúc riêng của khung KS26: nhãn 'Ví dụ thực tiễn' theo phần, câu mở đầu, số slide."""
    errors, warns = [], []
    body = html[html.find("<body"):]
    sections = re.findall(r'<section class="slide"[^>]*data-chapter="([^"]*)"[^>]*>(.*?)</section>', body, re.S)
    chapters: dict[str, int] = {}
    for ch, inner in sections:
        if re.fullmatch(r"0[1-9]", ch):
            chapters[ch] = chapters.get(ch, 0) + inner.count("Ví dụ thực tiễn")
    for ch, n in sorted(chapters.items()):
        if n == 0:
            errors.append(f"phần {ch} không có nhãn 'Ví dụ thực tiễn'")
    m = re.search(r'<p class="hero-sub">(.*?)</p>', body, re.S)
    if m and any(h in m.group(1).lower() for h in SUMMARY_HINTS):
        warns.append("câu mở đầu đang liệt kê / tổng hợp kiến thức; nên là câu hỏi thực tế của ví dụ xuyên suốt")
    if not 18 <= len(sections) <= 30:
        warns.append(f"{len(sections)} slide (thường 18-30 cho một buổi 4 lesson)")
    return errors, warns, chapters


def text_checks(html: str, forbid: list[str]) -> tuple[list[str], list[str]]:
    errors, warns = [], []
    body = html[html.find("<body"):]
    visible = re.sub(r"<script.*?</script>", " ", body, flags=re.S)
    visible = re.sub(r"<!--.*?-->", " ", visible, flags=re.S)
    plain = re.sub(r"<[^>]+>", " ", visible)
    if "{{" in body:
        errors.append(f"còn {body.count('{{')} chỗ {{{{...}}}} chưa thay")
    if EMOJI.search(plain):
        errors.append("có emoji: " + ", ".join(sorted(set(EMOJI.findall(plain)))[:5]))
    low = plain.lower()
    for w in BANNED:
        if re.search(rf"(?<!\w){re.escape(w)}(?!\w)", low):
            errors.append(f"từ cấm: {w}")
    if 'href="#"' in body:
        errors.append('có href="#"')
    for f in forbid:
        if f and f.lower() in low:
            errors.append(f"dùng lại ví dụ của e-learning: '{f}' (slide trên lớp cần ví dụ xuyên suốt riêng)")
    s_errors, s_warns, chapters = structure_checks(html)
    errors += s_errors
    warns += s_warns
    print("Nhãn 'Ví dụ thực tiễn' theo phần:", dict(sorted(chapters.items())))
    return errors, warns


def browser_checks(path: Path, shots: Path | None) -> list[str]:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        raise BrowserUnavailable("Thiếu Playwright: chưa kiểm tra tràn khung. Cài playwright rồi chạy lại.") from None
    errors: list[str] = []
    measure = """() => [...document.querySelectorAll('.slide')].map((s, i) => {
      const r = s.getBoundingClientRect(); let b = 0, rt = 0;
      s.querySelectorAll('*').forEach(e => { if (e.closest('svg') && e.tagName !== 'svg') return;
        const q = e.getBoundingClientRect(); if (!q.width) return; b = Math.max(b, q.bottom - r.top); rt = Math.max(rt, q.right); });
      return [i + 1, s.dataset.title || '', Math.round(r.height), Math.round(b), Math.round(rt)]; })"""
    with sync_playwright() as p:
        br = None
        for kwargs in ({}, {"channel": "chrome"}, {"channel": "msedge"}):
            try:
                br = p.chromium.launch(**kwargs)
                break
            except Exception:  # noqa: BLE001  (thiếu trình duyệt: thử Chrome/Edge cài sẵn)
                continue
        if br is None:
            raise BrowserUnavailable("Không mở được Chromium, Chrome hay Edge: chưa kiểm tra tràn khung. "
                                     "Chạy `playwright install chromium` rồi chạy lại.")
        for w, h in SIZES:
            pg = br.new_page(viewport={"width": w, "height": h}, reduced_motion="reduce")
            errs: list[str] = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            # Không tải tài nguyên mạng (phông, logo, GSAP): trang phải hiển thị đủ khi thiếu chúng.
            pg.route("**/*", lambda r: r.abort() if r.request.url.startswith("http") else r.continue_())
            pg.goto(path.resolve().as_uri())
            pg.wait_for_timeout(800)
            for n, title, sh, cb, cr in pg.evaluate(measure):
                if sh > h + 2 or cb > sh - 4:
                    errors.append(f"{w}x{h} slide {n} ({title}): tràn dọc, nội dung cao {max(sh, cb)}px > {h}px")
                if cr > w:
                    errors.append(f"{w}x{h} slide {n} ({title}): tràn ngang {cr}px > {w}px")
            errors += [f"{w}x{h} lỗi JavaScript: {e}" for e in errs]
            if shots and w == 1366:
                shots.mkdir(parents=True, exist_ok=True)
                count = pg.evaluate("document.querySelectorAll('.slide').length")
                files = []
                for i in range(count):
                    pg.evaluate(f"document.querySelectorAll('.slide')[{i}].scrollIntoView()")
                    pg.wait_for_timeout(200)
                    f = shots / f"slide_{i + 1:02d}.png"
                    pg.screenshot(path=str(f))
                    files.append(f)
                try:
                    from PIL import Image
                    for k in range(0, len(files), 6):
                        sheet = Image.new("RGB", (1366, 384 * 3), "white")
                        for j, f in enumerate(files[k:k + 6]):
                            sheet.paste(Image.open(f).resize((683, 384)), ((j % 2) * 683, (j // 2) * 384))
                        sheet.save(shots / f"sheet_{k // 6 + 1}.png")
                except ImportError:
                    pass
            pg.close()
        br.close()
    return errors


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("slides")
    ap.add_argument("--shots")
    ap.add_argument("--forbid", default="")
    a = ap.parse_args()
    path = Path(a.slides)
    html = path.read_text(encoding="utf-8")
    errors, warns = text_checks(html, [s.strip() for s in a.forbid.split(",")])
    try:
        errors += browser_checks(path, Path(a.shots) if a.shots else None)
    except BrowserUnavailable as exc:
        print(exc)
        sys.exit(2)
    for w in warns:
        print("CẢNH BÁO", w)
    for e in errors:
        print("LỖI", e)
    print(f"{len(errors)} lỗi, {len(warns)} cảnh báo")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
