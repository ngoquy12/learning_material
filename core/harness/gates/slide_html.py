"""Cổng slide html: kiểm tĩnh slides.html; với `--runtime` đo vừa khung từng slide và lỗi console bằng trình duyệt.

Deck dựng trên khung KS26 (ks26_slide_frame.html) dùng bộ kiểm riêng `check_slides_ks26.py` cho phần cấu trúc
và phần đo trình duyệt; các luật chữ chung (từ cấm, emoji, {{...}}, href="#", phong cách cấm) vẫn áp như mọi deck.
"""
from __future__ import annotations

import re
import time
from pathlib import Path

from core.harness.findings import Finding, GateResult
from core.harness.gates import GATES
from core.harness.gates._skill_loader import load_skill_script
from core.harness.options import VerifyOptions
from core.harness.runners import ToolUnavailable
from core.harness.runners import browser as browser_runner

GATE = "slide_html"


def _skill_module():
    return load_skill_script("slide_html", "check_slides_html")


def _ks26_module():
    return load_skill_script("slide_html", "check_slides_ks26")


def is_ks26_deck(html: str) -> bool:
    """Deck dựng trên khung KS26: nhận diện bằng `is_ks26_deck` của check_slides_ks26.py (một nguồn)."""
    return _ks26_module().is_ks26_deck(html)


def count_slides(html: str) -> int:
    """Số phần tử có đúng lớp `slide` (không tính slide-title, slide-num...)."""
    from bs4 import BeautifulSoup

    return len(BeautifulSoup(html, "html.parser").find_all(class_=lambda c: c is not None and "slide" in c.split()))


def static_html_findings(html: str) -> list[Finding]:
    """Kiểm tĩnh: dùng đúng hàm `static_errors` của skills/slide_html/scripts/check_slides_html.py (một nguồn)."""
    return [Finding("error", GATE, msg) for msg in _skill_module().static_errors(html)]


def _runtime_ks26(path: Path, result: GateResult) -> None:
    """Đo bằng `browser_checks` của check_slides_ks26.py (3 cỡ màn hình); thiếu công cụ → skipped_reason."""
    ks26 = _ks26_module()
    try:
        errors = ks26.browser_checks(path, None)
    except ks26.BrowserUnavailable as exc:
        result.skipped_reason = str(exc)
        return
    except Exception as exc:  # noqa: BLE001 - lỗi trình duyệt khi đo là lỗi của cổng
        result.findings.append(Finding("error", GATE, f"Không đo được slide bằng trình duyệt: {exc}"))
        return
    result.detail["runtime"] = {"checker": "ks26", "viewports": [f"{w}x{h}" for w, h in ks26.SIZES],
                                "errors": len(errors)}
    for msg in errors:
        result.findings.append(Finding("error", GATE, msg))


def _runtime(path: Path, result: GateResult) -> None:
    """Đo bằng trình duyệt; thiếu công cụ → skipped_reason, đo hỏng → error."""
    try:
        m = browser_runner.measure_slides(path)
    except ToolUnavailable as exc:
        result.skipped_reason = str(exc)
        return
    except Exception as exc:  # noqa: BLE001 - lỗi trình duyệt khi đo (RunnerError, Playwright) là lỗi của cổng
        result.findings.append(Finding("error", GATE, f"Không đo được slide bằng trình duyệt: {exc}"))
        return
    result.detail["runtime"] = {"slides": m.get("slides", 0),
                                "overflow": len(m.get("slide_overflow", [])),
                                "console_errors": len(m.get("console_errors", []))}
    min_font = _skill_module().MIN_FONT_ERROR_PX
    small = {k: v for k, v in (m.get("font_sizes") or {}).items() if float(k) < min_font}
    if small:
        result.findings.append(Finding(
            "error", GATE,
            f"Chữ nhỏ hơn {min_font}px: " + ", ".join(f"{k}px x{v}" for k, v in sorted(small.items(), key=lambda kv: float(kv[0])))))
    if not m.get("has_go", True):
        result.findings.append(Finding("error", GATE, "Không có hàm go(i) để chuyển slide"))
    for o in m.get("slide_overflow", []):
        if o["over_px"] > browser_runner.TOLERANCE_PX:
            result.findings.append(Finding(
                "error", GATE,
                f"Nội dung tràn khung ở slide {o['slide']}, độ phân giải {o['viewport']}: "
                f"dư {o['over_px']}px ({o['state']})", f"slide {o['slide']}"))
    for o in m.get("horizontal_overflow", []):
        result.findings.append(Finding(
            "error", GATE, f"Nội dung tràn ngang ở slide {o['slide']}, độ phân giải {o['viewport']}",
            f"slide {o['slide']}"))
    by_msg: dict[str, list[str]] = {}
    for raw in m.get("console_errors", []):
        match = re.match(r"^\[(\d+x\d+)\]\s*(.*)$", raw, flags=re.S)
        tag, msg = (match.group(1), match.group(2)) if match else ("", raw)
        tags = by_msg.setdefault(msg, [])
        if tag and tag not in tags:
            tags.append(tag)
    for msg, tags in by_msg.items():
        where = f" ({', '.join(tags)})" if tags else ""
        result.findings.append(Finding("error", GATE, f"Lỗi console{where}: {msg}"))


def check_slide_html(path: Path, opts: VerifyOptions) -> GateResult:
    start = time.perf_counter()
    path = Path(path)
    result = GateResult(kind="slide_html", path=str(path), gate=GATE)
    try:
        html = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        result.findings.append(Finding("error", GATE, f"Không đọc được tệp: {exc}"))
    else:
        if not html.strip():
            result.findings.append(Finding("error", GATE, "Tệp slides.html rỗng"))
        else:
            result.findings += static_html_findings(html)
            result.detail["slides"] = count_slides(html)
            if is_ks26_deck(html):
                result.detail["frame"] = "ks26"
                errors, warns, _chapters = _ks26_module().structure_checks(html)
                result.findings += [Finding("error", GATE, msg) for msg in errors]
                result.findings += [Finding("warning", GATE, msg) for msg in warns]
                if opts.runtime:
                    _runtime_ks26(path, result)
            else:
                count_warning = _skill_module().slide_count_warning(result.detail["slides"])
                if count_warning:
                    result.findings.append(Finding("warning", GATE, count_warning))
                if opts.runtime:
                    _runtime(path, result)
    result.duration_s = time.perf_counter() - start
    return result


GATES["slide_html"] = check_slide_html
