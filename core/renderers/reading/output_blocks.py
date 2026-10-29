"""Khối "kết quả in ra" trong bài đọc không được dựng thành sandbox chạy được.

Bộ dựng sandbox (`convert_code_to_live_sandbox`) biến mọi `<pre>` thành sandbox. Model hay viết khối kết quả (sau nhãn "KẾT QUẢ
THỰC THI", "Output") bằng fence gắn nhãn ngôn ngữ, nên học viên bấm Chạy trên một ô chứa kết quả và nhận SyntaxError.
`protect_output_blocks` chạy TRƯỚC bộ dựng sandbox: khối `<pre>` không biên dịch được bằng Python và đứng ngay sau nhãn kết quả
được đổi thành ô kết quả tĩnh (không phải `<pre>` nên bộ dựng sandbox bỏ qua). Chỉ áp dụng khi môn chạy Python.
"""
from __future__ import annotations

import ast
import html
import re

_PRE_RE = re.compile(r"<pre\b[^>]*>(.*?)</pre>", re.DOTALL | re.IGNORECASE)
_LABEL_RE = re.compile(r"(kết quả|output|đầu ra|console)", re.IGNORECASE)
_TAG_RE = re.compile(r"<[^>]+>")
OUTPUT_CLASS = "font-mono text-sm text-slate-800 bg-white p-3 rounded-lg border border-slate-200 my-3 whitespace-pre-wrap"


def _compiles(text: str) -> bool:
    try:
        ast.parse(text)
        return True
    except SyntaxError:
        return False


def protect_output_blocks(html_text: str, lookback: int = 300) -> str:
    """Đổi khối kết quả (không biên dịch được, đứng sau nhãn kết quả) thành ô tĩnh."""
    if not html_text:
        return html_text

    def replace(match: "re.Match") -> str:
        raw = html.unescape(_TAG_RE.sub("", match.group(1))).strip("\n")
        before = _TAG_RE.sub(" ", html_text[max(0, match.start() - lookback):match.start()])
        if not raw.strip() or _compiles(raw) or not _LABEL_RE.search(before[-160:]):
            return match.group(0)
        return f'<div class="{OUTPUT_CLASS}" data-output-block="1">{html.escape(raw)}</div>'

    return _PRE_RE.sub(replace, html_text)


SANDBOX_CARD = '<div class="border border-slate-200 rounded-xl overflow-hidden shadow-sm my-5 bg-slate-50">'
_CODE_IN_CARD = re.compile(r'<code id="code-[^"]*"[^>]*>(.*?)</code>', re.DOTALL)


def _card_end(text: str, start: int) -> int:
    depth, j = 0, start
    while j < len(text):
        open_pos, close_pos = text.find("<div", j), text.find("</div>", j)
        if close_pos == -1:
            return -1
        if open_pos != -1 and open_pos < close_pos:
            depth, j = depth + 1, open_pos + 4
        else:
            depth, j = depth - 1, close_pos + 6
            if depth == 0:
                return j
    return -1


def unsandbox_output_cards(html_text: str, lookback: int = 300) -> tuple:
    """Sửa bài đọc ĐÃ dựng: thẻ sandbox chứa kết quả in ra (không biên dịch được, đứng sau nhãn kết quả) thành ô tĩnh.

    Trả (html mới, số thẻ đã đổi)."""
    out, i, changed = [], 0, 0
    while True:
        pos = html_text.find(SANDBOX_CARD, i)
        if pos == -1:
            out.append(html_text[i:])
            break
        end = _card_end(html_text, pos)
        card = html_text[pos:end] if end != -1 else ""
        m = _CODE_IN_CARD.search(card)
        raw = html.unescape(_TAG_RE.sub("", m.group(1))).strip("\n") if m else ""
        before = _TAG_RE.sub(" ", html_text[max(0, pos - lookback):pos])
        if end != -1 and raw.strip() and not _compiles(raw) and _LABEL_RE.search(before[-160:]):
            out.append(html_text[i:pos])
            out.append(f'<div class="{OUTPUT_CLASS}" data-output-block="1">{html.escape(raw)}</div>')
            i, changed = end, changed + 1
        else:
            out.append(html_text[i:pos + len(SANDBOX_CARD)])
            i = pos + len(SANDBOX_CARD)
    return "".join(out), changed
