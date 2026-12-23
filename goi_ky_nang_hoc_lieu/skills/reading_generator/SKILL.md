---
name: reading_generator
description: Generate or revise the interactive HTML reading material (reading.html, a 15-minute lesson reading) for a programming, database, tooling or concept lesson at Rikkei Education. Fixed 5-section structure (section-1 to section-5), single business scenario, progressive examples, syntax-first explanations, live sandbox or static code cards by technology, step-by-step simulator, self-test. Includes a checker that runs the project's reading gate. Target output language is 100% accented Vietnamese.
---

# Reading Material Skill (reading.html) — Rikkei Education

This file has two readers. The block between the `PIPELINE-RULES` markers below is the rule set the pipeline loads into the reading prompt (`templates/prompts/reading_master_prompt.j2`): short commands, with numbers. Everything outside the block is the procedure for a human operator or for Claude writing a reading by hand. Component markup lives in `reference/html_snippets.md`; the map from the former 25 numbered directives and the list of what the code enforces live in `reference/directive_map.md`.

The standard is the one the reading gate (`python -m core.harness verify <reading.html> --kind reading`) accepts: the CTDL, NodeJS and ReactJS readings pass it. Where an older reading or an older version of this skill disagrees, the block below wins.

<!-- PIPELINE-RULES:BEGIN -->
Size and structure
- Target 1,000-1,300 words of prose, never above 1,400. The first lesson of the course may reach 1,700 including its orientation block. Prose excludes code, output blocks and URLs; tables, the self-test and "Học cùng AI" count. Hard per-section limits for Sections 1/2/3/4/5: 140/440/310/180/220 words. One main problem per lesson; cut side topics and repeated ideas.
- Reading time is at most 15 minutes (first lesson of the course: 16) = prose words / 150 + non-blank code lines / 20 + 0.5 per runnable sandbox + 2 for the simulator. With a full page of prose, 3 sandboxes and the simulator, only about 50 non-blank lines of code remain for the whole page.
- Use at most 3 runnable sandboxes per page, one per example of Section 3. Pipeline rule (KS26 itself only sets the cap of 3): Section 2 code is static. Write one main listing in full once; later code shows only the part that changes. Replace any further example with a result table or an inline one-liner.
- Self-test (Section 5): each question plus its 4 options and explanation stays within 60 words.
- Five sections with ids `section-1` to `section-5`: 1 Problem, 2 Syntax and mechanism, 3 Practical examples, 4 Summary and common mistakes, 5 References and self-test.
- The page frame already renders every section `h2` and the page `h1`. Write only `h3` sub-headings, numbered by section: 2.1, 2.2, 2.3, 3.1, 3.2, 3.3, 4.1, 4.2, 4.3. Never write `h1` or `h2`. A sub-heading carries its number once: "3.1. Tên ví dụ". No second number and no label prefix such as "Ví dụ" or "Cơ bản:" after it.
- The page `h1` is the clean topic, never "Lesson 01 -" or "Bài 01 -".

One scenario, rising difficulty
- One real business scenario runs through the whole lesson (and every lesson of the session when a business domain is given). Never switch to an unrelated topic.
- Section 1 uses the simplest instance (one field, one value). Each of 2.1, 2.2, 2.3 adds exactly one increment. 3.1 is minimal (1-2 lines, no branching), 3.2 adds one layer, only 3.3 may reach full complexity. Never invert this order.
- Use only concepts taught up to this lesson. A term from the forbidden scope must not appear anywhere: code, comments, identifiers, headings, prose.

Section content
- First lesson of the course only: a separate orientation block "Định hướng môn học" stands before Section 1, with exactly three parts in this order: "Môn học này học gì" (table of the course stages), "Học xong bạn làm được gì" (4-5 outcomes plus the final product), "Lợi ích cho bạn" (later courses, jobs, work with AI, naming the AI levels of the course). About 200 words, no technical concept, no code, no lesson scenario in it, and no orientation lines inside Sections 1-5. Every other lesson has no such block.
- Section 1: at most 4 short paragraphs: the scenario, why the old or manual way fails (two concrete risks), the need for the lesson concept. Plain language. The Section 1 title is general (it states the purpose of the lesson and carries no lesson-specific term). One hero image with a caption right below it; no hand-drawn diagram in Section 1 when an image is available.
- Section 2, each of 2.1, 2.2, 2.3 in this order: (1) a short paragraph, (2) a requirement box "Yêu cầu bài toán" (sky) with the context and the expected result, (3) the syntax or code card, (4) a bullet list explaining each component, naming the exact identifiers of the card in code badges. One diagram or table per sub-heading is enough.
- At most 1 simulator per page. Its wrapper carries `class="sim"` or `data-simulator="1"`; when the page builder draws it from data, write no simulator markup yourself.
- Section 2.4 for code lessons: a step-by-step simulator titled "2.4. Mô phỏng cơ chế vận hành từng bước" with controls Previous, Next, Reset and Auto-run, a code tracker (active line highlighted), a variable-state table and a console log. Every label is Vietnamese. Orientation lessons and non-code subjects have no simulator. A course may instead place one "Mô phỏng tương tác" block at the end of Section 3; use one placement only.
- Section 3 applies Section 2: three `h3` examples 3.1, 3.2, 3.3, each applying exactly one idea of Section 2, in the same order, on the same scenario. Right below its heading each example carries the sentence "Áp dụng mục 2.1: ..." (2.1, 2.2, 2.3 in turn) naming that idea. An example that only shows a library call or repeats Section 2 with bigger numbers does not qualify.
- Each example has a requirement box "Yêu cầu bài toán" above its code, whose text starts with a capital letter, and a complete code block (a command block, a table or a diagram for non-code subjects). An example is opened in its own dialog: restate its input data and never write "ở phần trên" or "the section above".
- A sentence telling learners to keep doing something names what and why.
- Section 4: 4.1 key takeaways (3-5 bullets, one sentence each); 4.2 a decision table; then 1 or 2 common mistakes, each under its own heading that starts with "Lỗi" after the number ("4.3. Lỗi ...", "4.4. Lỗi ..."). 4.1 and 4.2 hold no code block.
- Every common mistake has these parts in this order, each label opening its own paragraph and never placed inside a table: `<p><strong>Tình huống:</strong> ...</p>` (one sentence), the wrong code block when the course has code, `<p><strong>Chạy thử:</strong> ...</p>` (a concrete input and how the changing variable moves, step by step, to the error or wrong output; a trace table may follow this paragraph), `<p><strong>Vì sao:</strong> ...</p>` (the cause, linked to the idea of Section 2 it breaks), `<p><strong>Cách sửa:</strong> ...</p>` (point to the correct code already shown and the input to rerun). Never state only the error and the fix.
- Section 5, before the self-test: one block "Học cùng AI", at most 80 words with its heading, exactly two items: (1) one sample request asking an AI to explain or quiz the learner on the lesson topic, saying explicitly that it must not give a full solution (level AI-1); (2) one task that catches a wrong AI answer by rerunning code of the reading or comparing with a number in it. No product promotion, no tool tutorial.
- Section 5: exactly 2 scenario-based multiple-choice questions with 4 options each, answerable only from the concrete names, values and results printed in the reading; the correct answer is not always the same letter. References: only real official `https://` documentation URLs, never invented ones; if unsure, write fewer links.
- Lesson of a session declared as Orientation in the course outline (not the first lesson of an ordinary course): one lesson with three parts of content spread across the five sections of the page (course overview and roadmap in Section 1; concepts, learning method and prerequisites in Section 2; demo of the final product and milestones in Section 3); Section 4 keeps takeaways and common study mistakes, Section 5 keeps references and the self-test; no code block, no sandbox, no simulator. The rules on Section 3 examples and common mistakes do not apply to it.
- Non-code subject (analysis and design, Agile, architecture): no source code at all; use Mermaid or UML diagrams, rule tables and scenarios (Gherkin, user stories).

One storyline
- Define every term at first use, inside the scenario of the lesson. Do not use a concept taught in a later lesson: say it plainly instead, for example "nhiều nhất n bước, khi mã đứng cuối hoặc không có". Do not rely on an outside analogy that needs a later technique to make sense; at most one closing sentence names the later session.
- Show every number of the text on the data of the lesson (a small table or a sandbox) instead of asserting it.

Completeness
- List every item of the lesson scope first. Each item appears with: what it is, its syntax, one runnable or printed example with the result, and when it goes wrong. No item is only named in passing.
- Content outside the lesson scope is removed, not moved into a side note.

Language and tone
- Accented Vietnamese for all prose, labels, code comments and printed strings. Code identifiers are English and follow the language convention. Code card titles are descriptive Title Case.
- Plain engineering tone. Banned words: {{BANNED_WORDS}}. Banned fluff: {{BANNED_PHRASES}}. Write "Lỗi thường gặp", "Lưu ý thực tế", "Mô hình sai cần tránh" instead.
- An English term is followed by its Vietnamese gloss on first use.

Typography and callouts
- No emoji or pictograms; the only glyphs are Phosphor icons (`ph-bold ph-*`). No square-bracket tags such as `[NOTE]`. No ALL CAPS heading, button or badge. Italics only for captions under images. Every sentence and every list item ends with a period.
- Callouts by role on light tints with dark text: amber for notes and warnings, rose for errors, emerald for good practice, sky for tips and requirement boxes. Never put a code block inside a callout.

Illustrations and technical hygiene
- Sections 2-4 use inline SVG or Mermaid only, never `<img>`. Every image or diagram has a caption right below it ("Hình X.Y: ..."), written as a plain description and never as "Sơ đồ 2D flat vector minh họa ...". An inline SVG uses a 16:9 `viewBox`, class `rikkei-diagram`, no fixed width or height. Labels are Vietnamese; no code inside images; no title banner inside an image.
- Light page: no `dark:` classes and no dark section or card backgrounds; only code cards and the console are dark.
- `type="button"` on every button; `event.preventDefault()` in form handlers; tables inside `div.overflow-x-auto`; ids match their JavaScript selectors one to one. No leftover template placeholder (a name in double braces, `{clean_title}`) and no text "Nội dung đang được cập nhật".

Truth
- Every printed value, status code and result in the text and in the simulator is the real result of the code shown. The self-test answers use those same results.
- Never state a measured time, memory size, benchmark or speed ratio unless the lesson data supplies it from a real run: count steps on the lesson data instead. When a course profile is given, its section on verification says where measured numbers come from; never ask learners to benchmark inside the browser sandbox.
- Technical claims are exact and checkable: name the error the runtime actually raises and the output it actually prints; never write vague effects such as "chương trình bị treo", "cạn tài nguyên" or "sập" unless the code really runs forever. Quadratic growth is "tăng theo bình phương", never "cấp số nhân" or "hàm mũ". A single line is not automatically constant time when a built-in call or a slice walks the data; say so. When a claim holds only under a condition (sorted input, worst case, all items valid), state the condition. Numbers shown as expected output must be the numbers the code really produces.
- `image_prompt` describes the everyday scene of section 1 (people, places, objects in that situation) in English. It never asks for text, numbers, code, charts, graphs or formulas inside the image: generated text in images is often wrong.
<!-- PIPELINE-RULES:END -->

## 0. How to work (operator)

1. **Never redesign the approved look.** Copy the page frame (head, styles, sidebar, scripts) from `docs/ks26/mau/reading_ks26.html` or an approved reading of the same course and change only content and simulator. This skill governs content and rules, not new visuals.
2. **Write the reading before anything that depends on it** (reading questions, quiz, lab, slides, exercises). They reuse its names, data and messages.
3. **Verify, do not assume.** Run every code example and every number for real, then run `scripts/check_reading.py` (section 5) and the gate. Do not report done on a failing check.
4. `tech_stack` and, when given, `chosen_domain`, `allowed_scope`, `forbidden_scope` always come from the course data. Never invent a default stack.

## 1. Notes on the rules

- **Standard and profiles.** The shared standard is `docs/ks26/KS26_AI_FIRST.md`; the look is `docs/ks26/KS26_DESIGN_SYSTEM.md`; the per-subject-group profiles are in `docs/ks26/ho_so_mon/` (`core/course_profiles.py` picks one by course code or name and never borrows the profile of another group); a ready-made spec example is in `docs/ks26/vi_du_dac_ta_mon/`.
- **Word limits.** The per-section limits come from `section_word_budgets()` in `core/reading_budget.py`. A section above 120 percent of its limit raises a warning in the gate; the page total decides acceptance.
- **Sandbox placement.** KS26 only caps a page at 3 sandboxes. Static code in Section 2 is a rule of the pipeline, which turns every code block of Section 3 into a sandbox. A page built by hand may place one of its 3 sandboxes in Section 2, as the approved sample does.
- **Time budget.** A theory session fits 120 minutes of evening self-study, so the reading time is measured, not estimated by eye: `python goi_ky_nang_hoc_lieu/skills/reading_generator/scripts/dem_thoi_luong.py <reading.md> [--first]` exits 1 when a reading is over the limit. Keep code out of `text` blocks (they are not counted as code lines).
- **First lesson.** The orientation block is `<section id="course-orientation">`, before Section 1 and outside the five numbered sections. The video script follows the same order. This is separate from a session declared as Orientation.
- **Measured numbers.** Follow section 3 of the course profile. For `thuat_toan_python`, timing tables (`timeit`), recursion-limit facts and speed comparisons come from real CPython runs embedded as data. Other profiles state their own source.
- **Sandbox only where an engine exists.** The page builder (`core/renderers/reading_renderer.py`) decides which code blocks become runnable: Python with Pyodide, browser JavaScript with a worker, SQL with AlaSQL. CLI, Git, Docker, architecture and non-code subjects get static terminal blocks, tables, Mermaid or diagrams. Never load Pyodide for a non-Python subject. Express and MySQL code cannot run in a browser: keep it as static code cards and feed the simulator with results from real runs.
- **Hero image.** Section 1 carries one 2D flat vector image made with `image_prompt_standard`; when no image exists the builder falls back to an inline 16:9 SVG. Never ask for a banner baked into an image.
- **Common mistakes.** The validator recognises a mistake by its heading ("Lỗi ..."), its four labels or its code block, and ignores labels inside tables. Section 4 order is 4.1, 4.2, then the mistakes.
- **Run everything.** Every snippet, command, query and printed value is executed for real and copied exactly. The validator cannot execute code; this remains the operator's job.
- **Legacy anchors.** `problem-intro`, `data-structure`, `interactive-demo`, `summary-notes`, `self-test` are read only by `core/pm_validators/quality_gates.py`; add them on an inner element only when that gate matters.

## 2. Section blueprint

0. **Orientation block (`course-orientation`).** First lesson of the course only: three parts.
1. **Problem (`section-1`).** Hero image, short story, general title.
2. **Syntax and mechanism (`section-2`).** 2.1, 2.2, 2.3: paragraph, requirement box, code card, component bullets. 2.4: the simulator.
3. **Examples (`section-3`).** 3.1, 3.2, 3.3, each with its sentence "Áp dụng mục 2.x" and a requirement box.
4. **Summary and mistakes (`section-4`).** 4.1 takeaways, 4.2 decision table, 4.3 and 4.4 one or two mistakes (Tình huống, wrong code, Chạy thử, Vì sao, Cách sửa).
5. **References and self-test (`section-5`).** Real official links, the block "Học cùng AI" (`learn-with-ai`), then 2 scenario questions and one check button.

## 3. Variants

- **Simulator at the end of Section 3.** The ReactJS and NodeJS courses place one "Mô phỏng tương tác" block after 3.3 instead of 2.4. The visual linter and the gate accept this when the block carries a `sim` class or id (or the heading "Mô phỏng tương tác") and contains the controls. A page still has at most one simulator. Do not mix the two placements inside one course.
- **Non-code subjects and sessions declared as Orientation.** No Section 2.4 is required, no source code, no sandbox.

## 4. Rewriting an existing reading

Keep its images and figure captions. Keep the Section 1 title general. Touch layout only where needed, one small change at a time. Stay within the 15-minute budget. After the rewrite, re-check the reading questions, quiz and self-test against the new text and fix every mismatch.

## 5. Procedure and checker

1. Read the lesson data (`tech_stack`, scenario, `allowed_scope`, `forbidden_scope`, outcomes) and the previous lesson's reading for names and data.
2. Outline the five sections and the word limits. Write the code first and run it.
3. Write the page from the frame; add simulator data from real runs.
4. Run `python goi_ky_nang_hoc_lieu/skills/reading_generator/scripts/check_reading.py <reading.html> --tech-stack <stack> [--first-lesson]`; fix and repeat. The script runs the same validator the pipeline reviewer runs (section ids, 3 examples, emoji, banned words from `core/harness/text_rules.py`, requirement box, Pyodide compatibility, word budget, English identifiers, official references) plus the extra checks: `href="#"`, buttons without `type`, images without caption, `dark:` classes, ALL CAPS headings and buttons, square-bracket tags, unrendered placeholders. It does not execute your code and does not judge whether the content teaches well.
5. Run the verification gate: `python -m core.harness verify <reading.html> --kind reading` (exit 0 required; exit 2 means a tool was missing, so name it and do not claim verified).
6. Open the page in a browser, operate every button, check the console for errors and a 390 px width for horizontal scroll.

## 6. Builder and page design

- **Builder (reading.md is the source).** For a profile whose sandboxes run Python in the browser (`thuat_toan_python`), write `reading.md` and generate the page instead of hand-editing HTML; for other profiles use static code cards and the hand-built frame.

  ```bash
  python goi_ky_nang_hoc_lieu/skills/reading_generator/scripts/md_to_reading_html.py "<lesson>/reading"
  python goi_ky_nang_hoc_lieu/skills/reading_generator/scripts/md_to_reading_html.py --help
  ```

  The folder `reading/` holds `reading.md`, `hero.svg` (Section 1 illustration), `sim.html` and `sim.js` (the 2.4 simulator, lesson specific), `selftest.json` (answers and explanations of the 2 questions) and receives `reading.html`. The builder loads `reference/ks26_page.css`, `reference/ks26_page.js` and applies `reference/ks26_design.css` through `scripts/apply_design.py` (idempotent; hand-built pages: `python goi_ky_nang_hoc_lieu/skills/reading_generator/scripts/apply_design.py reading.html --eyebrow "IT-301 · Session 01 · Lesson 02 · Bài đọc"`). The eyebrow is derived from the folder names. Rendering hints in `reading.md` are documented at the top of the script. When testing offline, load the real highlight.js, not a stub: without its stylesheet `pre code.hljs` falls back to `display: inline` and lines overlap (`ks26_design.css` sets `display: block`).
- **Summary cards with detail dialogs.** The orientation block and Section 3 are shown as summary cards that open a dialog with previous and next buttons. In `reading.md` put `<!-- layout=cards -->` under the `## ...` heading and start every `### ...` with one line `Tóm tắt: ...` (at most about 20 words; for Section 3 it begins "Áp dụng mục 2.x: ..."). A reference such as "mục 3.2" becomes a link that opens the dialog. A sandbox followed by a `text` block shows "Kết quả mong đợi" right under the code, and the page reports "Khớp" or "Chưa khớp" after a run. Sandboxes that reuse earlier functions load them from a hidden shared prelude. The wrong code of a mistake goes in a `<!-- bad -->` block.
- **Design.** Warm light surfaces `#fffdfc` and `#f7f4f3`, Space Grotesk headings with a red dash, JetBrains Mono eyebrow "Course · Session · Lesson · Bài đọc", dark code windows `#171719`, compact tables. It is added by `apply_design.py`.

File names in a lesson folder: `reading/reading.md`, `reading/reading.html`, and `reading_questions/` for the reading questions.

## 7. Reference files

- `reference/html_snippets.md` — component markup: callouts, code cards, sandbox, comparison cards, simulator, self-test, decision table.
- `reference/directive_map.md` — old directive numbers mapped to these rules, and what the code enforces.
- Builder and design: `reference/ks26_page.css`, `reference/ks26_page.js` (page style and runtime used by the builder), `reference/ks26_design.css` (design layer), `scripts/md_to_reading_html.py`, `scripts/apply_design.py`, `scripts/dem_thoi_luong.py`.

## Đặt tên bằng tiếng Anh (chốt 2026-12-23)

Biến, hàm, lớp, khóa JSON, tên tệp và tên thư mục đều là tiếng Anh có nghĩa, không dùng tiếng Việt kể cả không dấu (`totalPrice`, `exercise_brief.md`, `reading/`). Chữ hiển thị cho sinh viên vẫn là tiếng Việt có dấu. Bảng tên thư mục và tệp: `docs/ks26/KS26_AI_FIRST.md` mục 8; khi mục khác của skill này nêu tên tiếng Việt thì dùng tên trong bảng.
