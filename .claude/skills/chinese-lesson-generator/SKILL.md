---
name: chinese-lesson-generator
description: "Orchestrator of the Chinese-language (HSK, Mandarin) learning-resource skill set. Input is a YouTube link or a video file of a lesson; output is the full resource pack of that lesson in the Rikkei brand - interactive reading.html, reading questions with answers, popup video questions, the 5-question lesson quiz, the per-session homework, the session entrance and exit quizzes - and, when asked, the push to lms-admin. Runs the steps in order, calls the sub-skills chinese_video_analyzer, chinese_reading_builder, chinese_quiz_homework_builder and chinese_lms_publisher, and owns the shared scripts, brand assets, data schemas and the pack gate. Use for any request to create Chinese-course resources from a video. Output language is 100% accented Vietnamese with Hanzi and pinyin."
---

<!-- Wrapper sinh tự động bởi scripts/sync_agent_entrypoints.py; nguồn thật là goi_ky_nang_hoc_lieu/skills/chinese_lesson_generator/SKILL.md. -->

Đọc và làm đúng toàn bộ tệp `goi_ky_nang_hoc_lieu/skills/chinese_lesson_generator/SKILL.md` (tính từ gốc repo); đó là nguồn thật của skill này. Tài nguyên đi kèm (`reference/`, `scripts/`, `assets/`) nằm trong `goi_ky_nang_hoc_lieu/skills/chinese_lesson_generator/`; chạy mọi lệnh từ gốc repo.
