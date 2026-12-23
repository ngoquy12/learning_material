#!/usr/bin/env python3
"""Dựng reading.html tiếng Trung từ một tệp spec JSON: tác tử chỉ viết NỘI DUNG, script áp thương hiệu Rikkei.

  python goi_ky_nang_hoc_lieu/skills/chinese_lesson_generator/scripts/build_reading.py spec.json --out "<thư mục bài>/Bài đọc/reading.html"

Script lo: logo và thanh tiến độ đỏ, phông chữ, màu, chế độ sáng, bọc chữ Hán bằng <span lang="zh-CN">, nút nghe (giọng zh-CN
của trình duyệt), bảng bọc overflow-x-auto, mục lục, tự kiểm tra bằng <details>. Mọi công cụ (Claude, Codex, Antigravity...)
cho ra cùng một khung vì khung nằm ở đây, không nằm trong lời của tác tử.

Lược đồ spec: goi_ky_nang_hoc_lieu/skills/chinese_lesson_generator/reference/lesson_spec.md (mục "reading.json").
Mã thoát: 0 dựng được; 1 spec sai (in từng lỗi).
"""
from __future__ import annotations

import argparse
import base64
import html
import json
import re
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
LOGO_PATH = SKILL_DIR / "assets" / "logo-rikkei.png"
LOGO_URL = "https://rikkei.edu.vn/wp-content/uploads/2025/09/Logo.png"

WEAK_VERBS = ("hiểu ", "nắm được", "ghi nhớ", "biết ")

# --------------------------------------------------------------------------------------------- khung thương hiệu
CSS = """
:root{color-scheme:light;
--red:#be111c;--red-dark:#90000a;--red-soft:#fbe9e8;--red-line:#f3c9c6;
--bg:#fffdfc;--panel:#f7f4f3;--line:#e7dfde;--muted:#706b70;--text:#202024;--ink:#171719;--green:#19704a}
*{box-sizing:border-box}
html{scroll-behavior:smooth;scroll-padding-top:84px}
body{margin:0;background:var(--bg);color:var(--text);font-family:"Inter","Noto Sans SC","PingFang SC","Microsoft YaHei","Segoe UI",Roboto,sans-serif;line-height:1.7;font-size:17px}
.zh{font-family:"Noto Sans SC","PingFang SC","Microsoft YaHei",sans-serif}
header.top{position:fixed;top:0;left:0;right:0;height:64px;background:#fff;border-bottom:1px solid var(--line);z-index:40}
header.top .bar{max-width:1240px;margin:0 auto;height:100%;padding:0 20px;display:flex;align-items:center;gap:16px}
header.top img{height:34px;width:auto;display:block}
header.top .course{font-size:14px;font-weight:600;color:var(--muted);border-left:1px solid var(--line);padding-left:16px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.progress{position:absolute;left:0;right:0;bottom:0;height:3px;background:var(--panel)}
.progress i{display:block;height:100%;width:0;background:var(--red)}
.layout{max-width:1240px;margin:0 auto;padding:92px 20px 72px}
.side{display:none}
main.wrap{max-width:860px;margin:0 auto}
.eyebrow{display:flex;align-items:center;gap:10px;color:var(--red);font:500 13px/1.3 "JetBrains Mono",ui-monospace,Consolas,monospace;letter-spacing:.04em;margin:0 0 10px}
.eyebrow:before{content:"";width:28px;height:2px;background:var(--red)}
h1{font-family:"Space Grotesk","Inter","Noto Sans SC",sans-serif;font-size:32px;line-height:1.25;letter-spacing:-.02em;margin:0 0 10px;color:var(--ink)}
h1 .accent{color:var(--red);margin-right:8px}
.lead{color:var(--muted);margin:0 0 22px}
h2{font-family:"Space Grotesk","Inter","Noto Sans SC",sans-serif;font-size:24px;letter-spacing:-.02em;margin:44px 0 4px;padding-top:8px;border-top:1px solid var(--line);color:var(--ink)}
h3{font-family:"Space Grotesk","Inter","Noto Sans SC",sans-serif;font-size:18px;margin:26px 0 8px;color:var(--ink)}
.sub{color:var(--muted);font-size:14px;margin:0 0 14px}
p{margin:10px 0}
ul,ol{padding-left:22px}
li{margin:4px 0}
.box{background:var(--panel);border:1px solid var(--line);border-left:3px solid var(--red);border-radius:12px;padding:14px 18px;margin:16px 0}
.box ul,.box ol{margin:6px 0 0}
.toc-inline ol{list-style:none;padding-left:0}
.toc-inline a,.side a{color:var(--ink);text-decoration:none}
.toc-inline a:hover,.side a:hover{color:var(--red)}
.overflow-x-auto{overflow-x:auto;margin:14px 0;border:1px solid var(--line);border-radius:12px;background:#fff}
table{border-collapse:collapse;width:100%;min-width:560px;font-size:15px}
th,td{border-bottom:1px solid var(--line);padding:9px 12px;text-align:left;vertical-align:top}
th{background:var(--panel);font:500 12px/1.3 "JetBrains Mono",ui-monospace,Consolas,monospace;color:var(--muted);letter-spacing:.02em}
tr:last-child td{border-bottom:0}
tbody tr:hover td{background:#fdf8f7}
.caption{color:var(--muted);font-size:14px;font-style:italic;margin:6px 0 14px}
.callout{border-radius:12px;padding:10px 14px;margin:14px 0;border:1px solid;color:var(--ink)}
.callout.note{background:#fffbeb;border-color:#fcd34d}
.callout.err{background:#fff1f2;border-color:#fda4af}
.callout.good{background:#ecfdf5;border-color:#6ee7b7}
.callout.tip{background:#f0f9ff;border-color:#7dd3fc}
.formula{background:var(--red-soft);border:1px solid var(--red-line);border-radius:12px;padding:12px 16px;margin:14px 0;font-weight:600;text-align:center;color:var(--ink)}
.scene{border-left:4px solid var(--red);padding:8px 14px;margin:14px 0;background:var(--panel);border-radius:0 12px 12px 0}
.line{border:1px solid var(--line);border-radius:14px;padding:10px 16px;margin:10px 0;background:#fff;box-shadow:0 18px 50px rgba(35,21,20,.05)}
.line .spk{font-size:14px;color:var(--muted);margin:0}
.line .hz{font-size:23px;margin:2px 0;color:var(--ink)}
.line .py{color:var(--red);margin:0}
.line .vi{margin:0}
.drill li{margin:10px 0}
.drill .py{color:var(--red)}
button.speak{border:1px solid var(--line);background:#fff;color:var(--ink);border-radius:999px;padding:2px 11px;font-size:13px;cursor:pointer;margin-left:8px;font-family:inherit}
button.speak:hover{background:var(--red-soft);border-color:var(--red-line)}
svg.fig{max-width:100%;height:auto;display:block;margin:14px auto;background:#fff;border:1px solid var(--line);border-radius:12px}
details{border:1px solid var(--line);border-radius:12px;padding:8px 16px;margin:8px 0;background:#fff}
details[open]{border-color:var(--red-line);background:#fffafa}
summary{cursor:pointer;font-weight:600}
details p{margin:8px 0 2px}
.foot{margin-top:44px;padding-top:14px;border-top:1px solid var(--line);color:var(--muted);font-size:14px}
@media (min-width:1100px){
  .layout{display:grid;grid-template-columns:250px minmax(0,1fr);gap:40px}
  .side{display:block;position:sticky;top:92px;align-self:start;max-height:calc(100vh - 120px);overflow:auto}
  .side b{font:500 12px/1.3 "JetBrains Mono",ui-monospace,Consolas,monospace;color:var(--muted);letter-spacing:.04em}
  .side ol{list-style:none;margin:10px 0 0;padding:0;border-left:1px solid var(--line)}
  .side li{margin:0}
  .side a{display:block;padding:5px 12px;font-size:14px;color:var(--muted)}
  .toc-inline{display:none}
  main.wrap{margin:0;max-width:none}
}
@media (max-width:480px){h1{font-size:26px}.line .hz{font-size:21px}}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
"""

JS = """
function speakZh(t){if(!('speechSynthesis' in window)){return;}
speechSynthesis.cancel();var u=new SpeechSynthesisUtterance(t);u.lang='zh-CN';u.rate=0.85;speechSynthesis.speak(u);}
document.addEventListener('click',function(e){var b=e.target.closest('button.speak');if(b){speakZh(b.getAttribute('data-say'));}});
(function(){var bar=document.getElementById('scroll-progress');if(!bar){return;}
function f(){var h=document.documentElement;var m=h.scrollHeight-h.clientHeight;bar.style.width=(m>0?(h.scrollTop/m*100):0)+'%';}
window.addEventListener('scroll',f,{passive:true});f();})();
"""

# --------------------------------------------------------------------------------------------- tiện ích
HZ_RUN = re.compile(r"[\u3400-\u9fff\u3000-\u303f\uff00-\uffef]+")


def esc(s: str) -> str:
    return html.escape(str(s), quote=True)


def zh_wrap(fragment: str) -> str:
    """Bọc mọi đoạn chữ Hán ngoài thẻ và ngoài <svg> bằng <span lang="zh-CN" class="zh">."""
    out = []
    for chunk in re.split(r"(<svg\b.*?</svg>)", fragment, flags=re.S):
        if chunk.startswith("<svg"):
            out.append(chunk)
            continue
        for part in re.split(r"(<[^>]*>)", chunk):
            out.append(part if part.startswith("<") else HZ_RUN.sub(lambda m: f'<span lang="zh-CN" class="zh">{m.group(0)}</span>', part))
    return "".join(out)


def say(text: str) -> str:
    t = esc(text)
    return (f'<button type="button" class="speak" data-say="{t}" aria-label="Nghe {t}">'
            f'<i class="ph-bold ph-speaker-high" aria-hidden="true"></i> Nghe</button>')


def inline(s: str) -> str:
    """HTML nhẹ: cho phép <strong>, <em>, <code>; dấu [[say:...]] thành nút nghe."""
    return re.sub(r"\[\[say:(.+?)\]\]", lambda m: say(m.group(1)), str(s))


def logo_src() -> str:
    if LOGO_PATH.is_file():
        return "data:image/png;base64," + base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")
    return LOGO_URL


class SpecError(Exception):
    pass


# --------------------------------------------------------------------------------------------- khối nội dung
def r_p(b, n):
    return f"<p>{inline(b['text'])}</p>"


def r_bullets(b, n):
    return "<ul>" + "".join(f"<li>{inline(i)}</li>" for i in b["items"]) + "</ul>"


def r_h3(b, n):
    return f"<h3>{inline(b['text'].replace('{n}', str(n)))}</h3>"


def r_table(b, n):
    head = "".join(f"<th>{inline(h)}</th>" for h in b["headers"])
    body = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in row) + "</tr>" for row in b["rows"])
    cap = f'<p class="caption">{inline(b["caption"])}</p>' if b.get("caption") else ""
    return f'<div class="overflow-x-auto"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>{cap}'


def r_formula(b, n):
    return f'<div class="formula">{inline(b["text"])}</div>'


def r_callout(b, n):
    kind = b.get("kind", "note")
    if kind not in ("note", "err", "good", "tip"):
        raise SpecError(f"callout.kind phải là note, err, good hoặc tip (có {kind!r}).")
    return f'<div class="callout {kind}"><strong>{inline(b["label"])}</strong> {inline(b["text"])}</div>'


def r_scene(b, n):
    return f'<div class="scene">{inline(b["text"])}</div>'


def r_dialogue(b, n):
    out = []
    for ln in b["lines"]:
        out.append(
            '<div class="line">'
            f'<p class="spk">{ln["spk_zh"]} · {esc(ln["spk_py"])}</p>'
            f'<p class="hz">{ln["zh"]} {say(ln["zh"])}</p>'
            f'<p class="py">{inline(ln["py"])}</p>'
            f'<p class="vi">{inline(ln["vi"])}</p>'
            "</div>")
    return "".join(out)


def r_vocab(b, n):
    rows = []
    for i, w in enumerate(b["rows"], 1):
        rows.append([str(i), f'{w["hanzi"]} {say(w["hanzi"])}', w["pinyin"], w["pos"], w["meaning"], str(w["strokes"])])
    return r_table({"headers": ["#", "Từ", "Pinyin", "Từ loại", "Nghĩa", "Số nét"], "rows": rows, "caption": b.get("caption")}, n)


def r_drill(b, n):
    items = []
    for it in b["items"]:
        py = f' <span class="py">{inline(it["py"])}</span>' if it.get("py") else ""
        vi = f' · {inline(it["vi"])}' if it.get("vi") else ""
        items.append(f'<li>{it["zh"]} {say(it["zh"])}{py}{vi}</li>')
    return '<ol class="drill">' + "".join(items) + "</ol>"


TONES = [("1", "ˉ", "mā", [(20, 30), (120, 30)]), ("2", "ˊ", "má", [(20, 90), (120, 30)]),
         ("3", "ˇ", "mǎ", [(20, 120), (55, 150), (120, 60)]), ("4", "ˋ", "mà", [(20, 30), (120, 150)])]


def r_tone_chart(b, n):
    ex = b.get("examples") or [t[2] for t in TONES]
    panels = []
    for i, (num, mark, _py, pts) in enumerate(TONES):
        x0 = 10 + i * 156
        grid = "".join(f'<line x1="{x0 + 10}" x2="{x0 + 130}" y1="{150 - k * 30}" y2="{150 - k * 30}" stroke="#e7dfde" stroke-width="1"/>' for k in range(5))
        poly = " ".join(f"{x0 + x},{y}" for x, y in pts)
        ex_, ey_ = x0 + pts[-1][0], pts[-1][1]
        panels.append(
            f'<g>{grid}<polyline points="{poly}" fill="none" stroke="#be111c" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<circle cx="{ex_}" cy="{ey_}" r="6" fill="#be111c"/>'
            f'<text x="{x0 + 70}" y="188" text-anchor="middle" font-family="Inter,sans-serif" font-size="15" font-weight="600" fill="#171719">Thanh {num} {mark}</text>'
            f'<text x="{x0 + 70}" y="210" text-anchor="middle" font-family="Inter,sans-serif" font-size="15" fill="#706b70">{esc(ex[i])}</text></g>')
    svg = ('<svg class="fig" viewBox="0 0 640 224" role="img" aria-label="Đường nét cao độ của bốn thanh điệu tiếng Hán" xmlns="http://www.w3.org/2000/svg">'
           '<title>Đường nét cao độ của bốn thanh điệu</title>' + "".join(panels) + "</svg>")
    cap = f'<p class="caption">{inline(b["caption"])}</p>' if b.get("caption") else ""
    return svg + cap


def r_selftest(b, n):
    items = b["items"]
    out = [f"<h3>{n}.2. Tự kiểm tra (bấm để xem đáp án)</h3>"]
    for it in items:
        out.append(f"<details><summary>{inline(it['q'])}</summary><p>{inline(it['a'])}</p></details>")
    return "".join(out)


RENDER = {"p": r_p, "bullets": r_bullets, "h3": r_h3, "table": r_table, "formula": r_formula, "callout": r_callout,
          "scene": r_scene, "dialogue": r_dialogue, "vocab": r_vocab, "drill": r_drill, "tone_chart": r_tone_chart,
          "selftest": r_selftest}
REQUIRED = {"p": ["text"], "bullets": ["items"], "h3": ["text"], "table": ["headers", "rows"], "formula": ["text"],
            "callout": ["label", "text"], "scene": ["text"], "dialogue": ["lines"], "vocab": ["rows"], "drill": ["items"],
            "tone_chart": [], "selftest": ["items"]}


# --------------------------------------------------------------------------------------------- kiểm spec và dựng
def validate(spec: dict) -> list[str]:
    errs: list[str] = []
    for k in ("course_label", "eyebrow", "title_zh", "title_vi", "lead", "goals", "sections", "footer"):
        if not spec.get(k):
            errs.append(f"spec thiếu trường {k!r}.")
    if errs:
        return errs
    if re.match(r"^(lesson|bài)\s*\d+\s*[-–:]", spec["title_vi"], re.I):
        errs.append("title_vi có tiền tố 'Lesson 01 -' hoặc 'Bài 01 -'; tiêu đề chỉ là tên chủ đề.")
    goals = spec["goals"]
    if not 3 <= len(goals) <= 5:
        errs.append(f"goals cần 3 đến 5 ý (có {len(goals)}).")
    for g in goals:
        if g.lower().startswith(WEAK_VERBS):
            errs.append(f"mục tiêu bắt đầu bằng động từ không đo được: {g[:40]!r}.")
    secs = spec["sections"]
    if len(secs) < 5:
        errs.append(f"cần ít nhất 5 mục (có {len(secs)}).")
    tests = 0
    for si, s in enumerate(secs, 1):
        for k in ("title", "sub", "blocks"):
            if not s.get(k):
                errs.append(f"mục {si} thiếu {k!r}.")
        for bi, b in enumerate(s.get("blocks", []), 1):
            t = b.get("t")
            if t not in RENDER:
                errs.append(f"mục {si}, khối {bi}: loại {t!r} không có (dùng {', '.join(RENDER)}).")
                continue
            for k in REQUIRED[t]:
                if k not in b:
                    errs.append(f"mục {si}, khối {bi} ({t}) thiếu {k!r}.")
            if t == "selftest":
                tests += 1
                if len(b.get("items", [])) != 5:
                    errs.append(f"mục {si}: tự kiểm tra cần đúng 5 câu (có {len(b.get('items', []))}).")
            if t == "table":
                w = len(b.get("headers", []))
                for r in b.get("rows", []):
                    if len(r) != w:
                        errs.append(f"mục {si}, khối {bi}: hàng bảng có {len(r)} ô, tiêu đề có {w}.")
            if t == "vocab":
                for w in b.get("rows", []):
                    for k in ("hanzi", "pinyin", "pos", "meaning", "strokes"):
                        if not str(w.get(k, "")).strip():
                            errs.append(f"mục {si}: từ {w.get('hanzi', '?')!r} thiếu {k!r}.")
    if tests != 1:
        errs.append(f"cần đúng 1 khối selftest (có {tests}).")
    return errs


def build(spec: dict) -> str:
    toc_items = "".join(f'<li><a href="#section-{i}">{i}. {inline(s["title"])}</a></li>' for i, s in enumerate(spec["sections"], 1))
    secs = []
    for i, s in enumerate(spec["sections"], 1):
        blocks = "".join(RENDER[b["t"]](b, i) for b in s["blocks"])
        secs.append(f'<section id="section-{i}"><h2>{i}. {inline(s["title"])}</h2><p class="sub">{inline(s["sub"])}</p>{blocks}</section>')
    goals = "".join(f"<li>{inline(g)}</li>" for g in spec["goals"])
    listen = spec.get("listen", True)
    disclaimer = ("Nút nghe dùng giọng đọc của trình duyệt, chỉ để tham khảo; hãy nghe băng ghi âm của giáo trình để có phát âm chuẩn. "
                  if listen else "")
    title = f'{re.sub("<[^>]+>", "", spec["title_vi"])} - Rikkei Education'
    body = (
        '<div class="layout">'
        f'<aside class="side"><b>Mục lục bài đọc</b><ol>{toc_items}</ol></aside>'
        '<main class="wrap">'
        f'<p class="eyebrow">{esc(spec["eyebrow"])}</p>'
        f'<h1><span class="accent">{spec["title_zh"]}</span> {inline(spec["title_vi"])}</h1>'
        f'<p class="lead">{inline(spec["lead"])}</p>'
        f'<div class="box"><strong>Sau bài này, bạn có thể:</strong><ul>{goals}</ul></div>'
        f'<div class="box toc-inline"><strong>Nội dung</strong><ol>{toc_items}</ol></div>'
        + "".join(secs) +
        f'<p class="foot">{disclaimer}{inline(spec["footer"])}</p>'
        "</main></div>")
    body = zh_wrap(body)
    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@600;700&family=JetBrains+Mono:wght@400;500&family=Noto+Sans+SC:wght@400;500;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="https://unpkg.com/@phosphor-icons/web@2.1.1/src/bold/style.css">
<style>{CSS}</style>
</head>
<body>
<header class="top"><div class="bar"><img src="{logo_src()}" alt="Rikkei Education"><span class="course">{esc(spec["course_label"])}</span></div>
<div class="progress"><i id="scroll-progress"></i></div></header>
{body}
<script>{JS}</script>
</body>
</html>
"""


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec", help="tệp reading.json")
    ap.add_argument("--out", required=True, help="đường dẫn reading.html cần ghi")
    args = ap.parse_args()
    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    errs = validate(spec)
    if errs:
        print("Spec chưa đạt:")
        for e in errs:
            print(" -", e)
        return 1
    try:
        doc = build(spec)
    except SpecError as e:
        print("Spec chưa đạt:\n -", e)
        return 1
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc, encoding="utf-8", newline="\n")
    print(f"Đã ghi {out} ({len(doc) // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
