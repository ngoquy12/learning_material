---
name: reading_generator
description: Generate or revise the interactive HTML reading material (reading.html, a 15-minute lesson reading) for a programming, database, tooling or concept lesson at Rikkei Education. Fixed 5-section structure (section-1 to section-5), single business scenario, progressive examples, syntax-first explanations, live sandbox or static code cards by technology, step-by-step simulator, self-test. Includes a checker that runs the project's reading gate. Target output language is 100% accented Vietnamese.
---

# Reading Material Skill (reading.html) — Rikkei Education

This file has two readers. The block between the `PIPELINE-RULES` markers below is the rule set the pipeline loads into the reading prompt (`templates/prompts/reading_master_prompt.j2`): short commands, with numbers. Everything outside the block is the procedure for a human operator or for Claude writing a reading by hand. Component markup lives in `reference/html_snippets.md`; the map from the former 25 numbered directives and the list of what the code enforces live in `reference/directive_map.md`.

The standard is the one the reading gate (`python -m core.harness verify <reading.html> --kind reading`) accepts: the CTDL, NodeJS and ReactJS readings pass it. Where an older reading or an older version of this skill disagrees, the block below wins.

<!-- PIPELINE-RULES:BEGIN -->
Size and structure
- Total 1,500-2,000 words of visible text (code and UI labels count, scripts and styles do not). Hard per-section split for Sections 1/2/3/4/5: 240/720/520/280/240 words (sum 2,000; constants in `core/reading_budget.py`). One main problem per lesson; cut side topics and repeated ideas.
- Self-test (Section 5): each question plus its 4 options and explanation stays within 60 words.
- Five sections with ids `section-1` to `section-5`: 1 Problem, 2 Syntax and mechanism, 3 Practical examples, 4 Summary and common mistakes, 5 References and self-test.
- The page frame already renders every section `h2` and the page `h1`. Write only `h3` sub-headings, numbered by section: 2.1, 2.2, 2.3, 3.1, 3.2, 3.3, 4.1, 4.2, 4.3. Never write `h1` or `h2`. A sub-heading carries its number once: "3.1. Tên ví dụ". No second number and no label prefix such as "Ví dụ" or "Cơ bản:" after it.
- The page `h1` is the clean topic, never "Lesson 01 -" or "Bài 01 -".

One scenario, rising difficulty
- One real business scenario runs through the whole lesson (and every lesson of the session when a business domain is given). Never switch to an unrelated topic.
- Section 1 uses the simplest instance (one field, one value). Each of 2.1, 2.2, 2.3 adds exactly one increment. 3.1 is minimal (1-2 lines, no branching), 3.2 adds one layer, only 3.3 may reach full complexity. Never invert this order.
- Use only concepts taught up to this lesson. A term from the forbidden scope must not appear anywhere: code, comments, identifiers, headings, prose.

Section content
- Section 1: at most 4 short paragraphs, about 240 words: the scenario, why the old or manual way fails (two concrete risks), the need for the lesson concept. Plain language. The Section 1 title is general (it states the purpose of the lesson and carries no lesson-specific term). One hero image with a caption right below it; no hand-drawn diagram in Section 1 when an image is available.
- Section 2, each of 2.1, 2.2, 2.3 in this order: (1) a short paragraph, (2) a requirement box "Yêu cầu bài toán" (sky) with the context and the expected result, (3) the syntax or code card, (4) a bullet list explaining each component, naming the exact identifiers of the card in code badges. One diagram or table per sub-heading is enough.
- Section 2.4 for code lessons: a step-by-step simulator titled "2.4. Mô phỏng cơ chế vận hành từng bước" with controls Previous, Next, Reset and Auto-run, a code tracker (active line highlighted), a variable-state table and a console log. Every label is Vietnamese. Orientation lessons and non-code subjects have no simulator. A course may instead place one "Mô phỏng tương tác" block at the end of Section 3; use one placement only.
- Section 3: at least three `h3` examples 3.1, 3.2, 3.3. Each has a requirement box "Yêu cầu bài toán" above its code and a complete code block (a command block, a table or a diagram for non-code subjects).
- Section 4: 4.1 key takeaways (3-5 bullets, one sentence each); 4.2 a decision table; 4.3 at most 2 common mistakes, each a BAD versus GOOD pair of complete code blocks with the cause in one sentence. This is the only place where a static code pair may sit inside a rose callout.
- Section 5: exactly 3 scenario-based multiple-choice questions with 4 options each, answerable only from the concrete names, values and results printed in the reading; the correct answer is not always the same letter. References: only real official `https://` documentation URLs, never invented ones; if unsure, write fewer links.
- Orientation lesson (Session 01): one lesson with three parts (course overview and roadmap, learning method and prerequisites, demo of the final product); no code block, no sandbox, no simulator.
- Non-code subject (analysis and design, Agile, architecture): no source code at all; use Mermaid or UML diagrams, rule tables and scenarios (Gherkin, user stories).

Language and tone
- Accented Vietnamese for all prose, labels, code comments and printed strings. Code identifiers are English and follow the language convention. Code card titles are descriptive Title Case.
- Plain engineering tone. Banned words: {{BANNED_WORDS}}. Banned fluff: {{BANNED_PHRASES}}. Write "Lỗi thường gặp", "Lưu ý thực tế", "Mô hình sai cần tránh" instead.
- An English term is followed by its Vietnamese gloss on first use.

Typography and callouts
- No emoji or pictograms; the only glyphs are Phosphor icons (`ph-bold ph-*`). No square-bracket tags such as `[NOTE]`. No ALL CAPS heading, button or badge. Italics only for captions under images. Every sentence and every list item ends with a period.
- Callouts by role on light tints with dark text: amber for notes and warnings, rose for errors, emerald for good practice, sky for tips and requirement boxes. Outside Section 4.3 never put a code block inside a callout.

Illustrations and technical hygiene
- Sections 2-4 use inline SVG or Mermaid only, never `<img>`. Every image or diagram has a caption right below it ("Hình X.Y: ..."), written as a plain description and never as "Sơ đồ 2D flat vector minh họa ...". An inline SVG uses a 16:9 `viewBox`, class `rikkei-diagram`, no fixed width or height. Labels are Vietnamese; no code inside images; no title banner inside an image.
- Light page: no `dark:` classes and no dark section or card backgrounds; only code cards and the console are dark.
- `type="button"` on every button; `event.preventDefault()` in form handlers; tables inside `div.overflow-x-auto`; ids match their JavaScript selectors one to one. No leftover template placeholder (a name in double braces, `{clean_title}`) and no text "Nội dung đang được cập nhật".

Truth
- Every printed value, status code and result in the text and in the simulator is the real result of the code shown. The self-test answers use those same results.
- Technical claims are exact and checkable: name the error the runtime actually raises and the output it actually prints; never write vague effects such as "chương trình bị treo", "cạn tài nguyên" or "sập" unless the code really runs forever. Quadratic growth is "tăng theo bình phương", never "cấp số nhân" or "hàm mũ". A single line is not automatically constant time when a built-in call or a slice walks the data; say so. When a claim holds only under a condition (sorted input, worst case, all items valid), state the condition. Numbers shown as expected output must be the numbers the code really produces.
- `image_prompt` describes the everyday scene of section 1 (people, places, objects in that situation) in English. It never asks for text, numbers, code, charts, graphs or formulas inside the image: generated text in images is often wrong.
<!-- PIPELINE-RULES:END -->

## 0. How to work (operator)

1. **Never redesign the approved look.** Copy the page frame (head, styles, sidebar, scripts) from an approved reading of the same project (or `templates/html/reading.html`) and change only content and simulator. This skill governs content and rules, not new visuals.
2. **Write the reading before anything that depends on it** (reading questions, quiz, lab, slides, exercises). They reuse its names, data and messages.
3. **Verify, do not assume.** Run every code example and every number for real, then run `scripts/check_reading.py` (section 5) and the gate. Do not report done on a failing check.
4. `tech_stack` and, when given, `chosen_domain`, `allowed_scope`, `forbidden_scope` always come from the course data. Never invent a default stack.

## 1. Notes on the rules

- **Word split.** The 240/720/520/280/240 split comes from `SECTION_WORD_SHARES` in `core/reading_budget.py` (12, 36, 26, 14 and 12 percent of 2,000). A section above 120 percent of its limit raises a warning in the gate; the page total decides acceptance.
- **Sandbox only where an engine exists.** The page builder (`core/renderers/reading_renderer.py`) decides which code blocks become runnable: Python with Pyodide, browser JavaScript with a worker, SQL with AlaSQL. CLI, Git, Docker, architecture and non-code subjects get static terminal blocks, tables, Mermaid or diagrams. Never load Pyodide for a non-Python subject. Express and MySQL code cannot run in a browser: keep it as static code cards and feed the simulator with results from real runs.
- **Hero image.** Section 1 carries one 2D flat vector image made with `image_prompt_standard`; when no image exists the builder falls back to an inline 16:9 SVG. Never ask for a banner baked into an image.
- **Decision table versus mistakes.** Section 4 order is 4.1, 4.2, 4.3. The CTDL readings keep their BAD and GOOD code in rose cards of 4.3; this is the accepted exception to "no code inside a callout".
- **Run everything.** Every snippet, command, query and printed value is executed for real and copied exactly. The validator cannot execute code; this remains the operator's job.
- **Legacy anchors.** `problem-intro`, `data-structure`, `interactive-demo`, `summary-notes`, `self-test` are read only by `core/pm_validators/quality_gates.py`; add them on an inner element only when that gate matters.

## 2. Section blueprint

1. **Problem (`section-1`).** Hero image, short story, general title.
2. **Syntax and mechanism (`section-2`).** 2.1, 2.2, 2.3: paragraph, requirement box, code card, component bullets. 2.4: the simulator.
3. **Examples (`section-3`).** 3.1, 3.2, 3.3 with requirement boxes.
4. **Summary and mistakes (`section-4`).** 4.1 takeaways, 4.2 decision table, 4.3 up to two BAD versus GOOD pairs.
5. **References and self-test (`section-5`).** Real official links, then 3 scenario questions and one check button.

## 3. Variants

- **Simulator at the end of Section 3.** The ReactJS and NodeJS courses place one "Mô phỏng tương tác" block after 3.3 instead of 2.4. The visual linter and the gate accept this when the block carries a `sim` class or id (or the heading "Mô phỏng tương tác") and contains the controls. Do not mix the two placements inside one course.
- **Non-code subjects and orientation lessons.** No Section 2.4 is required, no source code, no sandbox.

## 4. Rewriting an existing reading

Keep its images and figure captions. Keep the Section 1 title general. Touch layout only where needed, one small change at a time. Stay within the 15-minute budget. After the rewrite, re-check the reading questions, quiz and self-test against the new text and fix every mismatch.

## 5. Procedure and checker

1. Read the lesson data (`tech_stack`, scenario, `allowed_scope`, `forbidden_scope`, outcomes) and the previous lesson's reading for names and data.
2. Outline the five sections and the word split. Write the code first and run it.
3. Write the page from the frame; add simulator data from real runs.
4. Run `python skills/reading_generator/scripts/check_reading.py <reading.html> --tech-stack <stack>`; fix and repeat. The script runs the same validator the pipeline reviewer runs (section ids, 3 examples, emoji, banned words from `core/harness/text_rules.py`, requirement box, Pyodide compatibility, word budget, English identifiers, official references) plus the extra checks: `href="#"`, buttons without `type`, images without caption, `dark:` classes, ALL CAPS headings and buttons, square-bracket tags, unrendered placeholders. It does not execute your code and does not judge whether the content teaches well.
5. Run the verification gate: `python -m core.harness verify <reading.html> --kind reading` (exit 0 required; exit 2 means a tool was missing, so name it and do not claim verified).
6. Open the page in a browser, operate every button, check the console for errors and a 390 px width for horizontal scroll.

## 6. Reference files

- `reference/html_snippets.md` — component markup: callouts, code cards, sandbox, comparison cards, simulator, self-test, decision table.
- `reference/directive_map.md` — old directive numbers mapped to these rules, and what the code enforces.
