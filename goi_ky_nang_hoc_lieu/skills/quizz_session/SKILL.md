---
name: quizz_session
description: Generate comprehensive session-level entrance and exit quizzes based on current and previous lesson topics, exported in the LMS session import template (sheet Template Import Quiz, 14 columns). Target output language is 100% Accented Vietnamese.
---

# Session Quiz Generator Skill - Rikkei Education Standards

## 1. Objective

Design and structure 2 flat-structured multiple-choice decks per theory session: the Entrance Quiz (45 questions) and the Exit Quiz (45 questions), with the Bloom difficulty distribution and the old/new lesson allocation below. The rules the model must obey are in section 2 (the PIPELINE-RULES block, loaded into the session quiz prompt by `core/quiz_engine.py`, together with the code-style block of `core/code_style.py`). The other sections are the procedure for the operator.

## 2. Rules for the model (loaded into the prompt)

<!-- PIPELINE-RULES:BEGIN -->
- Write question_content, answers and explanations in 100% accented Vietnamese. Code identifiers are English (follow the code-style block of the prompt).
- Every question has professional significance: it targets a core technical concept or a concrete developer scenario of the lesson, never general trivia that can be searched without taking the course.
- Use a concrete scenario or a concrete code or configuration example in every question.
- The quiz is done at level AI-0: build the question on the data, code and values of the session, not on general knowledge an AI answers without the course.
- A student who studied the session answers each question in 30 seconds: shorten the question instead of asking for more time.
- Write the question at the Bloom type and difficulty code given in the prompt for the group: Advanced Application (ADVANCED_APPLICATION, old lesson), Debug & Error Analysis (ANALYSIS, old lesson), Optimization & Security (ADVANCED_ANALYSIS, old lesson), Mechanical Understanding (COMPREHENSION, new lesson), Basic Application (BASIC_APPLICATION, new lesson), Basic Analysis (BASIC_ANALYSIS, new lesson), Enterprise Application (APPLICATION, exit quiz), Debug & Code Fixes (ANALYSIS, exit quiz), Creation & Optimization (CREATIVE, exit quiz). For a course without code, debug means diagnosing a wrong design, specification or setting, not code.
- Every wrong option reflects a real misconception of a learner of this subject (a near-synonym principle, a wrong value, a wrong step), never an absurd option anyone can rule out. The 4 options have the same structure and comparable length: each at most 110 characters, longest at most 1.5 times the shortest.
- Keep the question short: at most 220 characters of text (fenced code and tables not counted), one situation and one question, no long story.
- The correct answer must not stand out by length: write distractors as long as or longer than the correct answer. In a whole set at most 25% of questions may have the correct answer as the single longest option.
- Forbidden options: "Tất cả đều đúng", "Tất cả đều sai", "Cả A và B đều đúng", "Không đáp án nào đúng", "Cả 3 đáp án trên đều sai", "All of the above are correct", "All of the above are incorrect", "None of the above".
- Give no hints: do not repeat a distinctive keyword of the question only in the correct option, and avoid grammar clues.
- State the question, options and explanations as standalone domain knowledge, without any of these referral phrases.
- Referral phrases: "in the slide", "on slide", "lecture slide", "slide mentions", "in the lecture", "according to the lecture", "according to the video", "in the video", "from the instructor", "instructor said", "According to Section N", "in the scenario", "trong bài đọc", "theo bài giảng", "Mục N", "dựa vào đoạn văn trên".
- Each explanation says why the option is right or which misconception makes it wrong. Never cite option letters or positions ("phương án B"): the engine reorders the options after generation. Describe an option by its content.
- Put the correct answer in answer_1 with isCorrect 1; the engine rebalances the position so that no position holds more than 40% of the 45 answers.
- Use only knowledge inside the allowed scope given in the prompt. Never use a concept of the forbidden scope.
- Wrap multi-line code in a fenced block with the language tag of the tech stack (for example python or javascript), and wrap inline identifiers and keywords in single backticks. Indentation follows the per-language rule of the code-style block (2 spaces for JavaScript, TypeScript, HTML, CSS, JSON, YAML; 4 spaces for the other languages), never tabs. Keep multi-line code multi-line.
- Output a raw JSON array of the 13 keys STT, question_content, answer_1, explanation_answer_1, answer_2, explanation_answer_2, answer_3, explanation_answer_3, answer_4, explanation_answer_4, isCorrect, difficulty, category. No markdown wrapper.
- Old-lesson questions use only content of earlier sessions; new-lesson questions use only content of this session. Each question can be traced to one lesson.
- Put every piece of code in backticks or a fenced block; the exporter turns them into HTML for the LMS.
- Banned words: {{BANNED_WORDS}}. Banned fluff: {{BANNED_PHRASES}}.
- Technical claims are exact and checkable: name the error the runtime actually raises and the output it actually prints; never write vague effects such as "chương trình bị treo", "cạn tài nguyên" or "sập" unless the code really runs forever. Quadratic growth is "tăng theo bình phương", never "cấp số nhân" or "hàm mũ". A single line is not automatically constant time when a built-in call or a slice walks the data; say so. When a claim holds only under a condition (sorted input, worst case, all items valid), state the condition. Numbers shown as expected output must be the numbers the code really produces.
- "Enterprise Application" means applying the concept to a realistic task, not a business setting: use everyday situations that fit the session topic, and never name a company, a bank, a brand or a business sector unless the prompt gives a business domain.
<!-- PIPELINE-RULES:END -->

## 3. Content & Question Allocation (45 Questions)

The matrix below lives in code as `ENTRANCE_PLAN` and `EXIT_PLAN` (`core/harness/quiz_rules.py`); the gate `quiz_session` checks it on the `difficulty` and `category` columns.

### 3.1. Entrance Quiz

Evaluates previous lesson knowledge retention (2/3 ratio) combined with new lesson warm-up (1/3 ratio) to control self-study discipline.

- **30 Old Lesson Questions** (category `BAI_CU`):
  - `STT 1-12 (12 questions)`: Advanced Application | difficulty: `ADVANCED_APPLICATION`.
  - `STT 13-21 (9 questions)`: Debug & Error Analysis | difficulty: `ANALYSIS`.
  - `STT 22-30 (9 questions)`: Optimization & Security | difficulty: `ADVANCED_ANALYSIS`.
- **15 New Lesson Questions** (category `BAI_MOI`):
  - `STT 31-36 (6 questions)`: Mechanical Understanding | difficulty: `COMPREHENSION`.
  - `STT 37-42 (6 questions)`: Basic Application | difficulty: `BASIC_APPLICATION`.
  - `STT 43-45 (3 questions)`: Basic Analysis | difficulty: `BASIC_ANALYSIS`.

The first theory session of a course has no previous lesson, so it has NO entrance quiz: only the exit quiz is generated, and an entrance quiz already on disk is left untouched (`session_quiz_sets` in `core/session_types.py`). Only theory sessions have session quizzes. A session type written in the PM wins over words in the session title. Project, hackathon, practice, orientation and exam sessions are not counted as theory sessions when looking for the "previous lesson".

### 3.2. Exit Quiz

Measures immediate in-class knowledge absorption and application for the new lesson (category `BAI_MOI`).

- **45 New Lesson Questions**:
  - `STT 1-18 (18 questions)`: Enterprise Application | difficulty: `APPLICATION`.
  - `STT 19-33 (15 questions)`: Debug & Code Fixes | difficulty: `ANALYSIS`.
  - `STT 34-45 (12 questions)`: Creation & Optimization | difficulty: `CREATIVE`.

### 3.3. 15-Question Student Exam (operator step)

The system generates and archives the full 45-question bank; it does not produce a 15-question file. The paper administered in class has EXACTLY 15 questions that the instructor picks from the bank with these fixed ratios:

1. **Entrance exam (15)**: 10 old lesson questions (4 from STT 1-12, 3 from STT 13-21, 3 from STT 22-30) + 5 new lesson questions (2 from STT 31-36, 2 from STT 37-42, 1 from STT 43-45).
2. **Exit exam (15)**: 6 from STT 1-18, 5 from STT 19-33, 4 from STT 34-45.

### 3.4. Student capability classification (operator step, not implemented in code)

#### A. Entrance quiz, 6 groups (15 questions, of which 5 are new lesson):

- **Gương mẫu (Model Student)**: score 13 or more AND new lesson 5/5. Assign as team leader or give harder creative tasks.
- **Ổn định (Stable/Average)**: score 10-12 AND new lesson 3 or more. Push to the model group.
- **Tư duy tốt (High Logic, Lazy)**: score 10-12 AND new lesson below 3. Warn about self-study discipline.
- **Nỗ lực (Diligent but Gap)**: score 7-9 AND new lesson 3 or more. Remediate the old foundation in class.
- **Ẩn mình (Hidden Potential)**: score 7-9 AND new lesson below 3. Re-read the materials in class.
- **Nguy cơ (At-Risk)**: score below 7. Require 1:1 mentoring or TA support.
- Gap rule: a score of 13 or more with new lesson below 5 is classified as Ổn định when new lesson is 3 or 4, and as Tư duy tốt when it is below 3.

#### B. Exit quiz, 4 groups (15 questions):

- **Làm chủ (Mastery)**: score 13-15. Assign project-based homework and a TA mentor role.
- **Đạt (Proficient)**: score 10-12. Require code comments or documentation and advanced homework.
- **Cơ bản (Basic)**: score 7-9. Require redoing the lab from scratch without sample code.
- **Cần kèm (Needs Mentoring)**: score below 7. 1:1 mentoring right after class.

## 4. File format of the delivered quiz

Each set has its own folder in the session folder, with one md and one xlsx: `entrance_quiz/` (`entrance_quiz.md`, `entrance_quiz.xlsx`) and `exit_quiz/` (`exit_quiz.md`, `exit_quiz.xlsx`); the gate `quiz_session` reads both files.

1. xlsx: the LMS session import template (`session_quiz_import_template.xlsx`). Sheet `Template Import Quiz`, one question per row, 14 columns in this exact order: `question_content`, `type`, `points`, `category`, `difficulty`, `answer_1`, `answer_2`, `answer_3`, `answer_4`, `isCorrect`, `explanation_1`, `explanation_2`, `explanation_3`, `explanation_4`; plus sheet `Huong dan` copied from the template. `type` is `SINGLE_CHOICE`, `points` is 1, `category` is `BAI_CU` or `BAI_MOI`, `difficulty` is the code of section 3 (the template also accepts the numbers 1-11 and the Vietnamese labels), `isCorrect` holds the position of the correct answer from 1 to 4 (1 is A), `explanation_N` explains option N. The model JSON keeps the keys of section 2; `core/quiz_excel.py` maps them to these columns.
2. md: title line, then groups `## Nhóm: <Bài cũ|Bài mới> - <Bloom type> (<difficulty code>)`, each question as `### Câu N`, the question, the options `A.` to `D.`, `**Đáp án đúng:** X`, and the explanation of each option as `- A: ...` to `- D: ...`, questions separated by `---`.
3. Cells with code are HTML (`<code>`, `<pre><code class="language-...">`), converted by `core/quiz_excel.py` through `core/lms_html.py`; the md keeps Markdown. The gate rejects a backtick left in an xlsx cell.
4. The md and the xlsx are written from the same list after the options are rebalanced, so they agree on the correct answer.
5. **When you write the set by hand** (no pipeline): write only `entrance_quiz.json` or `exit_quiz.json` in that folder, then run `python -m core.harness export-quiz "<that json>" --balance`. It writes the md and the xlsx, spreads the correct answers over A to D, and names every incomplete question. The json is a list of objects with the keys `question_content`, `category` (`BAI_CU` or `BAI_MOI`), `difficulty` (code of section 3), `bloom` (the type name of section 3), `answer_1` to `answer_4`, `isCorrect` (1 to 4) and `explanation_answer_1` to `explanation_answer_4`.

## 5. Generation and review flow (in `core/quiz_engine.py`)

- Questions are generated in batches of 3. Each batch is checked with the same rules as the gate (referral phrases, forbidden options, banned words, code style, forbidden scope, question length, option length and spread, and a batch whose correct answer is the single longest option in 2 of 3 questions); the specific errors are fed back to the model for the next attempt.
- After 3 failed attempts the last batch is NOT accepted silently: its questions carry `needs_review`, and `export_quiz_to_excel` writes a `<xlsx name>.needs_review.json` file next to the xlsx. The gate `quiz_session` reports it as a warning and the instructor must review that set by hand.
- After all batches, `balance_session_answers` spreads the correct answers over A to D (each explanation moves with its option).

## 6. Verification before delivery

Run `python -m core.harness verify <entrance_quiz or exit_quiz folder> --kind quiz_session` (exit 0 required). The gate checks the count of 45, the headers, md and xlsx agreement, referral phrases, forbidden options, answer position share (error above 40%), the difficulty and category matrix, question length (220), option length (110) and spread (1.5x), and the share of questions whose correct answer is the single longest option (error above 25%) or the single shortest (error above 35%).

Position in the session folder (names come from `core/course_layout.py`):

```text
Session NN - <English title>/
  Lesson NN - <English title>/
  entrance_quiz/        entrance_quiz.md, entrance_quiz.xlsx (bộ đầu giờ; buổi lý thuyết đầu tiên không có)
  exit_quiz/            exit_quiz.md, exit_quiz.xlsx (bộ cuối giờ)
```

Both sets are in-class activities (15 questions each, section 3.3), so they are not counted in the 120-minute self-study budget of a session (`docs/ks26/KS26_AI_FIRST.md`, sections 1A and 3.2).

## Đặt tên bằng tiếng Anh (chốt 2026-12-23)

Biến, hàm, lớp, khóa JSON, tên tệp và tên thư mục đều là tiếng Anh có nghĩa, không dùng tiếng Việt kể cả không dấu (`totalPrice`, `exercise_brief.md`, `reading/`). Chữ hiển thị cho sinh viên vẫn là tiếng Việt có dấu. Bảng tên thư mục và tệp: `docs/ks26/KS26_AI_FIRST.md` mục 8; khi mục khác của skill này nêu tên tiếng Việt thì dùng tên trong bảng.
