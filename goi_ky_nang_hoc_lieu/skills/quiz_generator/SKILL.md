---
name: quiz_generator
description: Generate multiple-choice quiz banks for e-learning: the 5-question lesson quiz (SYNTAX, EXECUTION_FLOW, CODE_TRACE, COMPARISON, TRAP_PREDICTION) and the shared question schema, following Rikkei quiz principles. Use for any request to write lesson quiz questions (Quizz lesson). Session-level 45-question banks use quizz_session. Target output language is 100% Accented Vietnamese.
---

# E-learning Quiz Design Skill - Rikkei Education Standards

This skill guides the design of the 5-question lesson quiz (`Quizz lesson`). The rules the model must obey are in section 1 (the PIPELINE-RULES block, loaded into the quiz prompt by `core/prompts.py`). Sections 2 to 6 are the procedure for the operator: matrix, schema, file format and verification. Session-level banks (45 questions) follow `quizz_session`.

---

## 1. Rules for the model (loaded into the prompt)

<!-- PIPELINE-RULES:BEGIN -->
- Write every text field in 100% accented Vietnamese. Code identifiers stay English (follow the code-style block of the prompt).
- Output EXACTLY 5 questions, in the STT order and with the question_type of the matrix given in the prompt. Each question tests EXACTLY 1 concept or skill.
- Frame every stem as a concrete scenario or a short code case. A dry definition question ("X là gì?") is forbidden.
- Make every wrong option a real student misconception or a common syntax or logic error. The 4 options have comparable length (longest at most 1.5 times the shortest) and the same grammatical structure.
- Forbidden options: "Tất cả đều đúng", "Tất cả đều sai", "Cả A và B đều đúng", "Không đáp án nào đúng", "Cả 3 đáp án trên đều sai", "All of the above", "None of the above".
- No clues: do not repeat a distinctive keyword of the stem only in the correct option, and avoid grammar clues.
- A student who studied the lesson answers each question in 30 seconds or less: short stem, no extra story.
- State the question, options, explanation and instant_feedback as standalone domain knowledge, without any of these referral phrases.
- Referral phrases: "in the slide", "on slide", "lecture slide", "slide mentions", "in the lecture", "according to the lecture", "according to the video", "in the video", "from the instructor", "instructor said", "According to Section N", "in the scenario", "trong bài đọc", "theo bài giảng", "Mục N", "dựa vào đoạn văn trên".
- instant_feedback is 1 or 2 sentences that start with "Chưa chính xác!" and name the concept to review and the most likely misconception behind the wrong pick. Never point to a section ("Mục 2.1"), a reading ("bài đọc"), a lesson, a slide or a video.
- explanation and instant_feedback never cite option letters or positions (no "phương án B"): the system reorders the options after generation. Describe an option by its content.
- Do not try to balance the position of the correct option. Keep `correct_option_index` consistent with `options`; the system rebalances so that no position holds more than 40% of the answers.
- time_limit_sec is 30 for every question.
- Wrap multi-line code in a fenced block with the language tag of the tech stack, and wrap inline identifiers, keywords and tokens in single backticks. Indentation follows the per-language rule of the code-style block (2 spaces for JavaScript, TypeScript, HTML, CSS, JSON, YAML; 4 spaces for the other languages), never tabs.
- Every code snippet, query, status code and output in a question must be real: the correct option matches the real result and each wrong option produces a different real result.
- Adapt to the tech_stack of the course. Never hardcode a specific technology, subject or business name.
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

Non-code subjects relabel STT 1-5 (CONCEPT, PROCESS_FLOW, SPEC_OR_DIAGRAM_TRACE, COMPARISON, ANTI_PATTERN_DETECTION) in the prompt; the harness gate `quiz_lesson` accepts only the five labels above.

### 2.1. Required JSON fields for each question

1. `stt`: integer 1 to 5.
2. `question_type`: one of the five labels above.
3. `question`: scenario-based stem, Markdown code fences and backticks allowed.
4. `options`: list of 4 homogeneous strings, without the "A." prefix (the writers add the letters).
5. `correct_option_index`: integer 0, 1, 2 or 3.
6. `explanation`: why the correct option is right.
7. `instant_feedback`: the concept to review and the misconception behind a wrong pick (see section 1). Example: *"Chưa chính xác! Hãy ôn lại sự khác nhau giữa `const` và `let`: `const` không cho gán lại giá trị, nhiều người nhầm rằng nó làm đối tượng bất biến."*
8. `time_limit_sec`: integer `30`, the same value everywhere.

---

## 3. File format of the delivered quiz

The pipeline (`core/artifact_writer.py`, `core/quiz_excel.py`) writes three files in the `Quizz lesson` folder of each lesson. The harness gate `quiz_lesson` reads the md and the xlsx.

1. `quiz.json`: the list of question objects of section 2.1 (the only file that carries `time_limit_sec`).
2. `quiz.md`: title `# Quizz lesson: <lesson title>`, then for each question, separated by `---`:
   - heading `### Câu N (TAG)` where TAG is the question_type;
   - the stem, a blank line, then the 4 options on separate lines `A. ...`, `B. ...`, `C. ...`, `D. ...`;
   - `**Đáp án đúng:** X` (X from A to D);
   - `**Giải thích:** ...`;
   - `**Phản hồi khi chọn sai:** ...` (the `instant_feedback`).
3. `Quizz_<session>_<lesson>.xlsx`: sheet `Template Import Quiz`, 16 columns in this exact order: `question_content`, `type`, `points`, `answer_1` to `answer_6`, `right_1` to `right_6`, `isCorrect`. One question per row; `type` is `SINGLE_CHOICE` (`points` 1); `answer_5`, `answer_6` and `right_1` to `right_6` stay empty; `isCorrect` holds the position of the correct option from 1 to 4 (1 is A, 4 is D).

The md and the xlsx must agree on the correct answer of every question.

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
4. Run the verification gate before reporting done: `python -m core.harness verify <quiz folder or file> --kind quiz_lesson` (use `--kind quiz_session` for session quizzes; exit 0 required; exit 2 means a tool was missing, so name it).
