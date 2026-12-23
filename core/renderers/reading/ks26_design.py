"""Áp hệ thiết kế KS26 cho trang bài đọc của pipeline, dùng chung `apply_design.py` của skill reading_generator."""
from __future__ import annotations

import html as html_lib
import re

from bs4 import BeautifulSoup

from core.harness.gates._skill_loader import load_skill_script


class DesignError(RuntimeError):
    """Mẫu trang thiếu chỗ để áp hệ thiết kế KS26."""


def eyebrow_text(course_name: str, session_id: str, lesson_id: str) -> str:
    """Nhãn đầu bài "<môn> · Session 01 · Lesson 02 · Bài đọc"; môn có mã (IT301) thì dùng mã. Phần thiếu thì bỏ."""
    course = re.sub(r"^PM\s+", "", (course_name or "").strip())
    code = re.search(r"\b[A-Z]{2,}-?\d{3,}\b", course)
    parts = [code.group(0) if code else course]
    for word, value in (("Session", session_id), ("Lesson", lesson_id)):
        number = re.search(r"\d+", str(value or ""))
        parts.append(f"{word} {int(number.group(0)):02d}" if number else "")
    return " · ".join([p for p in parts if p] + ["Bài đọc"])


def apply_ks26_design(html: str, eyebrow: str) -> str:
    """Trang đã áp phông, bảng màu, nhãn đầu bài và CSS KS26. Áp lại cho cùng kết quả; phần nào không áp được thì báo DesignError."""
    skill = load_skill_script("reading_generator", "apply_design")
    page = skill.apply(html, eyebrow)
    # Chỉ xét phần tử thật của <head> và khối tiêu đề: bài học có thể nhắc tailwind.config hay phông Montserrat trong nội dung.
    head_html, _, body = page.partition("</head>")
    head = BeautifulSoup(head_html, "html.parser")
    fonts = [link["href"] for link in head.select("link[href]") if "fonts.googleapis.com/css2" in link["href"]]
    configs = [s.get_text().strip() for s in head.find_all("script") if s.get_text().strip().startswith("tailwind.config")]
    applied = {
        "phông chữ (thẻ link Google Fonts)": fonts == [BeautifulSoup(skill.FONTS, "html.parser").link["href"]],
        "bảng màu (script tailwind.config)": configs == [BeautifulSoup(skill.TW, "html.parser").script.get_text().strip()],
        "bỏ tệp màu của highlight.js": not [link for link in head.select("link[href]") if re.search(r"highlight\.js/.*/styles/", link["href"])],
        "nhãn đầu bài (khối tiêu đề h1)":
            not eyebrow or f'<div class="ks-eyebrow">{html_lib.escape(eyebrow, quote=False)}</div><h1' in body,
        "CSS KS26 (trước </head>)": len(head.select("style#ks26-design")) == 1,
    }
    missing = [name for name, ok in applied.items() if not ok]
    if missing:
        raise DesignError("Không áp được hệ thiết kế KS26 cho trang bài đọc: " + "; ".join(missing))
    return page
