"""Dựng reading.html từ reading.md theo khung bài đọc KS26 đã duyệt (docs/ks26/mau/reading_ks26.html).

reading.md là nguồn sự thật; HTML được sinh lại từ nó nên hai bản không lệch nhau.

Quy ước trong reading.md (chú thích HTML, không hiển thị, không tính số từ):
    <!-- sandbox -->                       khối ```python (Pyodide) hoặc ```javascript (chạy ngay trong trang) là khung chạy mã
    <!-- sandbox prelude=a,b -->           như trên, chạy ẩn trước các hàm của prelude a, b
    <!-- static title="..." -->            khối mã tĩnh có tiêu đề
    <!-- static title="..." prelude-id=a -->  khối tĩnh, đồng thời các hàm def trong khối thành prelude "a"
    <!-- sandbox prelude-id=b -->          khung chạy, các hàm def trong khối thành prelude "b"
    <!-- bad -->                           khối mã "cách sai cần tránh" (khung đỏ)
    ```text ngay sau một khung chạy/khối tĩnh  -> "Kết quả mong đợi" (thu gọn)
    "Yêu cầu bài toán: ..."               -> hộp yêu cầu màu xanh
    "*Hình 1.1: ...*"                      -> hình minh họa (hero.svg cùng thư mục) + chú thích
    "## Định hướng môn học"                -> khối định hướng trước Mục 1 (lesson đầu môn)
    "**Học cùng AI ...**" + danh sách       -> hộp "Học cùng AI"
    "**Câu N.** ..." + "- A. ..."          -> câu tự kiểm tra; đáp án và giải thích trong selftest.json
    Mục 2.4 / "Mô phỏng"                    -> chèn sim.html (và sim.js) sau đoạn văn của mục
    <!-- layout=cards --> ngay dưới "## ..." -> mỗi "### ..." thành một thẻ tóm tắt; bấm thẻ mở hộp thoại
                                              (modal) chứa toàn bộ nội dung mục con. Dùng cho khối định hướng
                                              và Mục 3 (ví dụ). Dòng "Tóm tắt: ..." đầu mục con là nội dung thẻ.
    ```text ngay sau khung chạy               -> "Kết quả mong đợi" hiện ngay dưới mã; sau khi bấm chạy,
                                              trang so khớp và báo "Khớp" hoặc "Chưa khớp".

Tệp đi kèm trong thư mục bài đọc: hero.svg, sim.html, sim.js, selftest.json
    selftest.json: {"q1": {"answer": "B", "explanation": "..."}, ...}
Tệp dùng chung: reference/ks26_page.css, reference/ks26_page.js (thư mục skill).
Hệ thiết kế KS26 (docs/ks26/KS26_DESIGN_SYSTEM.md): sau khi dựng, trang được áp reference/ks26_design.css bằng
scripts/apply_design.py (phông Space Grotesk, tông ấm, khung mã tối, nhãn "Mã môn · Session · Lesson · Bài đọc").

Cách dùng:
    python md_to_reading_html.py "<.../reading>"    -> ghi "<.../reading>/reading.html"
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from apply_design import apply as apply_design  # noqa: E402


def eyebrow_for(folder: Path) -> str:
    """Nhãn đầu bài "IT-301 · Session 01 · Lesson 02 · Bài đọc" suy từ tên thư mục (.../<Môn>/Session NN - .../Lesson NN - .../reading)."""
    parts = []
    lesson, session, course = folder.resolve().parent, folder.resolve().parent.parent, folder.resolve().parent.parent.parent
    m = re.match(r"([A-Z]{2,}-?\d+)", course.name)
    if m:
        parts.append(m.group(1))
    for d, word in ((session, "Session"), (lesson, "Lesson")):
        m = re.match(rf"{word}\s*(\d+)", d.name, re.I)
        if m:
            parts.append(f"{word} {int(m.group(1)):02d}")
    return " · ".join(parts + ["Bài đọc"]) if parts else ""
E = html.escape


def inline(t: str) -> str:
    t = E(t, quote=False)
    t = re.sub(r"\*\*`([^`]+)`\*\*", r'<strong class="font-semibold text-slate-900"><code class="px-1.5 py-0.5 rounded bg-slate-100 text-rikkei-red font-mono text-sm">\1</code></strong>', t)
    t = re.sub(r"`([^`]+)`", r'<code class="px-1.5 py-0.5 rounded bg-slate-100 text-rikkei-red font-mono text-sm">\1</code>', t)
    t = re.sub(r"\*\*([^*]+)\*\*", r'<strong class="font-semibold text-slate-900">\1</strong>', t)
    return t


def para(t):
    return f'<p class="text-slate-600 leading-relaxed">{inline(t)}</p>'


def ul(items):
    return '<ul class="list-disc pl-6 space-y-2 text-slate-600">' + "".join(f"<li>{inline(i)}</li>" for i in items) + "</ul>"


def table(lines):
    # "\|" là dấu gạch đứng trong ô (ví dụ toán tử ||), không phải ranh giới cột
    rows = [[c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", l.strip().strip("|"))] for l in lines if not re.match(r"^\|\s*-", l)]
    th = "".join(f'<th class="px-4 py-3 text-left">{inline(c)}</th>' for c in rows[0])
    tb = "".join("<tr>" + "".join(f'<td class="px-4 py-3">{inline(c)}</td>' for c in r) + "</tr>" for r in rows[1:])
    return f'<div class="overflow-x-auto my-6"><table class="w-full text-sm"><thead><tr>{th}</tr></thead><tbody>{tb}</tbody></table></div>'


def defs_only(code: str) -> str:
    out, keep = [], False
    for line in code.split("\n"):
        if line.startswith(("def ", "class ", "@")):
            keep = True
        elif line and not line.startswith((" ", "\t")):
            keep = False
        if keep:
            out.append(line)
    return "\n".join(out).strip() + "\n"


class Builder:
    def __init__(self, folder: Path):
        self.folder = folder
        self.md = (folder / "reading.md").read_text(encoding="utf-8")
        self.sb = 0
        self.has_python_sandbox = False
        self.cc = 0
        self.preludes: dict[str, str] = {}
        st = folder / "selftest.json"
        self.selftest = json.loads(st.read_text(encoding="utf-8")) if st.exists() else {}
        self.sim_html = (folder / "sim.html").read_text(encoding="utf-8") if (folder / "sim.html").exists() else ""
        self.sim_js = (folder / "sim.js").read_text(encoding="utf-8") if (folder / "sim.js").exists() else ""
        self.hero = (folder / "hero.svg").read_text(encoding="utf-8") if (folder / "hero.svg").exists() else ""
        self.toc = []

    # ---------- components ----------
    def code_card(self, code, title, lang="python", bad=False):
        self.cc += 1
        cid = f"static-code-{self.cc}"
        if bad:
            return f'''<div class="my-5 rounded-xl border border-rose-200 bg-rose-50 p-4">
<div class="flex items-center gap-2 text-rose-700 font-bold text-sm mb-3"><i class="ph-bold ph-x-circle"></i><span>Cách sai cần tránh</span></div>
<pre class="m-0 overflow-x-auto"><code id="{cid}" class="hljs language-{lang}">{E(code.rstrip(), quote=False)}</code></pre></div>'''
        return f'''<div class="my-5 rounded-xl overflow-hidden border border-slate-200 bg-slate-50 shadow-sm">
<div class="px-3.5 py-2 bg-slate-100 text-xs text-slate-700 border-b border-slate-200 flex justify-between items-center">
<span class="flex items-center gap-2"><span class="w-3 h-3 rounded-full inline-block" style="background:#ff5f56"></span><span class="w-3 h-3 rounded-full inline-block" style="background:#ffbd2e"></span><span class="w-3 h-3 rounded-full inline-block" style="background:#27c93f"></span><span class="ml-2 font-semibold text-slate-800">{E(title)}</span></span>
<button type="button" onclick="copySandboxCode('{cid}', this)" class="hover:text-rikkei-red px-2.5 py-1 rounded-md bg-white border border-slate-200 text-slate-600 text-xs flex items-center gap-1" title="Sao chép mã nguồn"><i class="ph-bold ph-copy text-xs"></i> Sao chép</button>
</div>
<pre class="m-0 overflow-x-auto"><code id="{cid}" class="hljs language-{lang}">{E(code.rstrip(), quote=False)}</code></pre></div>'''

    def sandbox(self, code, prelude_ids, lang="python"):
        self.sb += 1
        js = lang in ("javascript", "js")
        runner = "runJsCode" if js else "runPythonCode"
        self.has_python_sandbox = self.has_python_sandbox or not js
        n = self.sb
        c = code.rstrip()
        pre = ",".join(prelude_ids)
        note = ""
        if prelude_ids:
            note = '<p class="px-3 pt-2 text-xs text-slate-500">Khung chạy đã nạp sẵn các hàm ở mục trước.</p>'
        return f'''<div class="border border-slate-200 rounded-xl overflow-hidden shadow-sm my-5 bg-slate-50">{note}
<div class="relative bg-slate-50 text-slate-800 font-mono text-sm border-b border-slate-200">
<div class="absolute top-2.5 right-2.5 flex items-center gap-1.5 z-10 bg-white px-2 py-1 rounded-md border border-slate-200 shadow-sm">
<button type="button" onclick="clearSandbox('code-sb-{n}', 'output-sb-{n}', 'container-sb-{n}')" class="p-1 rounded hover:bg-slate-100 text-slate-500 hover:text-rikkei-red" title="Khôi phục mã gốc"><i class="ph-bold ph-arrow-counter-clockwise text-xs"></i></button>
<button type="button" onclick="{runner}('code-sb-{n}', 'output-sb-{n}', 'container-sb-{n}')" class="p-1 rounded hover:bg-slate-100 text-slate-500 hover:text-rikkei-red" title="Chạy chương trình"><i class="ph-bold ph-play text-xs"></i></button>
<button type="button" onclick="copySandboxCode('code-sb-{n}', this)" class="p-1 rounded hover:bg-slate-100 text-slate-500 hover:text-rikkei-red" title="Sao chép"><i class="ph-bold ph-copy text-xs"></i></button>
</div>
<pre class="m-0 p-0 bg-transparent"><code id="code-sb-{n}" class="language-{"javascript" if js else "python"}" contenteditable="true" spellcheck="false" data-prelude="{pre}" data-original="{E(c)}" style="display:block; padding:0.75rem 7rem 0.75rem 0.75rem; outline:none; white-space:pre; overflow-x:auto;">{E(c, quote=False)}</code></pre>
</div>
<div id="container-sb-{n}" class="hidden bg-slate-100 border-t border-slate-200 p-3.5">
<p class="text-slate-700 text-xs font-bold flex items-center gap-1.5 mb-1"><i class="ph-bold ph-terminal text-rikkei-red"></i> Kết quả chạy</p>
<pre id="output-sb-{n}" class="font-mono text-sm text-slate-800 bg-white p-2.5 rounded-lg border border-slate-200 whitespace-pre-wrap m-0"></pre>
<p id="match-sb-{n}" class="hidden mt-2 text-xs font-semibold"></p>
</div><!--EXPECTED--></div>'''

    def expected_in_sandbox(self, text):
        n = self.sb
        return (f'<div class="border-t border-slate-200 bg-white px-3.5 py-2.5"><p class="text-xs font-bold text-slate-600 mb-1 flex items-center gap-1.5"><i class="ph-bold ph-check-square-offset text-emerald-600"></i> Kết quả mong đợi</p>'
                f'<pre id="expected-sb-{n}" class="font-mono text-sm text-slate-700 whitespace-pre-wrap m-0">{E(text.rstrip(), quote=False)}</pre></div>')

    @staticmethod
    def expected(text):
        return f'<div class="my-3 rounded-lg border border-slate-200 bg-white px-3.5 py-2.5"><p class="text-xs font-bold text-slate-600 mb-1">Kết quả khi chạy</p><pre class="font-mono text-sm text-slate-700 whitespace-pre-wrap m-0">{E(text.rstrip(), quote=False)}</pre></div>'

    @staticmethod
    def req(text):
        text = text[:1].upper() + text[1:]
        return f'<div class="p-4 rounded-xl border border-sky-200 bg-sky-50/60 text-slate-800 my-4"><p class="font-bold text-sky-900 mb-1 flex items-center gap-2"><i class="ph-bold ph-target"></i> Yêu cầu bài toán</p><p class="text-sm leading-relaxed m-0">{inline(text)}</p></div>'

    # ---------- block parser ----------
    def render_blocks(self, text, section_no=None):
        lines = text.split("\n")
        out, i, hint = [], 0, None
        last_code = False
        questions = []
        while i < len(lines):
            line = lines[i]
            if not line.strip():
                i += 1
                continue
            m = re.match(r"<!--\s*(.*?)\s*-->", line.strip())
            if m:
                hint = m.group(1)
                i += 1
                continue
            if line.startswith("```"):
                lang = line[3:].strip() or "text"
                j = i + 1
                while not lines[j].startswith("```"):
                    j += 1
                code = "\n".join(lines[i + 1:j]) + "\n"
                i = j + 1
                h = hint or ""
                hint = None
                pid = re.search(r"prelude-id=(\w+)", h)
                if pid:
                    self.preludes[pid.group(1)] = defs_only(code)
                if lang == "text" and last_code and not h:
                    if "<!--EXPECTED-->" in out[-1]:
                        out[-1] = out[-1].replace("<!--EXPECTED-->", self.expected_in_sandbox(code))
                    else:
                        out.append(self.expected(code))
                    last_code = False
                    continue
                if h.startswith("sandbox"):
                    pre = re.search(r"prelude=([\w,]+)", h)
                    ids = pre.group(1).split(",") if pre else []
                    out.append(self.sandbox(code, ids, lang))
                elif h.startswith("bad"):
                    out.append(self.code_card(code, "", lang, bad=True))
                else:
                    t = re.search(r'title="([^"]+)"', h)
                    out.append(self.code_card(code, t.group(1) if t else "Mã nguồn minh họa", "plaintext" if lang == "text" else lang))
                last_code = True
                continue
            last_code = False
            if line.startswith("|"):
                j = i
                while j < len(lines) and lines[j].startswith("|"):
                    j += 1
                out.append(table(lines[i:j]))
                i = j
                continue
            if line.startswith("- "):
                j = i
                items = []
                while j < len(lines) and lines[j].startswith("- "):
                    items.append(lines[j][2:])
                    j += 1
                if questions and questions[-1]["opts"] is None:
                    questions[-1]["opts"] = items
                elif out and out[-1] == "__AI__":
                    out[-1] = f'<div id="learn-with-ai" class="p-4 rounded-xl border border-sky-200 bg-sky-50/60 text-slate-800 my-4"><p class="font-bold text-sky-900 mb-2 flex items-center gap-2"><i class="ph-bold ph-sparkle"></i> {E(self.ai_title)}</p>{ul(items)}</div>'
                elif out and out[-1] == "__REFS__":
                    links = ""
                    for it in items:
                        name, url = it.rsplit(": ", 1)
                        links += f'<li><a href="{E(url)}" target="_blank" rel="noopener noreferrer" class="text-rikkei-red hover:underline inline-flex items-center gap-2 font-medium"><i class="ph-bold ph-link text-sm"></i> {E(name)}</a></li>'
                    out[-1] = f'<p class="font-semibold text-slate-900 mb-2">Tài liệu tham khảo</p><ul class="space-y-2 list-none pl-0 mb-4">{links}</ul>'
                else:
                    out.append(ul(items))
                i = j
                continue
            if line.startswith("### "):
                title = line[4:].strip()
                num = re.match(r"(\d+)\.(\d+)\.", title)
                anchor = f"sec-{num.group(1)}-{num.group(2)}" if num else "sub-" + str(len(out))
                if num:
                    self.toc_sub.append((anchor, title))
                out.append(f'<h3 id="{anchor}" class="font-montserrat font-bold text-xl text-slate-900 mt-8 mb-3">{E(title)}</h3>')
                self.cur_sub = title
                i += 1
                continue
            if line.startswith("*Hình"):
                cap = line.strip("*")
                out.append(f'<figure class="my-6">{self.hero}<figcaption class="text-center text-sm text-slate-500 italic mt-3">{E(cap)}</figcaption></figure>')
                i += 1
                continue
            if line.startswith("**Học cùng AI"):
                self.ai_title = line.strip("*")
                out.append("__AI__")
                i += 1
                continue
            if line.startswith("Tài liệu tham khảo"):
                out.append("__REFS__")
                i += 1
                continue
            q = re.match(r"\*\*Câu (\d+)\.\*\*\s*(.+)", line)
            if q:
                questions.append({"n": int(q.group(1)), "q": q.group(2), "opts": None})
                out.append(f"__Q{q.group(1)}__")
                i += 1
                continue
            if line.startswith("Yêu cầu bài toán:"):
                out.append(self.req(line.split(":", 1)[1].strip()))
            else:
                out.append(para(line))
                if self.cur_sub and ("Mô phỏng" in self.cur_sub) and self.sim_html and not getattr(self, "sim_done", False):
                    out.append(self.sim_html)
                    self.sim_done = True
            i += 1
        # self-test
        html_out = "\n".join(out)
        if questions:
            for qd in questions:
                k = f"q{qd['n']}"
                info = self.selftest.get(k, {})
                labels = "".join(f'<label class="flex items-center gap-3 p-3 rounded-lg border border-slate-200 bg-white cursor-pointer"><input type="radio" name="{k}" value="{o[0]}" class="accent-rikkei-red" /><span>{inline(o)}</span></label>' for o in qd["opts"])
                block = f'''<div class="selftest-question border border-slate-200 rounded-xl p-5 mb-4 bg-slate-50"><p class="font-semibold text-slate-900 mb-3">Câu {qd['n']}. {inline(qd['q'])}</p><div class="space-y-2">{labels}</div><div id="feedback-{k}" class="selftest-answer hidden mt-3 p-3 rounded-lg border text-sm"><strong>Đáp án: {E(info.get('answer', '?'))}</strong>. {E(info.get('explanation', ''))}</div></div>'''
                html_out = html_out.replace(f"__Q{qd['n']}__", block)
            html_out += '\n<button type="button" id="btn-check-answers" onclick="checkSelfTest()" class="w-full py-3 bg-rikkei-red text-white font-bold text-sm rounded-xl">Kiểm tra đáp án</button><div id="selftest-result" class="hidden mt-4 p-4 rounded-xl border border-slate-200 text-sm font-semibold text-center"></div>'
        return html_out

    # ---------- thẻ tóm tắt + hộp thoại ----------
    def render_cards(self, rest, kind, sec_no=None):
        """rest: nội dung dưới "## ..." (đã bỏ dòng <!-- layout=cards -->)."""
        chunks = re.split(r"^### ", rest, flags=re.M)
        intro, subs = chunks[0], chunks[1:]
        html_intro = self.render_blocks(intro) if intro.strip() else ""
        icons = ["ph-map-trifold", "ph-target", "ph-hand-heart", "ph-lightbulb"]
        items = []
        for k, sub in enumerate(subs):
            head, body = (sub.split("\n", 1) + [""])[:2]
            head = head.strip()
            m = re.match(r"(\d+)\.(\d+)\.\s*(.+)", head)
            short = m.group(3) if m else head
            anchor = f"sec-{m.group(1)}-{m.group(2)}" if m else f"card-{kind}-{k + 1}"
            summary = ""
            keep = []
            for ln in body.split("\n"):
                if ln.startswith("Tóm tắt:") and not summary:
                    summary = ln.split(":", 1)[1].strip()
                else:
                    keep.append(ln)
            self.cur_sub = head
            content = self.render_blocks("\n".join(keep))
            if m:
                self.toc_sub.append((anchor, head))
            items.append((anchor, head, short, summary, content))
        cards, dialogs = "", ""
        for k, (anchor, head, short, summary, content) in enumerate(items):
            mid = f"modal-{anchor}"
            if kind == "examples":
                kicker = f'<span class="block text-xs font-semibold text-rikkei-red mb-1">Ví dụ {k + 1}</span>'
                cta = "Xem ví dụ"
            else:
                kicker = f'<i class="ph-bold {icons[k % len(icons)]} text-2xl text-rikkei-red mb-2 block"></i>'
                cta = "Xem chi tiết"
            cards += (f'<button type="button" id="{anchor}" onclick="openModal(\'{mid}\')" class="ks-card text-left h-full flex flex-col p-5 rounded-xl border border-slate-200 bg-white hover:border-rikkei-red hover:shadow-md scroll-mt-24">'
                      f'{kicker}<span class="block font-montserrat font-bold text-base text-slate-900 mb-2">{E(short)}</span>'
                      f'<span class="block text-sm text-slate-600 leading-relaxed flex-1">{inline(summary)}</span>'
                      f'<span class="mt-4 inline-flex items-center gap-1.5 text-sm font-semibold text-rikkei-red">{cta} <i class="ph-bold ph-arrow-right"></i></span></button>')
            prev_btn = next_btn = '<span></span>'
            if k > 0:
                prev_btn = f'<button type="button" onclick="switchModal(\'{mid}\', \'modal-{items[k - 1][0]}\')" class="px-3 py-2 rounded-lg border border-slate-200 bg-white text-sm font-semibold text-slate-700 hover:text-rikkei-red inline-flex items-center gap-1.5"><i class="ph-bold ph-arrow-left"></i> {E(items[k - 1][2])}</button>'
            if k < len(items) - 1:
                next_btn = f'<button type="button" onclick="switchModal(\'{mid}\', \'modal-{items[k + 1][0]}\')" class="px-3 py-2 rounded-lg bg-rikkei-red text-white text-sm font-semibold inline-flex items-center gap-1.5">{E(items[k + 1][2])} <i class="ph-bold ph-arrow-right"></i></button>'
            else:
                next_btn = f'<button type="button" onclick="closeModal(\'{mid}\')" class="px-3 py-2 rounded-lg bg-rikkei-red text-white text-sm font-semibold">Đóng và đọc tiếp</button>'
            label = f"Ví dụ {k + 1}" if kind == "examples" else "Định hướng môn học"
            dialogs += (f'<dialog id="{mid}" class="ks-modal" aria-labelledby="{mid}-title">'
                        f'<div class="ks-modal-head"><div><p class="text-xs font-semibold text-rikkei-red m-0">{label}</p><h3 id="{mid}-title" class="font-montserrat font-bold text-xl text-slate-900 m-0">{E(short)}</h3></div>'
                        f'<button type="button" onclick="closeModal(\'{mid}\')" class="p-2 rounded-lg text-slate-500 hover:text-rikkei-red hover:bg-slate-100" title="Đóng"><i class="ph-bold ph-x text-lg"></i></button></div>'
                        f'<div class="ks-modal-body space-y-4">{content}</div>'
                        f'<div class="ks-modal-foot">{prev_btn}{next_btn}</div></dialog>')
        cols = "sm:grid-cols-3" if len(items) == 3 else "sm:grid-cols-2"
        hint = "Bấm vào từng ví dụ để xem chi tiết và chạy mã." if kind == "examples" else "Bấm vào từng thẻ để xem chi tiết."
        return f'{html_intro}<p class="text-sm text-slate-500 flex items-center gap-1.5"><i class="ph-bold ph-cursor-click"></i> {hint}</p><div class="grid grid-cols-1 {cols} gap-4 my-4">{cards}</div>{dialogs}'

    def build(self):
        md = self.md
        title = re.search(r"^# (.+)$", md, re.M).group(1).strip()
        parts = re.split(r"^## ", md, flags=re.M)[1:]
        body = ""
        for part in parts:
            head, rest = part.split("\n", 1)
            head = head.strip()
            self.toc_sub, self.cur_sub = [], None
            cards = "<!-- layout=cards -->" in rest
            rest = rest.replace("<!-- layout=cards -->", "", 1)
            if head.startswith("Định hướng"):
                content = self.render_cards(rest, "orientation") if cards else self.render_blocks(rest)
                content = content.replace('class="font-montserrat font-bold text-xl text-slate-900 mt-8 mb-3"', 'class="font-montserrat font-bold text-lg text-slate-900 mt-6 mb-2"')
                body += f'<section id="course-orientation" class="mb-10 scroll-mt-24 p-5 sm:p-6 rounded-2xl border border-slate-200 bg-slate-50"><h2 class="font-montserrat font-bold text-2xl text-slate-900 mb-2 flex items-center gap-2"><i class="ph-bold ph-compass text-rikkei-red"></i> {E(head)}</h2>{content}</section>\n'
                self.toc.append(("course-orientation", head, []))
                continue
            n = re.match(r"(\d+)\.", head).group(1)
            content = self.render_cards(rest, "examples", n) if cards else self.render_blocks(rest, n)
            body += f'<section id="section-{n}" class="mb-10 scroll-mt-24"><h2 class="font-montserrat font-bold text-2xl text-slate-900 mb-4">{E(head)}</h2><div class="space-y-4">{content}</div></section>\n'
            self.toc.append((f"section-{n}", head, list(self.toc_sub)))
        # "mục 3.2" trong văn bản trỏ tới mục con nằm trong hộp thoại -> liên kết mở hộp thoại
        def _link(m):
            mid = f"modal-sec-{m.group(2)}-{m.group(3)}"
            if f'id="{mid}"' not in body:
                return m.group(0)
            return f'<a href="#sec-{m.group(2)}-{m.group(3)}" onclick="openModal(\'{mid}\'); return false;" class="text-rikkei-red font-medium hover:underline">{m.group(1)} {m.group(2)}.{m.group(3)}</a>'
        body = re.sub(r"(?<![\w-])([Mm]ục) (\d)\.(\d)(?![\d.]\d)", _link, body)
        toc = mtoc = ""
        for sid, label, subs in self.toc:
            toc += f'<a href="#{sid}" class="toc-link pl-4 py-1.5 border-l-2 border-transparent font-semibold">{E(label)}</a>'
            if subs:
                toc += '<div class="pl-6 space-y-1 text-xs">' + "".join(f'<a href="#{a}" class="block py-1 text-slate-500 hover:text-rikkei-red">{E(t)}</a>' for a, t in subs) + "</div>"
            mtoc += f'<a href="#{sid}" onclick="toggleMobileToc()" class="mobile-toc-link p-2 rounded-lg font-semibold hover:bg-slate-100">{E(label)}</a>'
        # Nội dung <script> không giải mã thực thể HTML: giữ nguyên mã, chỉ chặn chuỗi đóng thẻ.
        raw = {k: v.replace("</", "<\\/") for k, v in self.preludes.items()}
        preludes = "".join(f'<script type="text/plain" id="py-prelude-{k}">{v}</script>' for k, v in raw.items())
        keys = {k: v.get("answer") for k, v in self.selftest.items()}
        css = (SKILL / "reference" / "ks26_page.css").read_text(encoding="utf-8")
        js = (SKILL / "reference" / "ks26_page.js").read_text(encoding="utf-8").replace("__SELFTEST_KEYS__", json.dumps(keys))
        runtime = ('<script src="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/languages/python.min.js"></script>\n'
                   '<script src="https://cdn.jsdelivr.net/pyodide/v0.25.0/full/pyodide.js"></script>') if self.has_python_sandbox else ""
        page = f'''<!doctype html>
<html lang="vi">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{E(title)} - Rikkei Education</title>
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Montserrat:wght@700;800&family=JetBrains+Mono:wght@400;500;700&display=swap" rel="stylesheet" />
<script src="https://unpkg.com/@phosphor-icons/web"></script>
<script src="https://cdn.tailwindcss.com"></script>
<script>tailwind.config = {{ theme: {{ extend: {{ colors: {{ rikkei: {{ red: "#be111c", darkred: "#90000a" }} }}, fontFamily: {{ sans: ["Inter", "system-ui", "sans-serif"], montserrat: ["Montserrat", "sans-serif"], mono: ["JetBrains Mono", "monospace"] }} }} }} }};</script>
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/styles/github.min.css" />
<script src="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/highlight.min.js"></script>
{runtime}
<style>{css}</style>
</head>
<body class="bg-slate-50 text-base text-slate-800 font-sans leading-relaxed min-h-screen">
<header class="fixed top-0 left-0 right-0 h-16 bg-white border-b border-slate-200 z-40">
<div class="max-w-[1680px] mx-auto h-full px-6 flex items-center gap-4"><img src="https://rikkei.edu.vn/wp-content/uploads/2025/09/Logo.png" alt="Rikkei Education" class="h-9 object-contain" /><span class="text-sm font-semibold text-slate-500 border-l border-slate-300 pl-4 truncate">{E(title)}</span></div>
<div class="w-full h-1 bg-slate-100"><div id="scroll-progress" class="h-full w-0 bg-rikkei-red"></div></div>
</header>
<main class="max-w-[1680px] mx-auto px-4 sm:px-6 pt-24 pb-16 flex gap-8">
<aside class="w-80 shrink-0 hidden lg:block sticky top-24 h-[calc(100vh-120px)] overflow-y-auto pr-2">
<p class="font-montserrat font-bold text-sm text-slate-700 flex items-center gap-2 mb-4"><i class="ph-bold ph-list-bullets text-rikkei-red"></i> Mục lục bài đọc</p>
<nav class="flex flex-col border-l border-slate-200 space-y-1 text-sm">{toc}</nav>
</aside>
<button type="button" id="mobile-toc-toggle" onclick="toggleMobileToc()" class="lg:hidden fixed bottom-6 right-6 z-50 bg-rikkei-red text-white p-3.5 rounded-full shadow-xl flex items-center justify-center" title="Mở mục lục bài đọc"><i class="ph-bold ph-list text-xl"></i></button>
<div id="mobile-toc-drawer" class="lg:hidden fixed inset-0 z-50 bg-slate-900/40 hidden"><div class="fixed inset-y-0 right-0 w-80 max-w-[85vw] bg-white p-6 shadow-2xl overflow-y-auto">
<div class="flex items-center justify-between pb-4 mb-4 border-b border-slate-200"><p class="font-montserrat font-bold text-base text-slate-900 flex items-center gap-2"><i class="ph-bold ph-list-bullets text-rikkei-red"></i> Mục lục bài đọc</p><button type="button" onclick="toggleMobileToc()" class="p-1 rounded text-slate-500" title="Đóng"><i class="ph-bold ph-x text-lg"></i></button></div>
<nav class="flex flex-col space-y-2 text-sm">{mtoc}</nav></div></div>
<article class="flex-1 min-w-0 bg-white border border-slate-200 rounded-2xl p-5 sm:p-10 shadow-sm">
<div class="border-b border-slate-200 pb-6 mb-8"><h1 class="font-montserrat font-bold text-3xl text-slate-900 leading-tight">{E(title)}</h1></div>
{body}
</article>
</main>
{preludes}
<script>{js}
{self.sim_js}</script>
</body>
</html>'''
        page = apply_design(page, eyebrow_for(self.folder))
        out = self.folder / "reading.html"
        out.write_text(page, encoding="utf-8")
        return out


def main():
    if hasattr(sys.stdout, "reconfigure"):  # console Windows cp1252 không in được tiếng Việt
        sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) != 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        sys.exit(0 if len(sys.argv) == 2 else 2)
    out = Builder(Path(sys.argv[1])).build()
    print(f"Đã ghi {out}")


if __name__ == "__main__":
    main()
