---
name: quiz_generator
description: Generate multiple-choice quiz banks for e-learning: the 5-question lesson quiz (code courses: SYNTAX, EXECUTION_FLOW, CODE_TRACE, COMPARISON, TRAP_PREDICTION; non-code courses: CONCEPT, PROCESS_FLOW, SPEC_OR_DIAGRAM_TRACE, COMPARISON, ANTI_PATTERN_DETECTION) and the shared question schema, following Rikkei quiz principles. Use for any request to write lesson quiz questions (folder lesson_quiz/). Session-level 45-question banks use quizz_session. Target output language is 100% Accented Vietnamese.
---

# E-learning Quiz Design Skill - Rikkei Education Standards

This skill guides the design of the 5-question lesson quiz (folder `lesson_quiz/`). The rules the model must obey are in section 1 (the PIPELINE-RULES block, loaded into the quiz prompt by `core/prompts.py`). Sections 2 to 6 are the procedure for the operator: matrix, schema, file format and verification. Session-level banks (45 questions) follow `quizz_session`.

---

## 1. Rules for the model (loaded into the prompt)

<!-- PIPELINE-RULES:BEGIN -->
- Write every text field in 100% accented Vietnamese. Code identifiers stay English (follow the code-style block of the prompt).
- Output EXACTLY 5 questions, in the STT order and with the question_type of the matrix given in the prompt (one label set per deck, never mixed). Each question tests EXACTLY 1 concept or skill.
- Frame every stem as a concrete scenario or a short code case. A dry definition question ("X là gì?") is forbidden.
- Make every wrong option a real student misconception (a near-synonym principle, a wrong value, a wrong step, a common syntax or logic error), never an absurd option anyone can rule out. The 4 options have the same grammatical structure and comparable length: each at most 110 characters, longest at most 1.5 times the shortest.
- Keep the stem short: at most 220 characters of text (fenced code and tables not counted), one situation and one question. Never start the stem with "Câu N:" (the file already numbers the questions).
- The correct option must not stand out by length: write the wrong options as long as or longer than the correct one. At most 1 of the 5 questions may have the correct option as the single longest option.
- Name no company, brand or real application in a stem or an option: use everyday wording such as "ứng dụng đặt đồ ăn" or "phần mềm bán hàng quán cà phê" unless the prompt gives a business domain. Names of tools or standards taught in the lesson (a design tool, a plugin, a standard) are knowledge and stay.
- Forbidden options: "Tất cả đều đúng", "Tất cả đều sai", "Cả A và B đều đúng", "Không đáp án nào đúng", "Cả 3 đáp án trên đều sai", "All of the above", "None of the above".
- No clues: do not repeat a distinctive keyword of the stem only in the correct option, and avoid grammar clues.
- A student who studied the lesson answers each question in 30 seconds or less: short stem, no extra story.
- The quiz is done at level AI-0: build questions on the code, data and values given in the stem itself, not on general facts that an AI or a search answers without the lesson.
- State the question, options, explanation and instant_feedback as standalone domain knowledge, without any of these referral phrases.
- Referral phrases: "in the slide", "on slide", "lecture slide", "slide mentions", "in the lecture", "according to the lecture", "according to the video", "in the video", "from the instructor", "instructor said", "According to Section N", "in the scenario", "trong bài đọc", "theo bài giảng", "Mục N", "dựa vào đoạn văn trên".
- instant_feedback is 1 or 2 sentences that start with "Chưa chính xác!" and name the concept to review and the most likely misconception behind the wrong pick. Never point to a section ("Mục 2.1"), a reading ("bài đọc"), a lesson, a slide or a video.
- explanation and instant_feedback never cite option letters or positions (no "phương án B"): the system reorders the options after generation. Describe an option by its content.
- Do not try to balance the position of the correct option. Keep `correct_option_index` consistent with `options`; the system rebalances so that no position holds more than 40% of the answers.
- time_limit_sec is 30 for every question.
- Wrap multi-line code in a fenced block with the language tag of the tech stack, and wrap inline identifiers, keywords and tokens in single backticks. Indentation follows the per-language rule of the code-style block (2 spaces for JavaScript, TypeScript, HTML, CSS, JSON, YAML; 4 spaces for the other languages), never tabs.
- Every code snippet, query, status code and output in a question must be real: the correct option matches the real result and each wrong option produces a different real result.
- Adapt to the tech_stack of the course. Never hardcode a specific technology, subject or business name.
- Stay inside what this lesson has taught: no syntax, method or concept of a later lesson in the stem, the options or the explanation.
- Put every piece of code (statement, identifier, operator, HTML tag) in backticks or a fenced block. The exporter turns them into HTML for the LMS; code outside backticks is shown as broken text.
- Banned words: {{BANNED_WORDS}}. Banned fluff: {{BANNED_PHRASES}}.
- Technical claims are exact and checkable: name the error the runtime actually raises and the output it actually prints; never write vague effects such as "chương trình bị treo", "cạn tài nguyên" or "sập" unless the code really runs forever. Quadratic growth is "tăng theo bình phương", never "cấp số nhân" or "hàm mũ". A single line is not automatically constant time when a built-in call or a slice walks the data; say so. When a claim holds only under a condition (sorted input, worst case, all items valid), state the condition. Numbers shown as expected output must be the numbers the code really produces.
<!-- PIPELINE-RULES:END -->

---

## 2. Lesson Quiz Standard - 5 Questions Matrix

Every theoretical lesson quiz deck contains EXACTLY 5 questions in this STT order:

| STT | question_type | Pedagogical goal | Example (domain-agnostic) |
| :-: | :--- | :--- | :--- |
| 1 | `SYNTAX` | Recognise the required components and the standard syntax of the language or technology. | "Đâu là cú pháp khởi tạo đúng của [Công nghệ X]?" |
| 2 | `EXECUTION_FLOW` | Understand how the code or process runs. | "Trong cấu trúc X, khối lệnh Y được thực thi mấy lần nếu điều kiện Z?" |
| 3 | `CODE_TRACE` | Read basic code, trace variables and find the output. | "Cho đoạn code `int i=0; while(i<3){ i++; }`. Giá trị của `i` sau khi kết thúc là bao nhiêu?" |
| 4 | `COMPARISON` | Avoid confusing similar structures, commands or uses. | "Điểm khác biệt lớn nhất giữa A và B khi giải quyết bài toán Y là gì?" |
| 5 | `TRAP_PREDICTION` | Check attention to detail: subtle logic or syntax errors, infinite loops, variables that never change. | "Chuyện gì xảy ra nếu các biến trong điều kiện vòng lặp không đổi giá trị trong thân vòng lặp?" |

Non-code subjects (theory, process, modeling, design) use the second label set below, in the same STT order. The harness gate `quiz_lesson` accepts exactly one of the two sets per deck, in order (`LESSON_TAGS_CODE` and `LESSON_TAGS_NON_CODE` in `core/harness/quiz_rules.py`):

| STT | Code course | Non-code course | Non-code goal |
| :-: | :--- | :--- | :--- |
| 1 | `SYNTAX` | `CONCEPT` | Recognise the concept, the standard term or the required parts of a document, diagram or design. |
| 2 | `EXECUTION_FLOW` | `PROCESS_FLOW` | Understand how the process runs: the order of steps and how the parts cooperate. |
| 3 | `CODE_TRACE` | `SPEC_OR_DIAGRAM_TRACE` | Read a short spec, diagram, sketch or parameter table and infer the correct result. |
| 4 | `COMPARISON` | `COMPARISON` | Tell apart two similar concepts, techniques or ways of working. |
| 5 | `TRAP_PREDICTION` | `ANTI_PATTERN_DETECTION` | Spot a common mistake in a design, spec or process and choose the right fix. |

A non-code deck never asks the student to trace or compute programming code.

### 2.1. Required JSON fields for each question

1. `stt`: integer 1 to 5.
2. `question_type`: the label of this STT in the set of the course (code or non-code).
3. `question`: scenario-based stem of at most 220 characters of text, Markdown code fences and backticks allowed; no "Câu N:" prefix.
4. `options`: list of 4 homogeneous strings, without the "A." prefix (the writers add the letters).
5. `correct_option_index`: integer 0, 1, 2 or 3.
6. `explanation`: why the correct option is right.
7. `instant_feedback`: the concept to review and the misconception behind a wrong pick (see section 1). Example: *"Chưa chính xác! Hãy ôn lại sự khác nhau giữa `const` và `let`: `const` không cho gán lại giá trị, nhiều người nhầm rằng nó làm đối tượng bất biến."*
8. `time_limit_sec`: integer `30`, the same value everywhere.

---

## 3. File format of the delivered quiz

The pipeline (`core/artifact_writer.py`, `core/quiz_excel.py`) writes three files in the `lesson_quiz/` folder of each lesson. The harness gate `quiz_lesson` reads the md and the xlsx.

1. `quiz.json`: the list of question objects of section 2.1 (the only file that carries `time_limit_sec`).
2. `quiz.md`: one `#` title line that ends with the lesson title (written by `core/quiz_excel.py`), then for each question, separated by `---`:
   - heading `### Câu N (TAG)` where TAG is the question_type of the deck's label set;
   - the stem, a blank line, then the 4 options on separate lines `A. ...`, `B. ...`, `C. ...`, `D. ...`;
   - `**Đáp án đúng:** X` (X from A to D);
   - `**Giải thích:** ...`;
   - `**Phản hồi khi chọn sai:** ...` (the `instant_feedback`).
3. `lesson_quiz_sNN_lNN.xlsx` (for example `lesson_quiz_s01_l01.xlsx`): the LMS lesson import template (`quiz_import_template.xlsx`), a single sheet `Template Import Quiz`, 16 columns in this exact order: `question_content`, `type`, `points`, `answer_1` to `answer_6`, `right_1` to `right_6`, `isCorrect`. One question per row; `type` is `SINGLE_CHOICE` and `points` is 1, or 20 when the course scores the lesson quiz out of 100 (5 questions x 20; the same value for all five) (the template also knows `MULTIPLE_CHOICE`, `TEXT`, `FILL_BLANK`, `MATCHING` and `REORDER`, which the lesson quiz does not use); `answer_5`, `answer_6` and `right_1` to `right_6` stay empty; `isCorrect` holds the position of the correct option from 1 to 4 as text (1 is A, 4 is D). The workbook is built fresh by `core/quiz_excel.py`; never open the LMS template with a spreadsheet library and save it again, because that breaks the template note and the web importer then fails with `Cannot read properties of undefined (reading 'comments')`.

**Code in the xlsx is HTML.** The LMS renders each cell as HTML and Excel has no Markdown. `quiz.json` and `quiz.md` keep backticks and fences; `core/quiz_excel.py` converts them (`core/lms_html.py`) to `<code>` and `<pre><code class="language-...">`, escaping `<`, `>`, `&`. Never paste question text into the xlsx by hand. The gate rejects an xlsx cell that still holds a backtick.

The md and the xlsx must agree on the correct answer of every question.

**When you write the quiz by hand** (no pipeline): write only `quiz.json`, then run `python -m core.harness export-quiz "<...>/lesson_quiz/quiz.json" --balance`. It writes the md and the xlsx, spreads the correct answers over A to D, and names every incomplete question.

---

## 4. Code styling in questions

The code-style block of the prompt (`core/code_style.py`) is the source for identifiers, fence tags and indentation. In short:

- Variable, function, class and attribute names are English; `snake_case` for Python and databases, `camelCase` or `PascalCase` for JavaScript, TypeScript and Java.
- Indentation follows the language: 2 spaces for JavaScript, TypeScript, HTML, CSS, JSON and YAML, 4 spaces for the others. No tabs.
- Multi-line code stays multi-line (explicit line breaks) inside a fence tagged with the language of the tech stack; never flatten it into one line.

---

## 5. Answer balance

The model does not balance positions. After generation, `core/quiz_engine.py` reorders the options so that the correct answer is spread over A to D (no position above 40%, no fixed pattern such as A, B, C, D, A) and keeps `correct_option_index` consistent. The gate reports a warning when a lesson quiz still breaks this.

---

## 6. Verification before delivery (mandatory for questions about code or results)

1. RUN every code snippet, query, status code and output mentioned in a question. Never compute the answer by hand.
2. Check that each question tests one concept and can be answered in 30 seconds.
3. Check that the question, options, explanation and `instant_feedback` read as standalone domain knowledge with no pointer to other material.
4. Check that a student cannot guess: stems at most 220 characters, options at most 110 characters and within 1.5x of each other, and no more than 1 of the 5 questions with the correct option as the single longest.
5. Run the verification gate before reporting done: `python -m core.harness verify <quiz folder or file> --kind quiz_lesson` (use `--kind quiz_session` for session quizzes; exit 0 required; exit 2 means a tool was missing, so name it). The gate checks the label set and order, the "Câu N:" prefix, the template columns, the length rules and the length bias.

## Đặt tên bằng tiếng Anh (chốt 2026-12-23)

Biến, hàm, lớp, khóa JSON, tên tệp và tên thư mục đều là tiếng Anh có nghĩa, không dùng tiếng Việt kể cả không dấu (`totalPrice`, `exercise_brief.md`, `reading/`). Chữ hiển thị cho sinh viên vẫn là tiếng Việt có dấu. Bảng tên thư mục và tệp: `docs/ks26/KS26_AI_FIRST.md` mục 8; khi mục khác của skill này nêu tên tiếng Việt thì dùng tên trong bảng.
