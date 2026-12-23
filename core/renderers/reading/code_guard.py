"""Giữ nguyên nội dung mã khi các bước dọn văn xuôi chạy trên HTML của bài đọc.

Các bước đổi Markdown, bỏ dấu lạ và thay từ sáo dùng biểu thức chính quy trên cả đoạn HTML, nên từng làm mất dấu ` của template
literal, dấu ** của phép lũy thừa và chữ trong chuỗi. `CodeStash` thay phần cần giữ bằng ký hiệu riêng trước các bước đó rồi trả lại.
"""
from __future__ import annotations

import re

_MARK = re.compile("\ue000(\\d+)\ue001")
_CODE = re.compile(
    r"(?P<pre><pre\b[^>]*>\s*(?:<code\b[^>]*>)?)(?P<block>.*?)(?P<pre_end>(?:</code>)?\s*</pre>)"
    r"|(?P<code><code\b[^>]*>)(?P<inline>.*?)(?P<code_end></code>)", re.S | re.I)
_VIZ_LINE = re.compile(r'(?<=<span class="viz-code-text whitespace-pre">).*?(?=</span>\s*</div>)', re.S)
_DATA_ORIGINAL = re.compile(r'(?<=\sdata-original=")[^"]+(?=")')


class CodeStash:
    def __init__(self):
        self.items: list[str] = []

    def hide(self, raw: str) -> str:
        self.items.append(raw)
        return f"\ue000{len(self.items) - 1}\ue001"

    def restore(self, text: str) -> str:
        return _MARK.sub(lambda m: self.items[int(m.group(1))], text)

    def only(self, text: str) -> str:
        """Nội dung đã giấu nếu `text` chỉ là một ký hiệu, ngược lại là chuỗi rỗng."""
        found = _MARK.fullmatch(text)
        return self.items[int(found.group(1))] if found else ""

    def hide_code(self, html_text: str) -> str:
        """Giấu nội dung (không giấu thẻ) của <pre>, <code>, dòng mã trong khối mô phỏng và thuộc tính data-original. Khối trống để nguyên cho bước dọn xóa."""
        def keep(m):
            opening, body, closing = (m.group("pre"), m.group("block"), m.group("pre_end")) if m.group("pre") else (
                m.group("code"), m.group("inline"), m.group("code_end"))
            return opening + (self.hide(body) if body.strip() else body) + closing

        html_text = _DATA_ORIGINAL.sub(lambda m: self.hide(m.group(0)), html_text)
        html_text = _VIZ_LINE.sub(lambda m: self.hide(m.group(0)), html_text)
        return _CODE.sub(keep, html_text)
