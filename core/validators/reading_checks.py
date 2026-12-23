"""Kiểm tra bổ sung cho bài đọc, dùng chung cho validator của pipeline, cổng harness và script của skill.

Gồm các kiểm tra mà `reading_validator.validate_reading_material` không có (href="#", nút thiếu type, ảnh
thiếu chú thích, lớp dark:, tiêu đề/nút viết HOA, thẻ ngoặc vuông, chỗ giữ chỗ chưa kết xuất) và bộ dò
biến thể mô phỏng ở cuối Mục 3. Từ cấm, chữ HOA và thẻ ngoặc lấy từ core/harness/text_rules.py.
"""
from __future__ import annotations

import re
from typing import List, Tuple

from bs4 import BeautifulSoup

from core.harness.text_rules import find_all_caps, find_bracket_tags

_PLACEHOLDER_RE = re.compile(
    r"\{\{\s*[A-Za-z_][\w.]*\s*(\|[^}]*)?\}\}|\{clean_title\}|\[object Object\]|Nội dung[^.<]{0,40}đang được cập nhật"
)
_SIM_HEADING_RE = re.compile(r"mô phỏng tương tác", re.IGNORECASE)
_SIM_CLASS_RE = re.compile(r"(?:^|[\s_-])sim(?:$|[\s_-])", re.IGNORECASE)


def extra_checks(html: str) -> Tuple[List[str], List[str]]:
    """(lỗi, cảnh báo) của các kiểm tra bổ sung."""
    errors: List[str] = []
    warnings: List[str] = []
    soup = BeautifulSoup(html, "html.parser")

    if re.search(r'href=["\']#["\']', html):
        errors.append('có thẻ <a href="#">')

    for btn in soup.find_all("button"):
        if not btn.get("type"):
            label = btn.get_text(strip=True)[:30] or btn.get("id", "")
            errors.append(f"nút thiếu type=\"button\": {label}")
            break

    for img in soup.find_all("img"):
        if img.find_parent("header") and img.get("alt") == "Rikkei Academy Logo":  # logo của khung trang
            continue
        parent = img.find_parent("figure")
        has_caption = bool(parent and parent.find("figcaption"))
        if not has_caption:
            nxt = img.find_next_sibling()
            has_caption = bool(nxt and nxt.name in ("p", "i", "em", "figcaption"))
        if not has_caption:
            warnings.append(f"ảnh thiếu chú thích ngay bên dưới: {str(img.get('src', ''))[:50]}")

    dark = set()
    for tag in soup.find_all(class_=True):
        for cls in tag.get("class", []):
            if cls.startswith("dark:"):
                dark.add(cls)
    if dark:
        warnings.append(f"còn {len(dark)} lớp dark: (bài chỉ dùng nền sáng), ví dụ {sorted(dark)[0]}")

    for tag in soup.find_all(["h1", "h2", "h3", "button"]):
        text = tag.get_text(" ", strip=True)
        if text.upper() == text and find_all_caps(text):
            errors.append(f"{tag.name} viết hoa toàn bộ: {text[:40]}")
            break

    # Chỉ xét văn bản ngoài khối mã: JSX như style={{ color: "red" }} hay console.log('[INFO] ...') là mã hợp lệ.
    prose = BeautifulSoup(html, "html.parser")
    for tag in prose.find_all(["pre", "code", "script", "style"]):
        tag.decompose()
    prose_text = prose.get_text(" ")
    if find_bracket_tags(prose_text):
        errors.append("có thẻ ngoặc vuông kiểu [NOTE]")
    if _PLACEHOLDER_RE.search(prose_text):
        errors.append(
            "còn chỗ giữ chỗ hoặc giá trị chưa kết xuất ({{ tên }}, {clean_title}, [object Object], "
            "\"Nội dung đang được cập nhật\")"
        )
    return errors, warnings


def _in_code(tag) -> bool:
    return tag.find_parent(["pre", "code"]) is not None


def _has_control(node) -> bool:
    """Có nút/ô nhập/hộp chọn nằm ngoài khối mã (loại nút sao chép trong <pre>)."""
    return any(not _in_code(c) for c in node.find_all(["button", "input", "select"]))


def has_section3_simulator(html: str) -> bool:
    """Biến thể mô phỏng ở cuối Mục 3: khối mang dấu hiệu `sim` (lớp/id) hoặc tiêu đề "Mô phỏng tương tác",
    và điều khiển nằm BÊN TRONG khối đó (với tiêu đề: trong các phần tử đứng sau nó đến tiêu đề kế tiếp)."""
    sec = BeautifulSoup(html, "html.parser").find(id="section-3")
    if sec is None:
        return False
    for tag in sec.find_all(True):
        if tag.name in ("pre", "code") or _in_code(tag):
            continue
        ident = " ".join(tag.get("class", [])) + " " + str(tag.get("id", ""))
        if _SIM_CLASS_RE.search(ident) and _has_control(tag):
            return True
    for h in sec.find_all(["h2", "h3", "h4"]):
        if not _SIM_HEADING_RE.search(h.get_text(" ", strip=True)):
            continue
        for sib in h.find_next_siblings():
            if sib.name in ("h2", "h3", "h4"):
                break
            if (sib.name in ("button", "input", "select") and not _in_code(sib)) or _has_control(sib):
                return True
    return False
