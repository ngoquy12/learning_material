"""Đổi nội dung câu hỏi (markdown) sang HTML cho ô Excel tải lên LMS.

LMS hiển thị nội dung ô dưới dạng HTML, Excel không hiểu fence hay backtick. Ô không có mã và không có ký tự
mà HTML hiểu nhầm thì giữ nguyên chữ thường.
"""
from __future__ import annotations

import html
import re

_FENCE = re.compile(r"```([\w+-]*)[ \t]*\n(.*?)\n?[ \t]*```", re.S)
_INLINE = re.compile(r"`([^`\n]+)`")
_READY = re.compile(r"</(?:code|pre|p)>|<br\s*/?>")
_NEEDS_ESCAPE = re.compile(r"<[A-Za-z/!]|&#?\w+;")


def _inline(text: str) -> str:
    parts = _INLINE.split(text)
    out = [f"<code>{html.escape(p, quote=False)}</code>" if i % 2 else html.escape(p, quote=False)
           for i, p in enumerate(parts)]
    return "".join(out).replace("\n", "<br>")


def to_lms_html(value):
    """Markdown có mã thành HTML; chữ thường giữ nguyên. Giá trị không phải chuỗi trả lại như cũ."""
    if not isinstance(value, str) or not value:
        return value
    if "`" not in value:
        if _READY.search(value) or not _NEEDS_ESCAPE.search(value):
            return value
        return _inline(value)
    blocks = []
    pos = 0
    has_fence = bool(_FENCE.search(value))
    for match in _FENCE.finditer(value):
        before = value[pos:match.start()].strip()
        if before:
            blocks.append(f"<p>{_inline(before)}</p>")
        lang = match.group(1) or "plaintext"
        blocks.append(f'<pre><code class="language-{lang}">{html.escape(match.group(2), quote=False)}</code></pre>')
        pos = match.end()
    rest = value[pos:].strip()
    if rest:
        blocks.append(f"<p>{_inline(rest)}</p>" if has_fence else _inline(rest))
    return "".join(blocks)


def lms_html_to_plain(value: str) -> str:
    """Phần chữ người học nhìn thấy trong ô HTML (bỏ khối mã): dùng để đo độ dài đề và phương án."""
    text = str(value or "")
    if not _READY.search(text):
        return text
    text = re.sub(r"<pre>.*?</pre>", " ", text, flags=re.S)
    text = re.sub(r"<br\s*/?>|</p>", " ", text)
    text = re.sub(r"</?(?:p|code)\b[^>]*>", "", text)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()
