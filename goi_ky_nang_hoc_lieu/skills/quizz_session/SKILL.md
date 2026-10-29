---
name: quizz_session
description: Generate comprehensive session-level entrance and exit quizzes based on current and previous lesson topics, formatted as 13-column flat structures. Target output language is 100% Accented Vietnamese.
---

# Session Quiz Generator Skill - Rikkei Education Standards

## 1. Objective

Design and structure 2 flat-structured multiple-choice decks per session: the Entrance Quiz (45 questions) and the Exit Quiz (45 questions), with the Bloom difficulty distribution and the old/new lesson allocation below. The rules the model must obey are in section 2 (the PIPELINE-RULES block, loaded into the session quiz prompt by `core/quiz_engine.py`, together with the code-style block of `core/code_style.py`). The other sections are the procedure for the operator.

## 2. Rules for the model (loaded into the prompt)

<!-- PIPELINE-RULES:BEGIN -->
- Write question_content, answers and explanations in 100% accented Vietnamese. Code identifiers are English (follow the code-style block of the prompt).
- Every question has professional significance: it targets a core technical concept or a concrete developer scenario of the lesson, never general trivia that can be searched without taking the course.
- Use a concrete scenario or a concrete code or configuration example in every question.
- Write the question at the Bloom type and difficulty given in the prompt for the group: Advanced Application (difficulty 4, old lesson), Debug & Error Analysis (6, old lesson), Optimization & Security (8, old lesson), Mechanical Understanding (5, new lesson), Basic Application (7, new lesson), Basic Analysis (9, new lesson), Enterprise Application (6, exit quiz), Debug & Code Fixes (10, exit quiz), Creation & Optimization (11, exit quiz).
- Every wrong option reflects a real developer error or a common syntax or logic misconception. The 4 options have comparable length (longest at most 1.5 times the shortest) and the same structure.
- Forbidden options: "Tất cả đều đúng", "Tất cả đều sai", "Cả A và B đều đúng", "Không đáp án nào đúng", "Cả 3 đáp án trên đều sai", "All of the above are correct", "All of the above are incorrect", "None of the above".
- Give no hints: do not repeat a distinctive keyword of the question only in the correct option, and avoid grammar clues.
- State the question, options and explanations as standalone domain knowledge, without any of these referral phrases.
- Referral phrases: "in the slide", "on slide", "lecture slide", "slide mentions", "in the lecture", "according to the lecture", "according to the video", "in the video", "from the instructor", "instructor said", "According to Section N", "in the scenario", "trong bài đọc", "theo bài giảng", "Mục N", "dựa vào đoạn văn trên".
- Each explanation says why the option is right or which misconception makes it wrong. Never cite option letters or positions ("phương án B"): the engine reorders the options after generation. Describe an option by its content.
- Put the correct answer in answer_1 with isCorrect 1; the engine rebalances the position so that no position holds more than 40% of the 45 answers.
- Use only knowledge inside the allowed scope given in the prompt. Never use a concept of the forbidden scope.
- Wrap multi-line code in a fenced block with the language tag of the tech stack (for example python or javascript), and wrap inline identifiers and keywords in single backticks. Indentation follows the per-language rule of the code-style block (2 spaces for JavaScript, TypeScript, HTML, CSS, JSON, YAML; 4 spaces for the other languages), never tabs. Keep multi-line code multi-line.
- Output a raw JSON array of the 13 keys STT, question_content, answer_1, explanation_answer_1, answer_2, explanation_answer_2, answer_3, explanation_answer_3, answer_4, explanation_answer_4, isCorrect, difficulty, category. No markdown wrapper.
- Banned words: {{BANNED_WORDS}}. Banned fluff: {{BANNED_PHRASES}}.
- Technical claims are exact and checkable: name the error the runtime actually raises and the output it actually prints; never write vague effects such as "chương trình bị treo", "cạn tài nguyên" or "sập" unless the code really runs forever. Quadratic growth is "tăng theo bình phương", never "cấp số nhân" or "hàm mũ". A single line is not automatically constant time when a built-in call or a slice walks the data; say so. When a claim holds only under a condition (sorted input, worst case, all items valid), state the condition. Numbers shown as expected output must be the numbers the code really produces.
- "Enterprise Application" means applying the concept to a realistic task, not a business setting: use everyday situations that fit the session topic, and never name a company, a bank, a brand or a business sector unless the prompt gives a business domain.
<!-- PIPELINE-RULES:END -->

## 3. Content & Question Allocation (45 Questions)

The matrix below lives in code as `ENTRANCE_PLAN` and `EXIT_PLAN` (`core/harness/quiz_rules.py`); the gate `quiz_session` checks it on the `difficulty` and `category` columns.

### 3.1. Entrance Quiz

Evaluates previous lesson knowledge retention (2/3 ratio) combined with new lesson warm-up (1/3 ratio) to control self-study discipline.

- **30 Old Lesson Questions** (category `BÀI CŨ`):
  - `STT 1-12 (12 questions)`: Advanced Application | difficulty: `4`.
  - `STT 13-21 (9 questions)`: Debug & Error Analysis | difficulty: `6`.
  - `STT 22-30 (9 questions)`: Optimization & Security | difficulty: `8`.
- **15 New Lesson Questions** (category `BÀI MỚI`):
  - `STT 31-36 (6 questions)`: Mechanical Understanding | difficulty: `5`.
  - `STT 37-42 (6 questions)`: Basic Application | difficulty: `7`.
  - `STT 43-45 (3 questions)`: Basic Analysis | difficulty: `9`.

The first theory session of a course has no previous lesson, so it has NO entrance quiz: only the exit quiz is generated, and a stale entrance file is removed (`needs_entrance_quiz` in `cli/commands/workflow_cmd.py`). Project, hackathon, practice and exam sessions are not counted as theory sessions when looking for the "previous lesson".

### 3.2. Exit Quiz

Measures immediate in-class knowledge absorption and application for the new lesson (category `BÀI MỚI`).

- **45 New Lesson Questions**:
  - `STT 1-18 (18 questions)`: Enterprise Application | difficulty: `6`.
  - `STT 19-33 (15 questions)`: Debug & Code Fixes | difficulty: `10`.
  - `STT 34-45 (12 questions)`: Creation & Optimization | difficulty: `11`.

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

Each session writes, in its `Quizz session` folder, one md and one xlsx per set (`dau_gio` for entrance, `cuoi_gio` for exit); the gate `quiz_session` reads both.

1. xlsx: sheet `Quiz Bank`, one question per row, 13 columns in this exact order: `STT`, `question_content`, `answer_1`, `explanation_answer_1`, `answer_2`, `explanation_answer_2`, `answer_3`, `explanation_answer_3`, `answer_4`, `explanation_answer_4`, `isCorrect`, `difficulty`, `category`. `isCorrect` holds the position of the correct answer from 1 to 4 (1 is A). `category` is `BÀI CŨ` or `BÀI MỚI`.
2. md (`quizz_dau_gio.md`, `quizz_cuoi_gio.md`): title line, then groups `## Nhóm: <category> - <Bloom type> (độ khó N)`, each question as `### Câu N`, the question, the options `A.` to `D.`, `**Đáp án đúng:** X`, and the explanation of each option as `- A: ...` to `- D: ...`, questions separated by `---`.
3. The md and the xlsx are written from the same list after the options are rebalanced, so they agree on the correct answer.

## 5. Generation and review flow (in `core/quiz_engine.py`)

- Questions are generated in batches of 3. Each batch is checked with the same rules as the gate (referral phrases, forbidden options, banned words, code style, forbidden scope); the specific errors are fed back to the model for the next attempt.
- After 3 failed attempts the last batch is NOT accepted silently: its questions carry `needs_review`, and `export_quiz_to_excel` writes a `<xlsx name>.needs_review.json` file next to the xlsx. The gate `quiz_session` reports it as a warning and the instructor must review that set by hand.
- After all batches, `balance_session_answers` spreads the correct answers over A to D (each explanation moves with its option).

## 6. Verification before delivery

Run `python -m core.harness verify <Quizz session folder> --kind quiz_session` (exit 0 required). The gate checks the count of 45, the headers, md and xlsx agreement, referral phrases, forbidden options, answer position share (error above 40%) and the difficulty and category matrix.
