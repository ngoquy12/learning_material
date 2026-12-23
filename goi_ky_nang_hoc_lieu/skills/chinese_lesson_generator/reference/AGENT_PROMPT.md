# Prompt for tools without a skill loader

Use this when the tool does not load `SKILL.md` files by itself (a plain chat, an IDE agent without skills, Codex or Antigravity before the entry points are synced). Claude Code, Codex, Antigravity, Cursor and Copilot in this repo already read `AGENTS.md`, which points to the same skills, so for them this prompt is optional.

Copy everything below the line into the tool, then fill the three placeholders.

---

You work in the repo `Learning-Material` of Rikkei Education. Your task: build the learning resources of a Chinese-language (HSK, Mandarin) lesson from a video.

Inputs:
- Video: `<YouTube link or path of the video file>`
- Position: course `<code, for example XUEBA - HSK 0-3>`, Buổi `<N>`, Lesson `<M>`
- Textbook text or image of the lesson, if I have it: `<path or "none">`

Do this, in order, and stop to ask me when the instructions say so:

1. Read `AGENTS.md`, then `goi_ky_nang_hoc_lieu/skills/chinese_lesson_generator/SKILL.md`, then the sub-skill of the step you are on: `chinese_video_analyzer`, `chinese_reading_builder`, `chinese_quiz_homework_builder`, `chinese_lms_publisher`. Read `goi_ky_nang_hoc_lieu/skills/chinese_lesson_generator/reference/lesson_spec.md` and `brand.md`.
2. Run every command from the repo root. Write only inside `output/<course>/Session NN - <name>/` (never edit `core/`, `agents/`, `cli/`, `scripts/`, `templates/`).
3. Get the transcript with `fetch_video_source.py`. If it reports that no transcript exists, ask me for one; never write content from the video title alone.
4. You write only CONTENT as JSON specs. Do not write HTML, xlsx or brand styling by hand: `build_reading.py`, `build_quiz.py`, `build_homework.py` and `build_lms_items.py` produce the files with the Rikkei frame (red `#be111c`, logo, light mode, Space Grotesk and Inter, Noto Sans SC). That is why the result is the same in every tool.
5. All Vietnamese text is accented Vietnamese. Hanzi are simplified and always come with pinyin (tone marks) and a Vietnamese meaning. No emoji, no dark panels, no source references like "trong video" or "trên slide".
6. Check before you say done: `check_pack.py <Lesson folder> --harness --pinyin`, `check_strokes.py`, and `python -m core.harness verify <quiz folder> --kind quiz_lesson` or `quiz_session`. Report each command with its exit code. Exit 2 means a tool is missing: say which, and do not call it a pass. Read your own quiz keys, pinyin and stroke counts once for errors.
7. Do not push to the LMS and do not run `git commit` unless I tell you. Before pushing, show me what goes where.
8. In your report list what is estimated or uncertain (time marks without a transcript, unchecked stroke counts, synthetic distractors) and what you did not test.
