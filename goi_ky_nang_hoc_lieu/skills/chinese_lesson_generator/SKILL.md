---
name: chinese_lesson_generator
description: Orchestrator of the Chinese-language (HSK, Mandarin) learning-resource skill set. Input is a YouTube link or a video file of a lesson; output is the full resource pack of that lesson in the Rikkei brand - interactive reading.html, reading questions with answers, popup video questions, the 5-question lesson quiz, the per-session homework, the session entrance and exit quizzes - and, when asked, the push to lms-admin. Runs the steps in order, calls the sub-skills chinese_video_analyzer, chinese_reading_builder, chinese_quiz_homework_builder and chinese_lms_publisher, and owns the shared scripts, brand assets, data schemas and the pack gate. Use for any request to create Chinese-course resources from a video. Output language is 100% accented Vietnamese with Hanzi and pinyin.
---

# Chinese Lesson Generator - Rikkei Education (orchestrator)

One entry for every Chinese-language course (HSK 0-3 on lms-admin, `XUEBA-01`). It turns a lesson video into the whole resource pack and keeps the result the same whichever tool runs it (Claude Code, Codex, Antigravity, Cursor, Gemini CLI). It was derived from the live course HSK 0-3; the observed structure is in `reference/mau_hsk_0_3.md`.

**Why the result does not depend on the tool.** The agent only writes CONTENT, as JSON files (schemas in `reference/lesson_spec.md`). Scripts in `scripts/` apply the Rikkei frame (logo, red `#be111c`, fonts, light mode), the quiz labels, the answer positions, the points, the LMS files and the checks. A different model writes different sentences, never a different frame. Do not hand-write `reading.html`, `quiz.json`, `.xlsx` or `homework.md`: build them from the spec so that the checks below mean something.

Where this skill set and `reading_generator` or `quiz_generator` disagree for a Chinese course, this set wins. For everything it does not say, the project rules in `AGENTS.md` apply (accented Vietnamese, light mode only, 15-minute reading, scenario questions, banned words from `core/harness/text_rules.py`). Do not use this set for a programming or concept course.

## 1. The skill set

| Step | Skill (read `goi_ky_nang_hoc_lieu/skills/<name>/SKILL.md`) | Input | Output |
|---|---|---|---|
| 1 | `chinese_video_analyzer` | video link or file, optional textbook | `Nguồn/source.json`, `transcript.txt`, `lesson_analysis.json` |
| 2 | `chinese_reading_builder` | `lesson_analysis.json` | `reading.json` -> `reading.html`; `reading_questions.*` |
| 3 | `chinese_quiz_homework_builder` | analysis and reading | popup, lesson quiz, homework, session quizzes |
| 4 | `chinese_lms_publisher` (only when the user asks to push) | the pack | resources attached on lms-admin |
| gate | `scripts/check_pack.py` (this skill) | a session folder | exit 0 or a list of defects |

Shared files in this folder: `scripts/` (builders and checkers), `assets/logo-rikkei.png`, `assets/examples/` (one valid spec per type, also the smoke test), `reference/lesson_spec.md` (all schemas and the folder layout), `reference/brand.md` (colours, fonts, logo), `reference/AGENT_PROMPT.md` (one paste-in prompt for a tool that has no skill loader), `reference/mau_hsk_0_3.md` (observed course data).

## 2. How to work

1. **Ask only for what is missing.** Needed: the video (link or file), the position in the course (Buổi, Lesson), and whether to stop at files or also push to the LMS. Everything else is derived. If a LMS connector is available, the position and the course tree come from it (`chinese_lms_publisher`).
2. **The lesson source is the truth.** Transcript plus textbook text or slides. Never invent a word, sentence, stroke count or grammar rule that is not in the source or in the HSK 3.0 syllabus level of the course. No transcript means stop and ask (`fetch_video_source.py` exits 3 and says how); never write from the video title.
3. **Order.** Analysis -> reading -> reading questions -> popup -> lesson quiz -> (once all lessons of the Buổi are done) homework -> session quizzes. Quiz, popup and homework reuse the words, sentences and names of the reading, so the reading comes first.
4. **Knowledge boundary.** Use only Hanzi, words and grammar taught up to the current lesson (`known_before` in the analysis decides). A later word may appear only glossed in place and never as a question or an answer key.
5. **Names and numbers.** Folders and xlsx files use the Buổi number (`Session 07`). The quiz title on the LMS uses the number of the textbook lesson: `XUEBA - Session 06 - Lesson 02`, because the LMS "Session NN" equals the book lesson and NOT the Buổi position. Observed on HSK 0-3: Buổi 1 = Session 01, Buổi 3 = Session 02, Buổi 4 = Session 03, Buổi 5 = Session 04, Buổi 6 = Session 05, Buổi 7 = Session 06. Always read the mapping from the existing quizzes in `/exams-sets-el`; when none exist, ask.
6. **Estimates are labelled.** A time mark, stroke count or pinyin that was not verified goes into `uncertain` of the analysis and into the final report. Say "ước lượng" for anything not taken from the transcript.
7. **Boundary of edits.** Resources go only under `output/<course>/` (and `storage/`, `scratch/`). Do not edit `core/`, `templates/` or other skills to make a check pass: report the problem with file, line and how to reproduce, and wait. Do not commit unless the user says so.

## 3. Verify, then report

Run from the repo root, in this order, and fix until each exits 0:

```
python goi_ky_nang_hoc_lieu/skills/chinese_lesson_generator/scripts/check_pack.py "output/<course>/Session NN - <name>" --harness --pinyin
python goi_ky_nang_hoc_lieu/skills/chinese_lesson_generator/scripts/check_strokes.py "output/<course>/Session NN - <name>"
```

- `check_pack.py` checks the folder layout, runs `check_chinese_reading.py` on every reading, counts quiz, reading-question and popup items, and with `--harness` runs `python -m core.harness verify` on the lesson and session quizzes. `--pinyin` needs `pip install pypinyin` (exit 2 and "BỎ QUA" without it, which is NOT a pass). `check_strokes.py` needs network (exit 2 without it).
- The reading gate `python -m core.harness verify <reading.html> --kind reading` assumes the five sections `section-1` to `section-5` of a programming reading and reports "thiếu các Section ID" on a Chinese reading. Run it only if the person asks; record its other findings (emoji glyph, table wrapper) and fix those; do not change the gate or the frame to silence the structure finding.
- By hand, once: every Hanzi and pinyin pair against the textbook, every translated sentence against the source, every self-test answer against its text, every stroke the script could not reach. Open one reading in a browser: press every "Nghe" button, open every self-test item, check the console and a 390 px width.

Final report to the user: what was built per lesson (paths), the gate results with the exact exit codes, what was not run and why, every `uncertain` item, which time marks are estimates, and what was pushed to the LMS (ids) or that nothing was pushed. Never say "done" while a check failed or was skipped without naming it.

## 4. Known issues in the existing HSK 0-3 resources

Seen while building this skill set; fix in place, do not regenerate the whole course:

- Reading of Buổi 3 Lesson 03 says "BUỔI 2 · LESSON 03", but the LMS places it in Buổi 3.
- Reading of Buổi 1 Lesson 01 showed a dark background outside the LMS frame (cause not inspected; probably a dark-theme media query).
- The "▶ nghe" buttons of the old readings use a glyph that the harness reports as an emoji.
- Quiz question 1 of Buổi 1 Lesson 01 ends with `??`; the lesson quiz there is scored 5/100 (1 point each).
- Homework part numbers and positions disagree from Buổi 3 on and the grading criteria are empty.
- Buổi 2 and Buổi 8 to 18 have lessons without video or reading yet.
- Buổi 7 has no homework yet.
