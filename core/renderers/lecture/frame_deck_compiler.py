"""
core/renderers/lecture/frame_deck_compiler.py
Biên dịch outline_bai_giang.md thành slides.html trên KHUNG ĐÃ DUYỆT của skill slide_html
(skills/slide_html/reference/slides_frame.html): đầu trang, CSS, điều hướng go(i), chân trang giữ nguyên;
chỉ các <section class="slide"> được dựng từ outline.

Mỗi slide một ý, không cuộn; mã nguồn và bảng nằm trong tab (hàm paneTab của khung) để slide vừa khung.
"""
from __future__ import annotations

import html
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from core.renderers.lecture.outline_deck_compiler import parse_outline_markdown

FRAME_PATH = Path(__file__).resolve().parents[3] / "skills" / "slide_html" / "reference" / "slides_frame.html"

ROWS_PER_TABLE_SLIDE = 8
ITEMS_PER_SUMMARY_SLIDE = 6
FLOW_LABELS = {"start": "Bắt đầu", "process": "Bước", "decision": "Quyết định", "end": "Kết quả"}

QUIZ_SCRIPT = """
    <script>
      /* ===== Câu hỏi trắc nghiệm trong slide ===== */
      function quizPick(id, btn, letter) {
        var sec = $(id);
        var ok = letter === sec.getAttribute("data-correct");
        sec.querySelectorAll(".pick").forEach(function (b) {
          b.classList.remove("ok", "no");
        });
        btn.classList.add(ok ? "ok" : "no");
        setMsg(id + "-msg", ok ? "ok" : "warn", (ok ? "Đúng. " : "Chưa đúng. ") + esc(sec.getAttribute("data-explain") || ""));
      }
    </script>
"""

EXTRA_STYLE = """
    <style>
      .slide .tbl { font-size: 0.9rem; }
      .slide .tbl th, .slide .tbl td { padding: 0.3rem 0.6rem; }
      .slide .pick.opt { display: flex; gap: 0.6rem; align-items: flex-start; color: #1e293b; font-weight: 500; }
      .slide .pick.opt.ok { color: #065f46; }
      .slide .pick.opt.no { color: #991b1b; }
    </style>
"""


# ---------------------------------------------------------------- văn bản
def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def inline(text: str) -> str:
    """Escape, rồi đổi `mã` thành thẻ kw và **đậm** thành <b>."""
    out = esc(text)
    out = re.sub(r"`([^`]+)`", r'<span class="kw">\1</span>', out)
    out = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", out)
    return out


def strip_group_suffix(title: str) -> Tuple[str, Optional[Tuple[int, int]]]:
    """'Vai trò thuật toán — 1/2' -> ('Vai trò thuật toán', (1, 2))."""
    match = re.search(r"\s*[—–-]\s*(\d+)\s*/\s*(\d+)\s*$", title)
    if not match:
        return title.strip(), None
    return title[: match.start()].strip(), (int(match.group(1)), int(match.group(2)))


# ---------------------------------------------------------------- phân tích thân slide
def parse_blocks(raw_lines: List[str]) -> Dict[str, Any]:
    blocks: Dict[str, Any] = {"groups": [], "codes": [], "table": None, "kv": [], "options": [], "answer": "", "paras": []}
    lines = list(raw_lines)
    i = 0
    current: Optional[Dict[str, Any]] = None
    while i < len(lines):
        s = lines[i].strip()
        if not s or s == "---":
            i += 1
            continue
        if s.startswith("```"):
            lang = s[3:].strip()
            i += 1
            buf: List[str] = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                buf.append(lines[i].rstrip())
                i += 1
            i += 1
            blocks["codes"].append({"lang": lang, "text": "\n".join(buf).strip("\n")})
            continue
        if s.startswith("|"):
            rows: List[List[str]] = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            rows = [r for r in rows if not all(re.fullmatch(r":?-{3,}:?", c) for c in r)]
            if rows:
                blocks["table"] = {"head": rows[0], "rows": rows[1:]}
            continue
        if s.startswith(">"):
            if "Đáp án" in s:
                blocks["answer"] = re.sub(r"^>\s*\S*\s*\*\*[^*]*\*\*\s*", "", s).strip()
            i += 1
            continue
        option = re.match(r"^-\s+([A-D])\.\s+(.*)$", s)
        if option:
            blocks["options"].append((option.group(1), option.group(2).strip()))
            i += 1
            continue
        heading = re.match(r"^\*\*([^*]+)\*\*\s*$", s)
        if heading:
            current = {"title": heading.group(1).strip().rstrip(":"), "items": []}
            blocks["groups"].append(current)
            i += 1
            continue
        pair = re.match(r"^\*\*([^*]+?):\*\*\s*(.+)$", s)
        if pair:
            blocks["kv"].append((pair.group(1).strip(), pair.group(2).strip()))
            i += 1
            continue
        item = re.match(r"^-\s+(.*)$", s)
        if item:
            if current is None:
                current = {"title": "", "items": []}
                blocks["groups"].append(current)
            current["items"].append(item.group(1).strip())
            i += 1
            continue
        blocks["paras"].append(s)
        i += 1
    return blocks


def kv_get(blocks: Dict[str, Any], key_part: str) -> str:
    for key, value in blocks["kv"]:
        if key_part.lower() in key.lower():
            return value
    return ""


# ---------------------------------------------------------------- mảnh HTML
def chip(text: str, cls: str = "bg-red-50 text-rikkei-red") -> str:
    return f'<span class="chip {cls} flex-none">{esc(text)}</span>'


def point(label: str, text: str) -> str:
    return f'<div class="flex gap-3 items-start">{chip(label)}<p class="pt">{inline(text)}</p></div>'


def bullet_list(items: List[str]) -> str:
    lis = "".join(f'<li class="pt">{inline(t)}</li>' for t in items)
    return f'<ul class="list-disc pl-5 flex flex-col gap-2">{lis}</ul>'


def code_card(code: str, name: str = "") -> str:
    dots = '<span class="cc-dot" style="background:#ef4444"></span><span class="cc-dot" style="background:#f59e0b"></span><span class="cc-dot" style="background:#10b981"></span>'
    return f'<div class="codecard"><div class="cc-h">{dots}<span class="ml-2">{esc(name)}</span></div><pre>{esc(code)}</pre></div>'


def table_html(table: Dict[str, Any]) -> str:
    head = "".join(f"<th>{inline(c)}</th>" for c in table["head"])
    body = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in row) + "</tr>" for row in table["rows"])
    return f'<div class="card p-3"><table class="tbl"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def head(label: str, title: str, sub: str) -> str:
    sub_html = f'<p class="h-sub mb-2">{inline(sub)}</p>' if sub else ""
    return f'<div class="flex items-center gap-3 flex-wrap">{chip(label)}<h2 class="h-title">{esc(title)}</h2></div>{sub_html}'


def tabs(panes: List[Tuple[str, str, str]]) -> str:
    """panes: (khóa, nhãn tab, html). Tab đầu tiên được chọn."""
    buttons = "".join(
        f'<button class="pick{" sel" if k == 0 else ""}" data-tab="{key}" onclick="paneTab(this,\'{key}\')">{esc(label)}</button>'
        for k, (key, label, _) in enumerate(panes)
    )
    bodies = "".join(
        f'<div data-pane="{key}" class="flex flex-col gap-3{"" if k == 0 else " hidden"}">{body}</div>'
        for k, (key, _, body) in enumerate(panes)
    )
    return f'<div class="md:col-span-3 flex flex-col gap-3"><div class="flex gap-2 pane-tabs flex-wrap">{buttons}</div>{bodies}</div>'


# ---------------------------------------------------------------- bộ dựng từng loại slide
# Mỗi bộ dựng nhận (slide_id, label, title, sub, blocks, slide) và trả về danh sách thân <section>.
def build_objectives(sid, label, title, sub, b, slide) -> List[str]:
    items = [re.sub(r"^\[[^\]]*\]\s*", "", t) for g in b["groups"] for t in g["items"]]
    items = [re.sub(r"^\d+\.\s*", "", t) for t in items]
    points = "".join(point(str(n), t) for n, t in enumerate(items, 1))
    return [head(label, title, sub) + f'<div class="card p-4 mt-2"><div class="flex flex-col gap-3">{points}</div></div>']


def build_comparison(sid, label, title, sub, b, slide) -> List[str]:
    groups = b["groups"]
    if len(groups) < 2:
        return build_generic(sid, label, title, sub, b, slide)
    cards = ""
    for k, g in enumerate(groups[:2]):
        border = " border-2 border-red-200" if k == 1 else ""
        cards += f'<div class="card p-4{border}"><p class="font-bold text-lg mb-2">{inline(g["title"])}</p>{bullet_list(g["items"])}</div>'
    return [head(label, title, sub) + f'<div class="grid grid-cols-1 md:grid-cols-2 gap-3 mt-2">{cards}</div>']


def build_grid(sid, label, title, sub, b, slide) -> List[str]:
    items = [t for g in b["groups"] for t in g["items"]]
    cards = ""
    for k, text in enumerate(items, 1):
        pair = re.match(r"^\*\*([^*]+?):?\*\*:?\s*(.*)$", text)
        name, body = (pair.group(1).strip(), pair.group(2).strip()) if pair else ("", text)
        name_html = f'<p class="font-bold mb-1">{inline(name)}</p>' if name else ""
        cards += f'<div class="card p-4"><div class="flex gap-3 items-start">{chip(str(k))}<div>{name_html}<p class="pt">{inline(body)}</p></div></div></div>'
    return [head(label, title, sub) + f'<div class="grid grid-cols-1 md:grid-cols-2 gap-3 mt-2">{cards}</div>']


def build_steps(sid, label, title, sub, b, slide) -> List[str]:
    steps = []
    for g in b["groups"]:
        for text in g["items"]:
            tag = re.match(r"^\[([^\]]+)\]\s*(.*)$", text)
            kind, body = (tag.group(1).strip(), tag.group(2).strip()) if tag else ("", text)
            steps.append((FLOW_LABELS.get(kind.lower(), kind or "Bước"), kind.lower() == "decision", body))
    cards = ""
    for k, (kind_label, is_decision, body) in enumerate(steps, 1):
        tone = "bg-amber-100 text-amber-800" if is_decision else "bg-red-50 text-rikkei-red"
        cards += f'<div class="card p-4"><div class="flex gap-3 items-start">{chip(str(k), tone)}<div><p class="lab">{esc(kind_label)}</p><p class="pt">{inline(body)}</p></div></div></div>'
    return [head(label, title, sub) + f'<div class="grid grid-cols-1 md:grid-cols-3 gap-3 mt-2">{cards}</div>']


def build_code(sid, label, title, sub, b, slide) -> List[str]:
    """code_right_card, code_trace_table: ý chính bên trái; mã (và bảng chạy tay) bên phải."""
    desc = kv_get(b, "Code Demo")
    code = b["codes"][0]["text"] if b["codes"] else ""
    left = ""
    n = 0
    for g in b["groups"]:
        if g["title"]:
            left += f'<p class="font-bold mb-1">{inline(g["title"])}</p>'
        for text in g["items"]:
            n += 1
            left += point(str(n), text)
    if desc and not left:
        left = f'<p class="pt">{inline(desc)}</p>'
    elif desc:
        left = f'<p class="lab mb-1">{inline(desc)}</p>' + left
    if not left:
        left = f'<p class="pt">{inline(sub)}</p>'
    left_card = f'<div class="card p-4 md:col-span-2"><div class="flex flex-col gap-3">{left}</div></div>'
    name = desc or "Mã nguồn"
    panes = [("code", "Mã nguồn", code_card(code, name))] if code else []
    if b["table"]:
        panes.append(("table", "Chạy từng bước", table_html(b["table"])))
    if len(panes) == 1:
        right = f'<div class="md:col-span-3 flex flex-col gap-3">{panes[0][2]}</div>'
    else:
        right = tabs(panes)
    return [head(label, title, sub) + f'<div class="grid grid-cols-1 md:grid-cols-5 gap-3 mt-2">{left_card}{right}</div>']


def _norm(text: str) -> str:
    return re.sub(r"[\s`*]+", "", str(text or "")).lower()


def infer_correct_letter(answer_text: str, options) -> str:
    """Dòng đáp án ghi nội dung thay vì chữ cái (`T(n) = 2 + 3n. Vì ...`): chọn phương án có nội dung khớp dài nhất."""
    m = re.search(r"(?:phương án|đáp án)\s*([A-D])\b", answer_text or "", re.I)
    if m:
        return m.group(1).upper()
    answer = _norm(answer_text)
    best, best_len = "", 0
    for letter, text in options:
        opt = _norm(text)
        if opt and opt in answer and len(opt) > best_len:
            best, best_len = letter, len(opt)
    return best


def build_interactive(sid, label, title, sub, b, slide) -> List[str]:
    question = kv_get(b, "Câu hỏi") or " ".join(b["paras"])
    code = b["codes"][0]["text"] if b["codes"] else ""
    answer_text = b["answer"]
    match = re.match(r"^Đáp án\s*([A-D])\s*[.:]?\s*(.*)$", answer_text, re.S)
    correct, explain = (match.group(1), match.group(2).strip()) if match else ("", answer_text)
    if not correct:
        correct = infer_correct_letter(answer_text, b["options"])
    opts = ""
    for letter, text in b["options"]:
        opts += (
            f'<button class="pick opt" onclick="quizPick(\'{sid}\',this,\'{letter}\')">'
            f'<span class="chip bg-slate-100 text-slate-700 flex-none">{letter}</span><span>{inline(text)}</span></button>'
        )
    question_card = f'<div class="card p-4 md:col-span-2"><p class="pt">{inline(question)}</p></div>'
    if code:
        top = f'<div class="grid grid-cols-1 md:grid-cols-5 gap-3 mt-2">{question_card}<div class="md:col-span-3">{code_card(code, "Mã nguồn")}</div></div>'
    else:
        top = f'<div class="card p-4 mt-2"><p class="pt">{inline(question)}</p></div>'
    body = (
        head(label, title, "")
        + top
        + f'<div class="grid grid-cols-1 md:grid-cols-2 gap-2 mt-3">{opts}</div>'
        + f'<div id="{sid}-msg" class="status st-info mt-3">Chọn một đáp án để xem phản hồi.</div>'
    )
    return [(body, {"data-correct": correct, "data-explain": explain})]


def build_glossary(sid, label, title, sub, b, slide) -> List[str]:
    table = b["table"]
    if not table:
        return build_generic(sid, label, title, sub, b, slide)
    rows = table["rows"]
    pages = [rows[k : k + ROWS_PER_TABLE_SLIDE] for k in range(0, max(len(rows), 1), ROWS_PER_TABLE_SLIDE)]
    out = []
    for n, page in enumerate(pages, 1):
        page_title = title if len(pages) == 1 else f"{title} ({n}/{len(pages)})"
        out.append(head(label, page_title, sub if n == 1 else "") + f'<div class="mt-2">{table_html({"head": table["head"], "rows": page})}</div>')
    return out


def build_exercises(sid, label, title, sub, b, slide) -> List[str]:
    cards = ""
    for k, g in enumerate(b["groups"][:2]):
        items = [re.sub(r"^\d+\.\s*", "", t) for t in g["items"]]
        inner = "".join(point(str(n), t) for n, t in enumerate(items, 1)) if k == 0 else bullet_list(items)
        wrap = '<div class="flex flex-col gap-3">' + inner + "</div>" if k == 0 else inner
        cards += f'<div class="card p-4"><p class="font-bold text-lg mb-2">{inline(g["title"])}</p>{wrap}</div>'
    cols = "md:grid-cols-2" if len(b["groups"]) > 1 else "md:grid-cols-1"
    return [head(label, title, sub) + f'<div class="grid grid-cols-1 {cols} gap-3 mt-2">{cards}</div>']


def build_summary(sid, label, title, sub, b, slide) -> List[str]:
    items = [t for g in b["groups"] for t in g["items"]]
    pages = [items[k : k + ITEMS_PER_SUMMARY_SLIDE] for k in range(0, max(len(items), 1), ITEMS_PER_SUMMARY_SLIDE)]
    out = []
    start = 0
    for n, page in enumerate(pages, 1):
        points = "".join(point(str(start + j), t) for j, t in enumerate(page, 1))
        start += len(page)
        page_title = title if len(pages) == 1 else f"{title} ({n}/{len(pages)})"
        out.append(head(label, page_title, sub if n == 1 else "") + f'<div class="card p-4 mt-2"><div class="flex flex-col gap-3">{points}</div></div>')
    return out


def build_closing(sid, label, title, sub, b, slide) -> List[str]:
    sub_html = f'<p class="h-sub">{inline(sub)}</p>' if sub else ""
    return [f'<div class="flex flex-col items-center justify-center text-center gap-2" style="min-height: 60%">{chip(label)}<h2 class="h-title mt-3">{esc(title)}</h2>{sub_html}</div>']


def build_generic(sid, label, title, sub, b, slide) -> List[str]:
    parts = ""
    for g in b["groups"]:
        if g["title"]:
            parts += f'<p class="font-bold mb-1">{inline(g["title"])}</p>'
        parts += bullet_list(g["items"]) if g["items"] else ""
    for text in b["paras"]:
        parts += f'<p class="pt">{inline(text)}</p>'
    code = code_card(b["codes"][0]["text"], "Mã nguồn") if b["codes"] else ""
    return [head(label, title, sub) + f'<div class="card p-4 mt-2">{parts}</div>' + (f'<div class="mt-2">{code}</div>' if code else "")]


BUILDERS = {
    "objectives": build_objectives,
    "comparison_2col": build_comparison,
    "grid2x2": build_grid,
    "bento_grid": build_grid,
    "flowchart": build_steps,
    "timeline": build_steps,
    "code_right_card": build_code,
    "code_trace_table": build_code,
    "interactive": build_interactive,
    "glossary_table": build_glossary,
    "exercises": build_exercises,
    "summary": build_summary,
    "summary_2col": build_summary,
    "closing": build_closing,
}


# ---------------------------------------------------------------- ghép trang
def build_cover(tag: str, title: str, sub: str, lessons: List[Tuple[str, int]]) -> str:
    rows = "".join(
        f'<button class="map-row" onclick="go({idx})">{chip(str(n))}<span class="font-semibold">{inline(name)}</span></button>'
        for n, (name, idx) in enumerate(lessons, 1)
    )
    return (
        '<div class="grid grid-cols-1 md:grid-cols-5 gap-5 items-center">'
        f'<div class="md:col-span-2"><p class="chip bg-red-50 text-rikkei-red w-fit">{esc(tag)}</p>'
        f'<h1 class="h-title mt-3" style="font-size: clamp(2rem, 3.4vw, 2.8rem)">{esc(title)}</h1><p class="h-sub">{inline(sub)}</p></div>'
        f'<div class="md:col-span-3 card p-4"><p class="font-bold text-lg mb-2">Nội dung bài học</p><div class="flex flex-col gap-2">{rows}</div></div>'
        "</div>"
    )


def section(index: int, stype: str, notes: str, body: str, attrs: Optional[Dict[str, str]] = None) -> str:
    extra = "".join(f' {k}="{esc(v)}"' for k, v in (attrs or {}).items())
    active = " active" if index == 1 else ""
    notes_attr = f' data-notes="{esc(notes)}"' if notes else ""
    return f'      <section class="slide{active}" id="s{index}" data-type="{esc(stype)}"{notes_attr}{extra}>\n        {body}\n      </section>'


def split_session_title(raw_title: str) -> Tuple[str, str]:
    match = re.match(r"^\s*(Session\s*\d+)\s*[:\-–—]?\s*(.*)$", raw_title, re.I)
    if match:
        return match.group(1).strip(), (match.group(2).strip() or raw_title)
    return "Bài giảng", raw_title.strip()


def compile_outline_to_frame_html(md_path: Path, output_html_path: Path, module_name: str = "") -> int:
    """Ghi slides.html từ outline; trả về số slide."""
    parsed = parse_outline_markdown(Path(md_path).read_text(encoding="utf-8"))
    tag, session_title = split_session_title(parsed["session_title"])
    slides = parsed["slides"]

    # Vòng 1: dựng thân các slide (trừ bìa và mục lục — bìa đã chứa bản đồ bài học).
    built: List[Dict[str, Any]] = []
    lesson_starts: List[int] = []
    group_no = 0
    cover = next((s for s in slides if s["type"] == "cover"), None)
    agenda = next((s for s in slides if s["type"] == "agenda"), None)
    for slide in slides:
        stype = slide["type"]
        if stype in ("cover", "agenda"):
            continue
        title, group = strip_group_suffix(slide["title"] or "Nội dung bài học")
        if group and group[0] == 1:
            group_no += 1
            lesson_starts.append(len(built) + 2)  # +1 vì chỉ số từ 0, +1 vì bìa là slide đầu
        label = f"Bài {group_no}" if group else {"objectives": "Mục tiêu", "interactive": "Thử thách", "glossary_table": "Thuật ngữ",
                                                 "exercises": "Bài tập", "summary": "Tổng kết", "summary_2col": "Tổng kết", "closing": "Kết thúc"}.get(stype, "Nội dung")
        blocks = parse_blocks(slide["raw_lines"])
        builder = BUILDERS.get(stype, build_generic)
        for piece in builder("s?", label, title, slide["subtitle"], blocks, slide):
            body, attrs = piece if isinstance(piece, tuple) else (piece, {})
            built.append({"type": stype, "notes": slide["speaker_notes"], "body": body, "attrs": attrs})

    # Vòng 2: mục lục ở bìa nhảy tới slide đầu của từng bài.
    agenda_items = []
    if agenda is not None:
        for line in agenda["raw_lines"]:
            m = re.match(r"^\s*-\s+(?:\d+\.\s*)?(.*)$", line)
            if m:
                agenda_items.append(m.group(1).strip())
    lessons = [(name, lesson_starts[k] - 1 if k < len(lesson_starts) else 1) for k, name in enumerate(agenda_items)]
    cover_sub = (cover or {}).get("subtitle") or (module_name and f"Bài giảng trên lớp · {module_name}") or "Bài giảng trên lớp"
    cover_title = (cover or {}).get("title") or session_title
    cover_tag, cover_clean = split_session_title(cover_title) if cover_title != session_title else (tag, session_title)
    rendered = [section(1, "cover", (cover or {}).get("speaker_notes", ""), build_cover(cover_tag if cover_tag != "Bài giảng" else tag, cover_clean, cover_sub, lessons))]

    for k, item in enumerate(built, 2):
        body = item["body"]
        body = body.replace("quizPick('s?'", f"quizPick('s{k}'").replace('id="s?-msg"', f'id="s{k}-msg"')
        rendered.append(section(k, item["type"], item["notes"], body, item["attrs"]))

    frame = FRAME_PATH.read_text(encoding="utf-8")
    open_main = re.search(r'<main class="deck wrap w-full"[^>]*>', frame)
    close_main = frame.index("</main>")
    if not open_main:
        raise ValueError("Khung slides_frame.html không còn thẻ <main class=\"deck wrap w-full\">")
    page = frame[: open_main.end()] + "\n" + "\n\n".join(rendered) + "\n\n    " + frame[close_main:]
    page = re.sub(r"<title>.*?</title>", f"<title>{esc(session_title)} - Bài giảng trên lớp</title>", page, count=1, flags=re.S)
    page = re.sub(r">1 / 1</span>", f">1 / {len(rendered)}</span>", page, count=1)
    page = page.replace("</head>", EXTRA_STYLE + "  </head>", 1)
    page = page.replace("</body>", QUIZ_SCRIPT + "  </body>", 1)

    output_html_path = Path(output_html_path)
    output_html_path.parent.mkdir(parents=True, exist_ok=True)
    output_html_path.write_text(page, encoding="utf-8")
    print(f"  [Frame Deck Compiler] Đã dựng {len(rendered)} slide trên khung slides_frame.html -> {output_html_path}")
    return len(rendered)
