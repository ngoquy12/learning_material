"""Ba khối KS26 của trang bài đọc: định hướng môn học, "Học cùng AI", thẻ tóm tắt của Mục 3 mở hộp thoại.

Khung thẻ và hộp thoại theo `md_to_reading_html.py::render_cards` của skill reading_generator (lớp ks-card, ks-modal);
CSS và openModal/closeModal/switchModal nằm trong `templates/html/reading_master.html.j2`.
Dữ liệu vào do mô hình sinh: thiếu hoặc sai kiểu thì bỏ phần đó, không dựng thẻ trống hay hộp thoại hỏng.
"""
from __future__ import annotations

import html
import re
from html.parser import HTMLParser
from itertools import chain, count

from bs4 import BeautifulSoup, Comment

_ORIENTATION_TITLE = "Định hướng môn học"
_ORIENTATION_ICONS = ("ph-map-trifold", "ph-target", "ph-hand-heart", "ph-lightbulb")
_VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
_ANY_ID = re.compile(r"""\sid\s*=\s*["']([^"']+)["']""")
_H3 = re.compile(r"<h3\b([^>]*)>(.*?)</h3\s*>", re.S | re.I)
_NUMBERED = re.compile(r"\s*3\.\d+\b")
_WRAPPER_BEFORE = re.compile(r"(?:<(?:div|section|article)\b[^>]*>\s*)+$", re.I)
_APPLIES = re.compile(r"Áp dụng mục\s+2\.\d", re.I)
_MARKED = re.compile(r"`([^`]+)`|(?<![\w*])\*\*(?=[^\s*])([^*]+)(?<!\s)\*\*(?![\w*])")
_SAFE_ID = re.compile(r"[A-Za-z][\w-]*", re.A)


def _plain(value) -> str:
    """Một dòng chữ thường từ chuỗi Markdown của mô hình: bỏ cặp ` và cặp ** bọc chữ, giữ **kwargs và 2 ** 3.
    Không phải chuỗi thì coi như trống."""
    if not isinstance(value, str):
        return ""
    return _one_line(_MARKED.sub(lambda m: m.group(1) or m.group(2), value))


def _one_line(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _text_of(fragment: str) -> str:
    """Chữ của một đoạn HTML; dấu * hay ` trong đó là nội dung, không phải Markdown."""
    return _one_line(BeautifulSoup(fragment, "html.parser").get_text())


# ---------- khung thẻ và hộp thoại ----------

def _cards(items: list[dict], cta: str, hint: str) -> str:
    """items: anchor, kicker (HTML), label, heading, short, summary, body (HTML đã cân thẻ)."""
    esc = html.escape
    cards, dialogs = [], []
    for k, item in enumerate(items):
        modal = f"modal-{item['anchor']}"
        summary = (f'<span class="ks-card-summary block text-sm text-slate-600 leading-relaxed flex-1">{esc(item["summary"])}</span>'
                   if item["summary"] else "")
        cards.append(
            f'<button type="button" id="{item["anchor"]}" onclick="openModal(\'{modal}\')" class="ks-card text-left h-full flex flex-col '
            'p-5 rounded-xl border border-slate-200 bg-white hover:border-rikkei-red hover:shadow-md scroll-mt-24">'
            f'{item["kicker"]}<span class="block font-montserrat font-bold text-base text-slate-900 mb-2">{esc(item["short"])}</span>'
            f'{summary}<span class="mt-4 inline-flex items-center gap-1.5 text-sm font-semibold text-rikkei-red">{cta} '
            '<i class="ph-bold ph-arrow-right"></i></span></button>')
        prev_btn = "<span></span>"
        if k:
            other = items[k - 1]
            prev_btn = (f'<button type="button" onclick="switchModal(\'{modal}\', \'modal-{other["anchor"]}\')" class="px-3 py-2 rounded-lg '
                        'border border-slate-200 bg-white text-sm font-semibold text-slate-700 hover:text-rikkei-red inline-flex '
                        f'items-center gap-1.5"><i class="ph-bold ph-arrow-left"></i> {esc(other["short"])}</button>')
        if k < len(items) - 1:
            other = items[k + 1]
            next_btn = (f'<button type="button" onclick="switchModal(\'{modal}\', \'modal-{other["anchor"]}\')" class="px-3 py-2 rounded-lg '
                        'bg-rikkei-red text-white text-sm font-semibold inline-flex items-center gap-1.5">'
                        f'{esc(other["short"])} <i class="ph-bold ph-arrow-right"></i></button>')
        else:
            next_btn = (f'<button type="button" onclick="closeModal(\'{modal}\')" class="px-3 py-2 rounded-lg bg-rikkei-red text-white '
                        'text-sm font-semibold">Đóng và đọc tiếp</button>')
        dialogs.append(
            f'<dialog id="{modal}" class="ks-modal" aria-labelledby="{modal}-title">\n'
            f'<div class="ks-modal-head"><div><p class="text-xs font-semibold text-rikkei-red m-0">{esc(item["label"])}</p>'
            f'<h3 id="{modal}-title" class="font-montserrat font-bold text-xl text-slate-900 m-0">{esc(item["heading"])}</h3></div>'
            f'<button type="button" onclick="closeModal(\'{modal}\')" class="p-2 rounded-lg text-slate-500 hover:text-rikkei-red '
            'hover:bg-slate-100" title="Đóng"><i class="ph-bold ph-x text-lg"></i></button></div>\n'
            f'<div class="ks-modal-body space-y-4">{item["body"]}</div>\n'
            f'<div class="ks-modal-foot">{prev_btn}{next_btn}</div>\n</dialog>')
    cols = "sm:grid-cols-3" if len(items) == 3 else "sm:grid-cols-2"
    return (f'<p class="ks-card-hint text-sm text-slate-500 flex items-center gap-1.5"><i class="ph-bold ph-cursor-click"></i> {hint}</p>\n'
            f'<div class="grid grid-cols-1 {cols} gap-4 my-4">\n' + "\n".join(cards) + "\n</div>\n" + "\n".join(dialogs))


# ---------- khối định hướng ----------

def _orientation_body(fragment) -> str:
    """Nội dung một phần định hướng: cân thẻ, bỏ mã chạy được, id và tiêu đề (khối chỉ có đúng 3 h3 của hộp thoại)."""
    if not isinstance(fragment, str):
        return ""
    soup = BeautifulSoup(fragment, "html.parser")
    for comment in soup.find_all(string=lambda s: isinstance(s, Comment)):
        comment.extract()
    for tag in soup.find_all(["script", "style", "iframe", "object", "embed", "form", "button", "input", "textarea", "select",
                              "meta", "link", "base", "noscript", "template", "frame", "frameset", "applet", "animate", "set"]):
        tag.decompose()
    for tag in soup.find_all(["section", "article", "main", "aside", "dialog", "code"]):
        tag.unwrap()
    for tag in soup.find_all(True):
        if re.fullmatch(r"h[1-6]", tag.name):
            tag.name, tag.attrs = "p", {"class": "font-semibold text-slate-900"}
        elif tag.name == "pre":
            tag.name, tag.attrs = "p", {"class": "font-mono text-sm whitespace-pre-wrap"}
        for name in list(tag.attrs):
            # Trình duyệt bỏ qua khoảng trắng và ký tự điều khiển trong tên giao thức.
            value = re.sub(r"[\x00-\x20]+", "", str(tag.attrs[name])).lower()
            if name == "id" or name.startswith("on") or name == "srcdoc" or value.startswith(("javascript:", "vbscript:", "data:text")):
                del tag.attrs[name]
    if not soup.get_text(strip=True) and not soup.find(["img", "svg"]):
        return ""
    return str(soup).strip()


def render_orientation(parts: list[dict]) -> str:
    """Khối định hướng của lesson đầu môn, đặt trước Mục 1. Không có phần nào đủ tiêu đề và nội dung thì trả chuỗi rỗng."""
    items = []
    for part in parts if isinstance(parts, list) else []:
        if not isinstance(part, dict):
            continue
        title, body = _plain(part.get("title")), _orientation_body(part.get("html"))
        if not title or not body:
            continue
        icon = _ORIENTATION_ICONS[len(items) % len(_ORIENTATION_ICONS)]
        items.append({"anchor": f"card-orientation-{len(items) + 1}", "label": _ORIENTATION_TITLE, "heading": title, "short": title,
                      "kicker": f'<i class="ph-bold {icon} text-2xl text-rikkei-red mb-2 block"></i>',
                      "summary": _plain(part.get("summary")), "body": body})
    if not items:
        return ""
    return ('<section id="course-orientation" class="mb-10 scroll-mt-24 p-5 sm:p-6 rounded-2xl border border-slate-200 bg-slate-50">\n'
            '<h2 class="font-montserrat font-bold text-2xl text-slate-900 mb-2 flex items-center gap-2">'
            f'<i class="ph-bold ph-compass text-rikkei-red"></i> {_ORIENTATION_TITLE}</h2>\n'
            + _cards(items, "Xem chi tiết", "Bấm vào từng thẻ để xem chi tiết.") + "\n</section>")


# ---------- Học cùng AI ----------

def render_learn_with_ai(block: dict) -> str:
    """Hộp "Học cùng AI" ở Mục 5, trước câu hỏi tự kiểm tra. Ý trống thì bỏ; không còn ý nào thì trả chuỗi rỗng."""
    block = block if isinstance(block, dict) else {}
    rows = []
    for key, label in (("prompt", "Câu lệnh mẫu"), ("verify", "Kiểm chứng")):
        text = re.sub(rf"^{label}\s*:\s*", "", _plain(block.get(key)), flags=re.I)
        if text:
            rows.append(f"<li><strong>{label}:</strong> {html.escape(text)}</li>")
    if not rows:
        return ""
    return ('<aside id="learn-with-ai" class="p-4 rounded-xl border border-sky-200 bg-sky-50/60 text-slate-800 my-6">\n'
            '<p class="font-bold text-sky-900 mb-2 flex items-center gap-2"><i class="ph-bold ph-sparkle"></i> Học cùng AI</p>\n'
            '<ul class="list-disc pl-5 space-y-1 text-sm leading-relaxed">' + "".join(rows) + "</ul>\n</aside>")


# ---------- thẻ ví dụ của Mục 3 ----------

class _Balance(HTMLParser):
    """Kiểm thẻ mở, đóng có khớp nhau không."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.ok = [], True

    def handle_starttag(self, tag, attrs):
        if tag not in _VOID_TAGS:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        if tag in _VOID_TAGS:
            return
        if self.stack and self.stack[-1] == tag:
            self.stack.pop()
        else:
            self.ok = False


def _balanced(fragment: str) -> str:
    """Đoạn đã cân thẻ được giữ nguyên từng ký tự; đoạn bị cắt giữa khối bọc thì dựng lại cho cân."""
    checker = _Balance()
    checker.feed(fragment)
    checker.close()
    if checker.ok and not checker.stack:
        return fragment
    return str(BeautifulSoup(fragment, "html.parser"))


def render_example_cards(sec3_html: str, summaries: list[str], taken_ids=()) -> str:
    """Tách Mục 3 theo h3 thành thẻ tóm tắt mở hộp thoại; không đủ 3 h3 thì trả nguyên văn.

    Có đủ 3 tiêu đề đánh số "3.x" thì chỉ tách ở các tiêu đề đó, h3 khác là tiêu đề phụ trong ví dụ. Thiếu câu tóm tắt
    thì lấy câu "Áp dụng mục 2.x" của chính ví dụ. taken_ids: id đã có ở phần khác của trang."""
    heads = list(_H3.finditer(sec3_html or ""))
    numbered = [m for m in heads if _NUMBERED.match(_text_of(m.group(2)))]
    if numbered:
        heads = numbered
    if len(heads) < 3:
        return sec3_html
    summaries = summaries if isinstance(summaries, list) else []

    starts = []
    for m in heads:  # khối bọc mở ngay trước tiêu đề thuộc về ví dụ đó
        wrapper = _WRAPPER_BEFORE.search(sec3_html, 0, m.start())
        starts.append(wrapper.start() if wrapper else m.start())
    ends = starts[1:] + [len(sec3_html)]

    # Tiêu đề h3 được thay bằng thẻ nên id của nó dùng lại được, trừ khi phần khác đã có id đó.
    kept = "".join([sec3_html[:heads[0].start()]] + [sec3_html[m.end():n.start()] for m, n in zip(heads, heads[1:])]
                   + [sec3_html[heads[-1].end():]])
    items, used = [], set(taken_ids) | set(_ANY_ID.findall(kept))

    def is_free(anchor: str) -> bool:
        return not {anchor, f"modal-{anchor}", f"modal-{anchor}-title"} & used

    for k, (m, start, end) in enumerate(zip(heads, starts, ends), 1):
        heading = _text_of(m.group(2)) or f"Ví dụ {k}"
        found = re.search(r"""\bid\s*=\s*["']([^"']*)["']""", m.group(1))
        anchor = found.group(1) if found else ""
        if not _SAFE_ID.fullmatch(anchor) or not is_free(anchor):
            anchor = next(a for a in chain([f"example-{k}"], (f"example-{k}-{n}" for n in count(2))) if is_free(a))
        used |= {anchor, f"modal-{anchor}", f"modal-{anchor}-title"}
        body = _balanced(sec3_html[start:m.start()] + sec3_html[m.end():end]).strip()
        summary = _plain(summaries[k - 1]) if k <= len(summaries) else ""
        if not summary:
            paragraphs = (_one_line(p.get_text()) for p in BeautifulSoup(body, "html.parser").find_all("p"))
            summary = next((p for p in paragraphs if _APPLIES.match(p)), "")
        items.append({"anchor": anchor, "label": f"Ví dụ {k}", "heading": heading,
                      "short": re.sub(r"^\d+\.\d+\.?\s*", "", heading) or heading,
                      "kicker": f'<span class="block text-xs font-semibold text-rikkei-red mb-1">Ví dụ {k}</span>',
                      "summary": summary, "body": body})
    has_sandbox = 'id="code-sb-' in sec3_html
    hint = "Bấm vào từng ví dụ để xem chi tiết" + (" và chạy mã." if has_sandbox else ".")
    intro = _balanced(sec3_html[:starts[0]]).strip()
    return (intro + "\n" if intro else "") + _cards(items, "Xem ví dụ", hint)
