---
name: reading_questions_generator
description: Generate exactly 3 practical scenario questions (3 difficulty levels — Thông hiểu/Vận dụng/Phân tích) anchored on reading.html code snippets to verify actual reading comprehension, exported as Markdown (reading_questions.md) inside the 'Câu hỏi bài đọc' folder. Target output language is 100% Accented Vietnamese.
---

# Multi-Case Practical Reading Check Generator Skill — Rikkei Education Standards

The block between the `PIPELINE-RULES` markers is the rule set the pipeline loads into the reading-questions prompt (`templates/prompts/reading_questions_system.j2`). Everything outside it is the explanation and procedure for a human operator. The pipeline writes the Markdown file from the JSON the model returns (`format_reading_questions_to_markdown`), so the model never writes the file format itself.

<!-- PIPELINE-RULES:BEGIN -->
- Write exactly 3 questions, no more, no fewer. Each has `question` and `explanation`. Question 1 asks what a real excerpt does (comprehension). Question 2 changes exactly ONE concrete value of the SAME excerpt and asks for the new result (application). Question 3 uses a boundary value or a common mistake on the SAME excerpt and asks what goes wrong and how to fix it (analysis).
- Anchor every question on code, a command, a table row, a process step or a figure that appears verbatim in the reading. Quote it inside the question (inline code or a short fenced block). Never invent a scenario, a variable name or code that is not in the reading.
- No shared code section before the questions: each question carries its own excerpt. Questions 2 and 3 reuse the excerpt of question 1.
- Never print the level names (Thông hiểu, Vận dụng, Phân tích) or any label such as "(Mức ...)" or "(Xung hướng ...)". A question starts directly with its real content and asks one thing only.
- No abstract essay questions ("Explain why loops are used"). The student must answer from what the reading shows.
- `explanation`: 2-4 short lines, each starting with "- " and ending with a period, giving the mechanism, the computed result and, for question 3, the fix.
- Accented Vietnamese for all text. No emoji, no ALL CAPS, no square-bracket tags. Banned words: {{BANNED_WORDS}}.
- Use only concepts from the allowed knowledge scope; a term of the forbidden scope must not appear.
- Tooling and process subjects (CLI, Git, Docker, Agile, design): quote the command with its parameters, the configuration option, the repository or file state, the process step or the table row, and apply the same three-question shape. Non-code subjects quote a step, a rule or a specification, never code.
<!-- PIPELINE-RULES:END -->

This document defines the technical standards for the **`reading_questions_generator`** skill, responsible for generating practical multi-case reading comprehension check questions anchored directly on code snippets and scenario data from `reading.html`.

---

## 0. PEDAGOGICAL OBJECTIVE & MULTI-CASE CODE TRACING MANDATE

1. **Primary Evaluation Objective**:
   - The Reading Comprehension Question Suite (`reading_questions.md`) is specifically designed to **verify that students have ACTUALLY READ, TRACED, and DEEPLY UNDERSTOOD the lesson article (`reading.html`)**.
   - Questions MUST NOT be long, text-heavy, or abstract theoretical essays. Questions MUST be **practical, concise, and structured around multi-case execution tracing**.

2. **Zero Fabrication — Anchor on the REAL `reading.html`, Not a Blueprint**:
   - Every question MUST be built from code/data that is **verbatim, actually present in the
     lesson's finished `reading.html`** (extracted programmatically from the real sandbox code
     blocks and section text — NOT from an intermediate content blueprint, which may drift in
     domain/scenario from the finished article).
   - ABSOLUTELY FORBIDDEN to invent a new business scenario or new code that does not literally
     appear in the article. If the question set's scenario does not match the article a student is
     looking at, the entire assessment is broken — the student cannot answer by having read it.
   - There is **NO separate upfront "code snippet" section**. Each question is self-contained: it
     quotes its own relevant real code excerpt directly inside the question text (inline `code`
     span or short fenced block), then asks about it directly.

3. **Exactly 3 Questions, 3 Difficulty Levels (Quy tắc 3 Câu — 3 Mức Độ) — internal design guidance only**:
   - **Question 1 — Mức Thông hiểu (Comprehension)**: Quote a real code excerpt from the article and ask directly what it does / its core mechanism. (e.g. *"Trong đoạn code sau: `for i in items:` dòng lệnh này có chức năng gì?"*)
   - **Question 2 — Mức Vận dụng (Application)**: Change ONE concrete value in that SAME real code ➔ Student predicts the new result. (e.g. *"Nếu đổi giá trị của `a` từ 3 thành 4 thì kết quả in ra là gì?"*)
   - **Question 3 — Mức Phân tích (Analysis)**: A boundary/invalid input or common mistake on that SAME real code ➔ Student pinpoints the logic flaw/error and states the fix.
   - **These 3 level names are an internal authoring guide ONLY — they must NEVER appear as visible
     labels/prefixes in the question text itself** (see Section 2 of this document, "FORBIDDEN
     META-LABELS", for the exact wording ban). Exactly 3 questions total — never 4 or more.

4. **FORBIDDEN META-LABELS**:
   - ABSOLUTELY FORBIDDEN to prefix any question with case-naming jargon such as
     `(Xung hướng - Tính toán kết quả với dữ liệu X)`, `(Nghịch hướng - Suy luận dữ liệu đầu vào từ
     kết quả Z)`, `(Forward Tracing ...)`, `(Reverse Deduction ...)`, or any similar meta-label.
   - Questions MUST read as plain, direct, straight-to-the-point comprehension checks with no
     artificial framing — the question text itself starts directly with the real content/code.

5. **Domain-Agnostic Contract (Cấm Hardcode theo Môn)**:
   - **Executable Programming (Python, JS, Java, C++, SQL...)**: Trace variables, branching execution paths, boundary values, and console outputs.
   - **Tooling & Process (Git, Docker, VS Code, Agile...)**: Trace CLI command parameters, file config options, repository states, and terminal error outputs.

---

## 1. QUESTION MATRIX & SPECIFICATIONS

| # | Difficulty Level | Pedagogical Objective | Expected Answer Format |
| :-: | :--- | :--- | :--- |
| **1** | **Thông hiểu (Comprehension)** | Test understanding of what a real code excerpt does / its core mechanism. | Explanation of the mechanism, anchored on the real code. |
| **2** | **Vận dụng (Application)** | Test ability to predict execution outcome after changing one concrete value. | Branch/flow decision + new predicted output value. |
| **3** | **Phân tích (Analysis)** | Test detection of boundary errors, common mistakes, or invalid inputs. | Root cause analysis + corrected code/input logic. |

---

## 2. OUTPUT FORMAT STANDARDS (`reading_questions.md`)

The reading comprehension questions MUST be formatted as a clean Markdown document saved at
`Câu hỏi bài đọc/reading_questions.md`. There is **NO shared upfront "code snippet" section** —
each question embeds its own real code excerpt directly, and question titles carry **NO meta-label
prefix** (plain "Câu N:" only, followed directly by the real question content):

```markdown
# Bộ câu hỏi kiểm tra bài đọc (Reading Comprehension Questions)

### Câu 1: Trong đoạn code sau trích từ bài đọc: `for i in items:` — dòng lệnh này có chức năng gì?
> **Gợi ý trả lời & Định hướng đáp án:**
> - [Giải thích cơ chế của dòng lệnh, bám sát đúng code thật đã trích...]

---

### Câu 2: Vẫn với đoạn code trên, nếu đổi giá trị của `a` từ 3 thành 4 thì kết quả in ra là gì?
> **Gợi ý trả lời & Định hướng đáp án:**
> - [Phân tích sự thay đổi và kết quả mới, dựa trên code thật...]

---

### Câu 3: Nếu truyền vào giá trị biên/không hợp lệ cho đoạn code trên, hiện tượng gì xảy ra và cách sửa là gì?
> **Gợi ý trả lời & Định hướng đáp án:**
> - [Phân tích nguyên nhân lỗi / Unreachable code...]
> - [Giải pháp khắc phục đúng quy chuẩn...]
```

---

## 3. WORKED EXEMPLARS (FEW-SHOT)

The two exemplars below are the **only** place in this document showing a complete
input ➔ output pair. Follow their SHAPE exactly; ignore their subject matter.

> **Two exemplars in two different stacks, on purpose.** A single-stack exemplar makes the
> model anchor on that stack's idioms and quietly reshape questions for unrelated subjects.
> Whatever the lesson's `tech_stack` is, the output must mirror the STRUCTURE below, never
> the language.

### 3.1 Exemplar A — executable programming stack

**Input — real excerpt actually present in `reading.html`:**

```python
booked_hours = 3
if booked_hours > 2:
    parking_fee = 20000
else:
    parking_fee = 10000
print(parking_fee)
```

**Correct output:**

```markdown
# Bộ câu hỏi kiểm tra bài đọc (Reading Comprehension Questions)

### Câu 1: Trong đoạn code sau trích từ bài đọc: `if booked_hours > 2:` — điều kiện này quyết định điều gì trong cách tính phí giữ xe?
> **Gợi ý trả lời & Định hướng đáp án:**
> - Điều kiện so sánh số giờ đã đặt với mốc 2 giờ để chọn một trong hai mức phí.
> - Với `booked_hours = 3`, điều kiện đúng nên nhánh đầu tiên chạy, `parking_fee` nhận giá trị 20000.

---

### Câu 2: Vẫn với đoạn code trên, nếu đổi `booked_hours` từ 3 thành 2 thì chương trình in ra bao nhiêu?
> **Gợi ý trả lời & Định hướng đáp án:**
> - `2 > 2` là sai, nên chương trình rẽ sang nhánh `else`.
> - Kết quả in ra là 10000.

---

### Câu 3: Nếu `booked_hours` nhận giá trị âm, đoạn code trên xử lý ra sao và cần sửa thế nào?
> **Gợi ý trả lời & Định hướng đáp án:**
> - Code vẫn chạy và rơi vào nhánh `else`, tính phí 10000 cho một số giờ vô nghĩa — sai về nghiệp vụ chứ không báo lỗi.
> - Cần kiểm tra `booked_hours` không âm trước khi tính phí, hoặc dừng lại và báo dữ liệu không hợp lệ.
```

### 3.2 Exemplar B — tooling / process stack (same shape, no code execution)

**Input — real excerpt actually present in `reading.html`:**

```bash
git commit -m "thêm màn hình đặt phòng"
```

**Correct output (question titles only, hint blocks follow the same format as above):**

```markdown
### Câu 1: Trong câu lệnh sau trích từ bài đọc: `git commit -m "thêm màn hình đặt phòng"` — tham số `-m` có tác dụng gì?

### Câu 2: Vẫn với câu lệnh trên, nếu bỏ hẳn phần `-m "..."` thì Git sẽ phản ứng thế nào?

### Câu 3: Nếu chạy câu lệnh trên khi chưa có tệp nào được đưa vào vùng staging, Git báo gì và cần làm gì trước đó?
```

### 3.3 What these exemplars demonstrate

| Rule | How the exemplars satisfy it |
| :-- | :-- |
| Zero fabrication | Every question quotes the excerpt verbatim; no new scenario invented. |
| Exactly 3 questions | Three `### Câu N:` headings, never four. |
| No meta-labels | Titles start with the real content — no `(Xung hướng - ...)` prefixes, and the level names Thông hiểu/Vận dụng/Phân tích appear nowhere in the output. |
| Same code across all 3 | Q2 and Q3 say "Vẫn với đoạn code trên" instead of introducing new code. |
| Progressive difficulty | Q1 explains the mechanism ➔ Q2 changes one value ➔ Q3 probes a boundary and asks for the fix. |
| Domain-agnostic | Exemplar B carries the identical structure with no executable code at all. |

---

## 3A. VERIFICATION GATE (operator procedure)

The acceptance authority is the harness gate `reading_questions` (`core/harness/gates/reading_questions.py`, rules in `core/harness/reading_questions_rules.py`). The pipeline calls the same rules inside its generate-check-retry loop (up to 3 attempts, all concrete errors returned to the model). To check a lesson by hand:

```text
python -m core.harness verify "<Lesson folder>/Câu hỏi bài đọc/reading_questions.md"
```

The gate needs the lesson's reading in `Bài đọc/`: `reading.md` when it exists (it is the copy uploaded to the LMS, so quotes must match it), otherwise `reading.html` (the old unaccented folder names `Bai doc` and `Cau hoi bai doc` are also found). The generator reads the same file. It reports an error when:

- the file title is not `# Bộ câu hỏi kiểm tra bài đọc (...)`, or there are not exactly 3 headings `### Câu 1:` to `### Câu 3:`;
- a question has no `> **Gợi ý trả lời & Định hướng đáp án:**` block, or the hint does not have 2-4 lines starting with `- ` and ending with a period;
- a question carries a level label such as "(Mức ...)" or "(Xung hướng ...)";
- a question quotes no code, command or data line from the reading; question 1 must quote text that occurs in that reading (compared after removing all whitespace and unifying quote marks, so indentation and line wrapping do not matter), and questions 2 and 3 need at least one quoted fragment that does occur there;
- a `reading_questions.json` from the old flow sits beside the file and asks questions that are not in `reading_questions.md` (the `.md` is the only source; the pipeline no longer writes the json and removes it when it writes new questions);
- the text has a banned word, an emoji, a `[NOTE]`-style tag or an ALL CAPS run; code uses non-English identifiers (checked with `core/code_style.py`); or a question points to another material (slide, video, lecture, lab, exercise, quiz, an earlier or later lesson).

When the loop ends with errors left, the file is still written and a marker `reading_questions.needs_review.json` is placed beside it; the gate reports it as a warning until the questions are fixed and regenerated.

---

## 4. LESSON FOLDER STRUCTURE LOCATION

The folder names written by the pipeline are ASCII; the gate also accepts the accented names.

```text
Lesson NN - <Ten bai hoc ASCII>/
  Bai doc/              reading.md, reading.html
  Cau hoi bai doc/      reading_questions.md
  Quizz lesson/         quiz.json, quiz.md, Quizz_SessionNN_LessonNN.xlsx
  Video/                SCRIPT.md
```

`reading_questions.md` is the only source of the reading questions; there is no JSON beside it.

---

## 5. Môn thuộc chương trình KS26

Mục này chỉ áp dụng khi đặc tả môn ghi rõ KS26 (tài liệu chuẩn: `docs/ks26/KS26_AI_FIRST.md`, mục 1A và 3.2). Môn không thuộc KS26 giữ nguyên mọi mục trên.

1. **Ngân sách chuẩn bị bài.** Sinh viên trả lời 3 câu ở nhà trong khoảng 3-4 phút, nằm trong ngân sách tự học một buổi tối đa 120 phút. Vì vậy mỗi câu phải trả lời được trong 1-2 câu ngắn: không bài luận, không yêu cầu viết thêm mã ngoài một dòng thay đổi.
2. **Gợi ý đáp án ngắn.** Khối gợi ý của mỗi câu giữ 2-3 gạch đầu dòng, nằm trong khoảng 2-4 dòng mà cổng `reading_questions` cho phép.
3. **Mức AI-0 và chống tra cứu.** Câu hỏi bám mã, con số hoặc dữ liệu chỉ có trong bài đọc, để một câu trả lời chung từ AI không thay được việc đã đọc bài. Cổng đã bắt buộc trích nguyên văn từ `reading.md`; mục này chỉ nhắc chọn đoạn trích mang dữ liệu riêng của bài thay vì đoạn mã quen thuộc.
4. **Không đổi ma trận.** Vẫn đúng 3 câu theo ba mức, nguồn duy nhất là `reading_questions.md`, đối chiếu với `reading.md` khi có.
5. **Thư mục.** Tệp câu hỏi ở `reading_questions/reading_questions.md`, bài đọc ở `reading/`, quiz lesson ở `lesson_quiz/` (thay cây thư mục ở mục 4).

## Đặt tên bằng tiếng Anh (chốt 2026-12-23)

Biến, hàm, lớp, khóa JSON, tên tệp và tên thư mục đều là tiếng Anh có nghĩa, không dùng tiếng Việt kể cả không dấu (`totalPrice`, `exercise_brief.md`, `reading/`). Chữ hiển thị cho sinh viên vẫn là tiếng Việt có dấu. Bảng tên thư mục và tệp: `docs/ks26/KS26_AI_FIRST.md` mục 8; khi mục khác của skill này nêu tên tiếng Việt thì dùng tên trong bảng.
