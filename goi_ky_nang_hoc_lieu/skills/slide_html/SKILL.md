---
name: slide_html
description: Build the in-class lecture slides (slides.html, "Bai giang tren lop") for a session from the finished lesson readings, on the approved Rikkei light frame, and verify that every slide fits the screen. Use for any request to create or fix slides.html, projected lecture slides, or interactive class slides. Not for slide.pptx (use slide_deck) and not for dashboards. Output language is 100% accented Vietnamese. Courses of the KS26 programme use the KS26 design system instead (section 7); every other course keeps the default frame.
---

# Slide HTML Skill (slides.html) — Rikkei Education

## 0. Rules that override your defaults

1. **Start from the approved frame.** Copy `reference/slides_frame.html` and replace only the slide sections and the `{{...}}` placeholders. Do not write a new page, do not restyle the frame, do not invent a new look.
2. **Flat light style only.** White and slate surfaces, Rikkei red `#be111c` for chips, buttons and headings. Forbidden: glass or blur effects (`backdrop-filter`, `glass-card`), gradients, neon, pulsing or bouncing animation, colored decorative icons, emoji, dark page backgrounds, ALL CAPS badges. A short fade between slides is the only animation.
3. **It is a slide deck, not a dashboard.** One idea per slide, big text, nothing to scroll. Never use the `classroom_lecture_generator` dashboard layout for slides.
4. **Every slide must fit the screen without scrolling** at 1366x768, 1920x1080 and 1280x720, with a tolerance of at most 2 px at all three sizes. This is the most common defect; the checker and the gate measure it.
5. **Content comes from the finished readings.** Same names, data, messages and code as the readings; every number shown by a simulation or trace table comes from a real run, never from your head. Use only concepts taught up to the lesson.
6. **Do not report done** until `check_slides_html.py` reports 0 errors **and** you have looked at the screenshots.

## 1. Inputs

Session title, the list of lessons with their finished readings, the output folder (`.../Bai giang tren lop/`), the course technology and the running business scenario of the readings. If the readings are not finished, stop: write the slides after the readings.

## 2. Procedure

1. Read every reading. Outline the deck as a table: slide number, lesson, purpose, left panel, right panel.
2. Copy `reference/slides_frame.html` to `<session folder>/Bai giang tren lop/slides.html`. Set the `<title>`; replace the example slides. The navigation script counts slides itself.
3. Write the slides with the recipes in section 3. Put simulation code in the final `<script>` block, one function group per slide with the slide id as prefix (`s4Next`, `s4Reset`).
4. Check and take screenshots:
   ```bash
   python goi_ky_nang_hoc_lieu/skills/slide_html/scripts/check_slides_html.py "<...>/slides.html" --shots "<scratch>/shots"
   ```
5. View every `sheet_N.png`. Fix, and repeat step 4. At most 3 rounds; report what remains honestly.

## 3. Deck structure and recipes

- **Size.** 15-20 slides per session (`AGENTS.md`). A session with several lessons may need more (about 4 per lesson plus cover and summary); say why in the final report.
- **Slide 1:** cover with the session tag and a contents map; every row is a `map-row` button that jumps to the first slide of that lesson.
- **Per lesson:** a concept slide, a worked example slide, one "Lỗi thường gặp" slide with a quiz, and a recap in the last lesson slide. The worked example has a simulation when the lesson contains runnable code. A concept lesson without runnable code (for example Big-O notation) uses a step-by-step trace table in the `Mô phỏng` tab instead; do not invent code just to have a simulation.
- **Last slides:** summary (3-6 key points, flat numbered list, same layout as the contents) then closing.
- **Two-column layout.** Left card (2/5 width): 3 numbered points, each under 30 words. Right column (3/5): code and simulation.
- **Code and simulation share one column** through the two tabs `Mã nguồn` / `Mô phỏng` (function `paneTab`, see the frame). Never stack both: the slide would not fit.
- **Text rules.** At most 3 main points per slide (3-30-300 rule: 3 points, 30 words each), body text at least 18px and labels at least 16px (the frame already sets this), code at most 12 lines.
- **Headings.** Short title in `h2.h-title`; one sentence in `p.h-sub` stating what the learner must take away.
- **Status line.** Each interactive slide has a `.status` line at the bottom telling the learner what to try; update it with `setMsg`.
- **Simulations (only for lessons with runnable code).** Plain JavaScript in the page; no new libraries beyond what the frame loads. Every simulation needs at least one control the learner can operate (buttons, select, input) and must show the result it produces. Precompute tables from real runs and embed them as data. For concept lessons the trace table (state after each step) replaces the simulation.
- **Quizzes.** Answer options of equal length and style, one correct answer, feedback shown in the status line. Do not point at other materials ("theo bài đọc").

## 4. Language rules

Accented Vietnamese, English technical terms and identifiers. No emoji or pictograms, no `[NOTE]` tags, no `<a href="#">`, no ALL CAPS (also no `text-transform: uppercase`). Banned words: nhé, bẫy lập trình, bẫy cú pháp, bẫy logic, bẫy lỗi, thần thánh, bí kíp, tất tần tật, bảo bối, thân mến, thực chiến, gotcha, anti-pattern, khám phá, tuyệt vời, chinh phục, bứt phá, làm chủ, giải mã, hành trình. Banned fluff: "hãy cùng", "như vậy chúng ta thấy", "thú vị là". Icons: only the Phosphor glyphs already used in the frame, neutral and not for decoration.

## 5. What the checker does and does not do

It measures, for every slide at 1366x768, 1920x1080 and 1280x720: vertical overflow in the default state and after clicking each button (up to 15 per slide), horizontal overflow, console errors, text smaller than 16px (body text should be 18px, which the frame sets); and scans for leftover `{{...}}` (outside code), `href="#"`, glass/gradient/blur tokens, emoji, banned words, `[NOTE]`-style tags, ALL CAPS, and identifiers in Vietnamese inside code blocks. It warns when the deck is outside 15-20 slides. The same static checks and thresholds live in `check_slides_html.py` and are called by the `slide_html` gate of `core.harness`, so the two cannot disagree. It does not judge whether the content is correct or the slide looks good; that is your review of the screenshots. If Playwright or Chrome is missing, tell the user and do not claim the slides were verified.

Before reporting the deck done, run the verification gate: `python -m core.harness verify <slides.html> --kind slide_html --runtime` (exit 0 required; exit 2 means a tool was missing, so name it and do not claim verified).

## 6. Reference files

- `reference/slides_frame.html` — the approved frame (head, styles, header, navigation, tabs, helpers) with two example slides. Default for every course that is not KS26.
- `reference/ks26_slide_frame.html`, `reference/vi_du_IT301_S01/slides.html`, `scripts/check_slides_ks26.py` — KS26 resources, see section 7.

## 7. Courses of the KS26 programme (apply only when the course spec says KS26)

Sections 0-6 stay the default and are not changed by this section. When the course spec states that the course belongs to the KS26 programme, the sections 7.1-7.5 replace the frame, the checker and the deck structure of sections 0-3 and 5 (the language rules of section 4 still apply). The design system (fonts, colors, components, motion) is in `docs/ks26/KS26_DESIGN_SYSTEM.md`; the course profile is in `docs/ks26/ho_so_mon/`. Do not mix the two frames in one deck and never restyle the default frame to look like KS26.

### 7.1 Content rules

1. **The in-class lecture is the knowledge system of the whole session, not an e-learning summary.** Readings and videos teach small parts through their own story. The slides gather every concept of the session's lessons into one system: definition, properties, rules, procedure, lookup table. Every concept of every lesson must be covered.
2. **One running real-world example of its own.** Pick a new scenario for the whole session. Do not reuse the characters, scenario, data identifiers or numbers of the readings and videos. Every number and result of the new example must come from a real run (script in the working folder; note the language version and the machine when a timing is shown).
3. **Every example carries the label "Ví dụ thực tiễn"** so the lecturer can separate theory from example: `.ex-tag`, the box `.def.ex`, or the prefix "Ví dụ thực tiễn · " on `code-head` and `diagram-tag`.
4. **The opening line is a practical question** set in the running example, not a list sentence such as "Hệ thống lại toàn bộ kiến thức của ...".
5. **No knowledge beyond the lessons**, not even under an "advanced" label.
6. **Keep the design system.** Copy `reference/ks26_slide_frame.html` and replace only the `<section>` elements and the diagram functions. No change to CSS, fonts, colors, navigation or motion.
7. **Output path.** `<session folder>/slides/slides.html` (instead of `Bai giang tren lop/slides.html`).

### 7.2 Procedure

1. List the knowledge: read every reading and list concepts, rules and common mistakes per lesson. This is the list to cover.
2. Choose the running example: a new scenario with small sample data (4-6 rows) and 4-6 operations so that each concept has at least one demonstrating operation. Propose it to the reviewer when the spec has not fixed it.
3. Run every figure of the example for real (step counts, printed results, timings, sizes).
4. Outline the deck as a table: slide number, part, purpose, component. Reference layout (4 lessons, 27 slides): opening question, knowledge map, introduction of the running example; then per lesson 4-6 slides in the order definition, rule or property, "Ví dụ thực tiễn", common mistakes; then one lookup table of all operations and a closing slide with four self-analysis questions.
5. Write the slides into a copy of the frame. Animated diagrams are functions in the `diagrams` object of the script, drawn with the helpers `box`, `label`, `line`, `path`, `cells`, `packet`; the shared effect classes (`.n`, `.p`, `.bar`, `.col`, `.cell`, `.rise`) run on their own. Chapter numbers in `data-chapter`: `00` opening, `01`-`04` parts, `END`. No other libraries than the GSAP and ScrollTrigger already loaded by the frame.
6. Check, view every `sheet_N.png`, fix and repeat (at most 3 rounds):
   ```bash
   python goi_ky_nang_hoc_lieu/skills/slide_html/scripts/check_slides_ks26.py "<...>/slides.html" --shots "<scratch>/shots" \
       --forbid "<characters, scenario and data identifiers of the readings, comma separated>"
   ```
   `--forbid` is how the "own example" rule is enforced: pass the old names so that any reuse is an error.

### 7.3 Components of the KS26 frame (each has a sample in `ks26_slide_frame.html`)

Part label `.eyebrow`; title with one accent `.slide-title` + `<span class="accent">`; definition or rule box `.def` + `.lbl`; example label `.ex-tag` and `.def.ex`; text plus animated diagram `.content-grid` + `.diagram-panel`; text plus code `.code-layout` + `.code-window` (code at most 12 lines, already run); two code windows `.two-code`; compact table `.mini-table`; transformation rows `.filter-stack` + `.rule-row`; comparison `.compare`, `.compare-3`, `.hot`, `.big-num`; horizontal rules `.route-formula`; procedure `.pipeline` + `.pipe-step`; indexed list `.topic-list`; common mistakes `.risk-grid` (one slide per part, 3 cards, with a real figure or a real error message); closing `#outro` + `.summary-grid`. At most 3 main points per slide, each under 30 words. Every slide must fit at 1366x768, 1920x1080 and 1280x720 (slides are `overflow: hidden`, so overflow is cut off; the checker measures it).

### 7.4 What `check_slides_ks26.py` does

It is standalone (needs only Playwright and a Chromium, Chrome or Edge; Pillow is optional for the sheets) and does not import `core`. Errors: leftover `{{...}}`, emoji, banned words, `href="#"`, any `--forbid` string, JavaScript errors, vertical or horizontal overflow at the three sizes, a part without the label "Ví dụ thực tiễn". Warnings: an opening line that lists or summarizes knowledge, a slide count outside 18-30. It writes one screenshot per slide and the `sheet_N.png` sheets. It does not judge correctness or looks: that is your review of the screenshots. If no browser is available it exits with code 2; say so and do not claim the deck was verified. Offline runs lack Google fonts, the logo and GSAP, so the screenshots are static with fallback fonts; say this when handing over. The checker only understands the KS26 frame; running it on a default-frame deck, or `check_slides_html.py` on a KS26 deck, gives meaningless results. The `slide_html` gate of `core.harness` recognises a KS26 deck (`<main id="deck">` holding `<section class="slide" data-chapter="...">`, function `is_ks26_deck` of this script) and then runs this script's structure checks and, with `--runtime`, its browser checks at the three sizes, instead of the default-frame font-size and `go(i)` checks; the shared text rules of `check_slides_html.py` (banned words, emoji, `{{...}}`, `href="#"`, banned styles) still apply. Without a browser the gate reports skipped (exit code 2), never pass. `--forbid` is not part of the gate: still run the script with it.

### 7.5 Reference example

`reference/vi_du_IT301_S01/slides.html` is the approved deck of one KS26 course (Session 01, 27 slides, running example of a product inventory). It is a reference for structure and quality only: copy its pattern, never its content, and never its scenario for another course. The 11 sample slides in `reference/ks26_slide_frame.html` cover every component.

`reference/vi_du_IT103_S01/slides.html` is the approved deck of a KS26 **design (non-code) course** (IT103 UI/UX with Figma, Session 01, 22 slides, running example "CineTicket"). For courses without runnable code, follow this deck: its `<head>`, CSS and diagram helpers, its structure (opening question, knowledge map, running example, 5-6 slides per part ending with "Lỗi phần N", lookup table, outro), its text density and its use of tables and diagrams instead of code windows. Copy its pattern, never its content or scenario.

## Đặt tên bằng tiếng Anh (chốt 2026-12-23)

Biến, hàm, lớp, khóa JSON, tên tệp và tên thư mục đều là tiếng Anh có nghĩa, không dùng tiếng Việt kể cả không dấu (`totalPrice`, `exercise_brief.md`, `reading/`). Chữ hiển thị cho sinh viên vẫn là tiếng Việt có dấu. Bảng tên thư mục và tệp: `docs/ks26/KS26_AI_FIRST.md` mục 8; khi mục khác của skill này nêu tên tiếng Việt thì dùng tên trong bảng.
