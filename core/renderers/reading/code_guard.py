"""Mã trong bài đọc luôn là chữ: giữ nguyên nội dung và không bao giờ thành thẻ sống trên trang.

Các bước đổi Markdown, bỏ dấu lạ và thay từ sáo dùng biểu thức chính quy trên cả đoạn HTML, nên từng làm mất dấu ` của template
literal, dấu ** của phép lũy thừa và chữ trong chuỗi. `CodeStash` thay phần cần giữ bằng ký hiệu riêng trước các bước đó rồi trả lại.
Mô hình hay viết thẻ HTML chưa thoát bên trong mã; vì phần được giấu bỏ qua bước xóa <script>, `split_code` xác định đúng ranh giới
của mã và `escape_markup` đổi thẻ bên trong thành chữ trước khi giấu.
"""
from __future__ import annotations

import html
import re
from typing import Callable, Iterator, NamedTuple

_MARK = re.compile("\ue000(\\d+)\ue001")
_DATA_ORIGINAL = re.compile(r'(?<=\sdata-original=")[^"]+(?=")')

# ---------- thoát thẻ trong mã ----------

_TAG = re.compile(r"<(/?)([a-zA-Z][\w:-]*)([^<>]*)>")
_CLASS_ONLY = re.compile(r"""\s+class\s*=\s*(?:"([^"]*)"|'([^']*)')\s*""")
# Lớp của các bộ tô màu mã (highlight.js, Prism, Pygments) và lớp chữ của Tailwind.
_HIGHLIGHT_CLASS = re.compile(r"hljs(?:-[\w-]+)?|token|(?:text|bg)-[a-z]+-\d{2,3}|font-(?:mono|medium|semibold|bold)|italic")


def _is_highlight_span(name: str, attrs: str) -> bool:
    found = _CLASS_ONLY.fullmatch(attrs) if name == "span" else None
    classes = (found.group(1) or found.group(2) or "").split() if found else []
    return bool(classes) and (classes[0] == "token" or all(_HIGHLIGHT_CLASS.fullmatch(c) for c in classes))


def _is_plain_inline(name: str, attrs: str) -> bool:
    return name in ("b", "strong", "em", "i", "u", "sub", "sup") and not attrs.strip() or name == "br" and attrs.strip() in ("", "/")


def escape_markup(text: str, keep: Callable[[str, str], bool] = _is_highlight_span) -> str:
    """Đổi mọi dấu < thành &lt;, trừ thẻ được `keep` cho phép và có đủ cặp mở, đóng. Thực thể có sẵn (&lt;, &amp;) giữ nguyên."""
    kept, stack = set(), []
    for m in _TAG.finditer(text):
        name = m.group(2).lower()
        if not m.group(1):
            allowed = keep(name, m.group(3))
            if name == "br":
                kept |= {m.start()} if allowed else set()
            else:
                stack.append((name, m.start(), allowed))
        elif any(item[0] == name for item in stack):
            while stack:  # thẻ mở thiếu thẻ đóng ở giữa thì thành chữ
                opened, start, allowed = stack.pop()
                if opened == name:
                    kept |= {start, m.start()} if allowed else set()
                    break
    return re.sub("<", lambda m: "<" if m.start() in kept else "&lt;", text)


# ---------- ranh giới của mã ----------

class Segment(NamedTuple):
    kind: str  # text, code (gồm <pre>, <code>, dòng mã mô phỏng), fence, tick
    body: str
    open: str = ""  # thẻ mở; với fence là tên ngôn ngữ
    close: str = ""


_START = re.compile(
    r"(?P<skip><!--.*?-->|<script\b[^>]*>.*?</script\s*>|<style\b[^>]*>.*?</style\s*>)"
    r"|(?P<pre><pre\b[^>]*>)"
    r'|(?P<diagram><div\b[^>]*\bclass="[^"]*\bmermaid\b[^"]*"[^>]*>)'
    r'|(?P<viz><span class="viz-code-text whitespace-pre">)'
    r"|(?P<code><code\b[^>]*>)|(?P<stray></code\s*>)", re.S | re.I)
_START_MARKDOWN = re.compile(r"(?P<fence>```(?P<lang>[\w+#-]*)[ \t]*\r?\n)|(?P<tick>`)|" + _START.pattern, re.S | re.I)
_PRE_CODE = re.compile(r"<pre\b[^>]*>\s*<code\b", re.I)
_PRE_EDGE = re.compile(r"<(/?)pre\b[^>]*>", re.I)
_CODE_EDGE = re.compile(r"<(/?)code\b[^>]*>", re.I)
_ANY_TAG = re.compile(r"</?[a-zA-Z][^<>]*>|<!--")
_SINGLE_TAG = re.compile(r"\s*</?[a-zA-Z!][^<>]*>\s*")
_BLOCK_AFTER_CODE = re.compile(r"</code\s*>|<(?:pre|h[1-6]|p|div|table|ul|ol|script)\b", re.I)


def _crosses_parent(body: str, after: str) -> bool:
    """`body` có thẻ đóng của phần tử bọc ngoài, tức là mã thiếu thẻ đóng và đã chạy sang phần tử sau."""
    stack = []
    for m in _TAG.finditer(body):
        name = m.group(2).lower()
        if not m.group(1):
            stack.append(name)
        elif name in stack:
            del stack[len(stack) - 1 - stack[::-1].index(name):]
        else:
            same = re.compile(rf"<(/?){name}\b", re.I)
            following = same.search(after)
            # Bài viết "</p>" như chữ: phần tử bọc ngoài vẫn đang mở nên sau đoạn mã còn thẻ đóng của nó.
            if same.search(body, m.end()) or not following or not following.group(1):
                return True
    return False


def _is_inline_code(body: str, after: str) -> bool:
    return bool(_SINGLE_TAG.fullmatch(body)) or not (_CODE_EDGE.search(body) or _crosses_parent(body, after))


def _balanced_end(text: str, start: int):
    depth = 1
    for m in _PRE_EDGE.finditer(text, start):
        depth += -1 if m.group(1) else 1
        if depth == 0:
            return m
    return None


def _join_siblings(body: str) -> str:
    """Mô hình có khi bọc mỗi dòng của khối trong một <code>: bỏ các thẻ nối ở giữa, giữ thẻ <code> lồng bên trong làm chữ."""
    depth, drop = 1, []
    for m in _CODE_EDGE.finditer(body):
        depth += -1 if m.group(1) else 1
        if depth < 0:
            return body
        if depth == 0 and m.group(1) or depth == 1 and not m.group(1):
            drop.append(m.span())
    if depth != 1:
        return body
    for start, end in reversed(drop):
        body = body[:start] + body[end:]
    return body


def _pre_segment(text: str, opening: re.Match) -> tuple[Segment, int]:
    start = opening.end()
    inner = re.compile(r"\s*<code\b[^>]*>", re.I).match(text, start)
    if inner and re.match(r"\s*</pre", text[inner.end():], re.I):
        inner = None  # <pre><code></pre>: chữ "<code>" chứ không phải lớp bọc
    end = re.compile(r"</code\s*>\s*</pre\s*>" if inner else r"</pre\s*>", re.I).search(text, start)
    nested = _PRE_CODE if inner else _PRE_EDGE
    if not end or nested.search(text, start, end.start()):
        end = _balanced_end(text, start)
    if end:
        stop, body = end.end(), text[start:end.start()]
    else:  # thiếu </pre>: dừng ở khối kế tiếp để không nuốt phần sau
        edge = _BLOCK_AFTER_CODE.search(text, inner.end() if inner else start)
        body = text[start:edge.start() if edge else len(text)]
        stop = edge.end() if edge and edge.group(0).startswith("</") else start + len(body)
    open_tag, close_tag = opening.group(0), "</pre>"
    if inner:
        open_tag, body, close_tag = text[opening.start():inner.end()], body[inner.end() - start:], "</code></pre>"
        body = _join_siblings(re.sub(r"</code\s*>\s*\Z", "", body, flags=re.I) if end and not end.group(0).lower().startswith("</code") else body)
    return Segment("code", body, open_tag, close_tag), stop


def split_code(text: str, markdown: bool = False) -> Iterator[Segment]:
    """Chia đoạn HTML thành chữ thường và mã. markdown=True: nhận cả khối rào ``` và `mã` trong dòng.

    Đọc từ trái sang nên khối mã thật được nhận trước mọi dấu ` nằm trong nó. `mã` không vượt qua thẻ hay dòng."""
    pattern = _START_MARKDOWN if markdown else _START
    pos = done = 0
    while m := pattern.search(text, pos):
        kind, segment, stop = m.lastgroup, None, m.end()
        if kind == "pre":
            segment, stop = _pre_segment(text, m)
        elif kind in ("diagram", "viz"):
            end = re.compile(r"</div\s*>" if kind == "diagram" else r"</span>\s*</div>", re.I).search(text, m.end())
            if end:
                segment, stop = Segment("code", text[m.end():end.start()], m.group(0)), end.start()
        elif kind == "fence":
            end = text.find("```", m.end())
            if end >= 0:
                segment, stop = Segment("fence", text[m.end():end], m.group("lang")), end + 3
        elif kind == "tick":
            found = re.compile(r"(`{1,2})(?!`)([^\n\ue000]+?)(?<!`)\1(?!`)").match(text, m.start())
            body = found.group(2) if found else ""
            if found and len(found.group(1)) == 2:
                body = re.sub(r"\A (?=.*`)|(?<=`) \Z", "", body)
            has_tag = _ANY_TAG.search(body)
            if body and body == body.strip() and (not has_tag or body[0] == "<" and body[-1] == ">" and (
                    _SINGLE_TAG.fullmatch(body) or not _PRE_CODE.search(body) and not _crosses_parent(body, ""))):
                segment, stop = Segment("tick", body), found.end()
        elif kind == "code":
            end = re.compile(r"</code\s*>", re.I).search(text, m.end())
            if end and _is_inline_code(text[m.end():end.start()], text[end.end():]):
                segment, stop = Segment("code", text[m.end():end.start()], m.group(0), "</code>"), end.end()
            else:  # thiếu </code>: mã dừng ở thẻ kế tiếp hoặc cuối dòng
                body = re.compile(r"(?:(?!</?[a-zA-Z])[^\n])*").match(text, m.end()).group(0)
                stop = m.end() + len(body)
                segment = Segment("code", body, m.group(0), "</code>") if body.strip() else Segment("text", body)
        elif kind == "stray":
            segment = Segment("text", "")
        if segment:
            if m.start() > done:
                yield Segment("text", text[done:m.start()])
            yield segment
            done = stop
        pos = stop
    if done < len(text):
        yield Segment("text", text[done:])


def escape_inline(value) -> str:
    """Một dòng chữ của mô hình (tiêu đề, câu hỏi, lời giải): giữ <code> và thẻ nhấn mạnh không thuộc tính, thẻ khác thành chữ."""
    return "".join(
        escape_markup(s.body, _is_plain_inline) if s.kind == "text" else f"<code>{escape_markup(s.body)}</code>"
        for s in _inline_segments("" if value is None else str(value)))  # 0 và False là phương án thật


def _inline_segments(text: str) -> Iterator[Segment]:
    done = 0
    for m in re.finditer(r"<code(?:\s+class=\"[^\"<>]*\")?>(.*?)</code>", text, re.S | re.I):
        yield Segment("text", text[done:m.start()])
        yield Segment("code", m.group(1))
        done = m.end()
    yield Segment("text", text[done:])


# ---------- phần chạy được trong văn xuôi ----------

# Giá trị trong nháy không được chứa thẻ hay mã đã giấu (trừ data-original): khi đó dấu nháy đã đặt lệch và thẻ chạy sang phần tử sau.
_ATTRIBUTE = re.compile(
    r"""[\s/]*([^\s/<>][^\s/<>=]*)(?=[\s/<>=]|\Z)"""
    r"""(?:\s*=\s*("(?:\ue000\d+\ue001|(?:[^"<\ue000]|<(?![a-zA-Z/!]))*)"|'(?:[^'<\ue000]|<(?![a-zA-Z/!]))*'|(?!["'])[^\s<>]+)|(?!\s*=))""")
_TAG_OPEN = re.compile(r"<[a-zA-Z][^\s/<>]*")
_TAG_END = re.compile(r"[\s/]*>")
_VIZ_CALL = re.compile(r"\s*(?:runVizStep\(\s*-?\d+\s*\)|vizToggleAuto\(\s*\))\s*;?\s*")


def _is_active(name: str, value: str) -> bool:
    value = html.unescape(value.strip("\"'"))
    if name.startswith("on"):
        return not (name == "onclick" and _VIZ_CALL.fullmatch(value))
    return name == "srcdoc" or re.sub(r"[\x00-\x20]+", "", value).lower().startswith(("javascript:", "vbscript:", "data:text"))


def remove_active_content(html_text: str) -> str:
    """Bỏ <script>, chú thích, thuộc tính sự kiện và liên kết javascript trong HTML của mô hình. Nút của khối mô phỏng giữ lệnh đã biết.

    Đọc thuộc tính theo cách trình duyệt đọc. Thẻ hỏng (thiếu dấu đóng, nháy đặt lệch) thành chữ, nên không thẻ nào che được thẻ khác."""
    html_text = re.sub(r"<script\b[^>]*>.*?(?:</script[^>]*>|\Z)", "", html_text or "", flags=re.S | re.I)
    html_text = re.sub(r"<!--.*?-->", "", html_text, flags=re.S).replace("<!--", "&lt;!--")
    out, pos = [], 0
    while m := _TAG_OPEN.search(html_text, pos):
        out.append(html_text[pos:m.start()])
        pos, kept = m.end(), [m.group(0)]
        while a := _ATTRIBUTE.match(html_text, pos):
            if not _is_active(a.group(1).lower(), a.group(2) or ""):
                kept.append(a.group(0))
            pos = a.end()
        tail = _TAG_END.match(html_text, pos)
        if tail:
            out += [*kept, tail.group(0)]
            pos = tail.end()
        else:
            out.append("&lt;")
            pos = m.start() + 1
    return "".join(out) + html_text[pos:]


# ---------- giấu và trả lại ----------

class CodeStash:
    def __init__(self):
        self.items: list[str] = []

    def hide(self, raw: str) -> str:
        self.items.append(raw)
        return f"\ue000{len(self.items) - 1}\ue001"

    def restore(self, text: str) -> str:
        return _MARK.sub(lambda m: self.items[int(m.group(1))] if int(m.group(1)) < len(self.items) else m.group(0), text)

    def only(self, text: str) -> str:
        """Nội dung đã giấu nếu `text` chỉ là một ký hiệu, ngược lại là chuỗi rỗng."""
        found = _MARK.fullmatch(text)
        return self.items[int(found.group(1))] if found else ""

    def hide_code(self, html_text: str) -> str:
        """Giấu nội dung (không giấu thẻ) của <pre>, <code>, sơ đồ, dòng mã mô phỏng và thuộc tính data-original; thẻ nằm trong mã
        được thoát thành chữ. Khối trống để nguyên cho bước dọn xóa. Không giấu lồng nhau, nên trả lại một lượt là đủ."""
        def outside(part: str) -> str:
            return _DATA_ORIGINAL.sub(lambda m: self.hide(m.group(0)), part)

        return "".join(
            outside(s.body) if s.kind == "text"
            else outside(s.open) + (self.hide(escape_markup(s.body)) if s.body.strip() else s.body) + s.close
            for s in split_code(html_text))
