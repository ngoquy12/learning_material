---
name: chinese_lms_publisher
description: Step 4 of the Chinese-language resource set. Pushes finished Chinese resources to the right place on lms-admin - lesson video link with popup questions (MCP tool), reading HTML folder upload, reading questions with answers, lesson quiz attached to its lesson, session entrance and exit quiz banks in the quiz library, and homework - and verifies each one after saving. Use only after the resources pass their checks and the person has confirmed what to push. Output language is 100% accented Vietnamese.
---

# Chinese LMS Publisher - step 4

Part of the set run by `chinese_lesson_generator`. Pushing changes a live course that students see, so **ask the person once before pushing** (course, Buổi, which resources) and say what each action overwrites. Never push a file you have not read, and never push anything that failed its gate.

## 1. Find the right place

1. Course: `lms_find_courses` ("HSK 0-3" = id `6ae831e6df4821d481b511e7`, admin page `https://lms-admin.rikkei.edu.vn/elearning/<id>`), then `lms_get_course_outline` for the tree of sessions and lessons with their ids.
2. **Naming trap.** On the LMS, "Session NN" is the number of the TEXTBOOK lesson, not the position of the Buổi (Buổi 7 is Session 06 for HSK 0-3). Match by the title text of the session and lessons, and check the result against the video link the lesson already carries. Local folders and xlsx files use the Buổi number; LMS titles of quiz banks use the Session number. Say which mapping you used.
3. `lms_get_lesson_content(lessonId)` shows what a lesson already holds (video, reading, quiz). Read it before overwriting.

If no LMS connector is available in the tool you use, do this step by hand in the browser (`https://lms-admin.rikkei.edu.vn`, the person signs in) or stop at the checked files and give the person a short push checklist.

## 2. What goes where

| Resource | How | Tool |
|---|---|---|
| Lesson video link and popup questions | `lms_set_lesson_video(lessonId, url, durationTime, questions[])` with `Video/popup_questions.json` | MCP |
| Reading HTML (interactive) | Lesson page, reading section, upload the **folder** that holds `reading.html` | Browser |
| Reading questions with answers | Lesson page, reading questions dialog, 3 questions, answer text under each | Browser |
| Lesson quiz (5 questions) | Quiz library `/exams-sets-el` import, then attach the set to the lesson | Browser |
| Session entrance and exit quiz (45 each) | Quiz library `/exams-sets-el` only | Browser |
| Homework | `lms_add_homework` and `lms_update_homework` | MCP |

- `lms_set_lesson_reading` writes a plain-text reading and OVERWRITES it; it cannot edit a reading that came from an HTML folder. Use it only for a lesson that has no HTML reading.
- Reading questions, popup and quiz data come from the builder outputs: `Câu hỏi bài đọc/`, `Video/popup_questions.json`, `Quizz lesson/*.xlsx`, `Quizz session/*.xlsx`.
- `lms_set_lesson_video` returns `questionCount`; it must equal the number you sent (3).

## 3. Browser recipes (Chrome extension or the built-in browser)

General: load the page, find the control with `find`/`read_page`, set text with `form_input`, **never click a native file picker**; upload with the file tool onto the hidden `input[type=file]`. Take a screenshot after each save. Reload before touching the next lesson.

- **Stale-page trap.** Saving a lesson from a page that was open before a previous save can write the old content back and wipe the HTML you just uploaded. Reload the lesson page before each lesson and re-read the reading after saving.
- **Reading HTML.** Upload the folder (the hidden input accepts a directory), wait for the "đã tải" state, save, reload, open the reading and check the title and that the self-test works. A reading uploaded as a single `.html` file loses its folder-relative assets: always the folder.
- **Quiz library import** (`/exams-sets-el`, "Tạo bộ đề trắc nghiệm"): type the title into "Tên bộ đề", leave pass 100 and 3 attempts, upload the xlsx onto the hidden file input (`.xlsx, .xls`), check the toast "Đã nạp 45 câu hỏi" (or 5), press "Tạo bộ đề trắc nghiệm", and confirm the new row shows the right count.
- **Titles.** Lesson quiz: `XUEBA - Session NN - Lesson MM`. Session banks: `XUEBA - Session NN - Entrance Quiz (Ngân hàng 45 câu)` and `XUEBA - Session NN - Exit Quiz (Ngân hàng 45 câu)`. NN is the textbook lesson number.
- **Attach a lesson quiz** to its lesson on the lesson page (quiz section, choose the set by title). Session banks have no slot in the course tree; tell the person.
- **Homework** through the MCP: `lms_add_homework(sessionId, title, description, difficultyLevel EASY|MEDIUM|FAIR|GOOD|EXCELLENT, expectedTime, format, gradingCriteria, sampleLink, tutorial)`. Take every value from `homework.json`; criteria are never left empty. The dialog's Excel import has its own template; download it before using it.

## 4. Verify and report

After each push: read it back (`lms_get_lesson_content`, or the list page), compare counts and titles with the local files, and close the tabs you opened. Report per resource: where it went (course, session, lesson), count, and whether it was read back. Name anything not pushed or not verified, and that nothing was committed to git unless asked.
