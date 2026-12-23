---
name: lab_generator
description: Write ONE session-level lab guide (lab_guide.md) per practice session, built from the finished lesson readings of that session - several chained labs, each with duration, steps and a "Kết quả mong đợi" block, then a wrap-up and a 10-point rubric. Saved in the 'Bài thực hành' folder of the session. Target output language is 100% Accented Vietnamese.
---

# Hands-on Lab Generator Skill - Rikkei Education Standards

This skill produces ONE file per session: `Bài thực hành/lab_guide.md`. There is no per-lesson lab file any more. The rules the model must obey are in section 1 (the PIPELINE-RULES block, loaded into the lab prompt by `core/prompts.py`). Sections 2 to 7 are the procedure for the operator: file shape, lab count and minutes, non-code variant, verification.

---

## 1. Rules for the model (loaded into the prompt)

<!-- PIPELINE-RULES:BEGIN -->
- Write every text field in 100% accented Vietnamese. Code identifiers stay English (follow the code-style block of the prompt).
- Use ONLY what the lesson readings given in the prompt already introduced: reuse their exact function names, Vietnamese labels, fixed messages, sample data and business rules. Never invent a new helper, a new data set or a new message when a reading already has one.
- The prompt gives the lab plan (number of labs, minutes of each lab, readings covered by each lab). Follow it exactly: no extra lab, no missing lab, no changed minutes.
- Each lab heading is EXACTLY `## Lab N - <tên ngắn> (K phút)`: N counts 1, 2, 3 without gaps, a plain hyphen, K is the planned minutes of that lab. Use the level-2 heading `##` only for the lab titles and the closing sections.
- Each lab contains, in this order: a line `**Áp dụng:**` naming the readings, a line `**Mục tiêu:**` (one sentence), `**Các bước thực hiện:**` with numbered steps `**Bước k. <tên bước>.**`, a `**Điểm kiểm tra Lab N:**` checkbox list, and `**Lỗi hay gặp:**` with 2 to 4 rows (symptom, cause, fix).
- Each step shows the exact code or command the student types (in a fenced block), then a line `Kết quả mong đợi:` followed by a fenced block with the exact output of that code. The expected output is traced from the code line by line, never guessed or rounded. A value that depends on the machine (port, database name) is replaced by the name the student is told to use.
- Difficulty rises: lab 1 is the simplest (one value, one rule, no branching), each later lab adds exactly one new idea of its readings, and the last lab is the most complete. Step 1 of a lab never needs an idea its readings have not introduced.
- Labs build on each other: the code of a later lab reuses the variables, files and functions of the earlier labs, copied verbatim. Never rewrite a helper that an earlier lab already wrote.
- Every checkpoint in `**Điểm kiểm tra Lab N:**` states the input value and the expected result (for example "với 3 đêm, kết quả in ra 1350000"). Remarks like "code sạch", "chạy tốt" or "hiểu bài" are forbidden.
- Use only the concepts of the allowed scope given in the prompt. Anything in the forbidden scope is never required, hinted at or used, even as an optional extra; "Tự học thêm" only names at most 5 such topics, one line each, without explanation, formula or code.
- Keep one business domain for the whole guide (the domain given in the prompt) so the labs read as one continuous project.
- The opening part (before the first lab) has the title `# Session NN - Thực hành: <tên kịch bản>`, a line for duration, prerequisites and tools, the rule on allowed concepts, the storyline, a table `Lab | Phần của mô-đun | Bài đọc liên quan`, how to organise the files, the code conventions, and the shared data and business rules as tables. It has no `##` heading.
- The closing part is, in order: `## Tổng kết (5 phút)`, `## Rubric chấm lab (10 điểm)` (a table whose points add up to exactly 10, one row per lab plus one row for code quality), `## Tự học thêm (không kiểm tra, không đưa vào lab)`, `## Phụ lục - Danh sách tệp theo từng lab` (a table: lab, file, what it holds).
- No emoji. No bracketed tags such as [NOTE]. No label written entirely in capitals. Do not point to slides or videos.
- Adapt to the tech_stack of the course. Never hardcode a specific technology, subject or business name.
- Non-code subject (the prompt says so): no programming code at all. A lab step shows a diagram (```mermaid), acceptance criteria (```gherkin), or a table; "Kết quả mong đợi" then describes the exact artifact the student must have (named boxes, scenario lines, table rows).
- Banned words: {{BANNED_WORDS}}. Banned fluff: {{BANNED_PHRASES}}.
- Technical claims are exact and checkable: name the error the runtime actually raises and the output it actually prints; never write vague effects such as "chương trình bị treo", "cạn tài nguyên" or "sập" unless the code really runs forever. Quadratic growth is "tăng theo bình phương", never "cấp số nhân" or "hàm mũ". A single line is not automatically constant time when a built-in call or a slice walks the data; say so. When a claim holds only under a condition (sorted input, worst case, all items valid), state the condition. Numbers shown as expected output must be the numbers the code really produces.
<!-- PIPELINE-RULES:END -->

---

## 2. Output File Standard (`lab_guide.md`)

Path: `<session folder>/Bài thực hành/lab_guide.md`. Skeleton (the gate `lab` checks the headings marked with *):

```markdown
# Session NN - Thực hành: [Tên kịch bản doanh nghiệp]

[Opening: duration, prerequisites, tools, allowed concepts, storyline,
 mapping table, file organisation, code conventions, shared data and rules]

---

## Lab 1 - [Tên ngắn] (20 phút)          <- * `## Lab N - ... (K phút)`
**Áp dụng:** Lesson 01
**Mục tiêu:** ...
**Các bước thực hiện:**
**Bước 1. ...**  (code block, then "Kết quả mong đợi:" and output block)   <- * must exist in every lab
**Điểm kiểm tra Lab 1:**
- [ ] ... (input value and expected result)
**Lỗi hay gặp:** (table)

---

## Lab 2 - ... (25 phút)
...

## Tổng kết (5 phút)                     <- *
## Rubric chấm lab (10 điểm)             <- *
## Tự học thêm (không kiểm tra, không đưa vào lab)
## Phụ lục - Danh sách tệp theo từng lab
```

Size reference: the Claude samples have 6 labs and 10 000 to 15 000 words including the long code appendix; the generated guide keeps the labs the same depth but replaces the code appendix by the file table.

### 2.1 Progressive Difficulty Contract (Beginner-First, Simple -> Advanced)
- Calibrate the whole guide to what the student has ACTUALLY learned up to the last reading of the session (`allowed_scope`); never assume later concepts.
- Steps inside a lab and labs inside the guide escalate: single value first, then the new concept, only the last lab approaches the full scenario.
- Edge cases and advanced rules appear late; early sessions of a course stay simple.

### 2.2 Session-Wide Domain Persistence Contract
The unified business domain is fixed for the whole session: all labs of the guide are chapters of one project.

---

## 3. Lab count and minutes (the code computes this; the prompt shows the result)

Implemented by `plan_labs` in `agents/creators/lab_guide_creator.py`:

1. Number of labs = number of lessons of the session, at least 3 and at most 6. With more than 6 lessons, neighbouring lessons share a lab; with fewer than 3, the same lesson is split into simple -> complete labs.
2. Total time = session length (default 150 minutes) minus 5 minutes of wrap-up, rounded down to a multiple of 5.
3. Minutes are spread in units of 5 minutes: lab 1 gets the smallest share, extra units go to the LAST labs first (so the last lab is the longest). Example: 150 minutes, 6 labs -> 20, 25, 25, 25, 25, 25 and 5 for the wrap-up.
4. Each lab covers the readings mapped to it in order (lab i starts at lesson `i * lessons // labs`).

---

## 4. Non-code variant

For subjects without programming code (analysis and design, agile process, version-control workflow done in the interface, UI/UX design) the same file shape holds, but:
- No programming code. Steps use a Mermaid diagram, Gherkin acceptance criteria, a specification table or a numbered checklist of actions in the tool.
- "Kết quả mong đợi" describes the exact artifact: the boxes of the diagram by name, the scenario lines, the table rows, the screen or message the tool shows.
- The code-style block is not used; the gate `lab` still checks headings, minutes, "Kết quả mong đợi", "Tổng kết" and "Rubric".

---

## 5. Code Styling Guidelines in Labs
* **Identifiers**: 100% of variable, function, class and property names are in **English**.
* **Naming**: `snake_case` for Python / C / SQL; `camelCase` or `PascalCase` for JavaScript / TypeScript / Java.
* **Indentation**: 4 spaces (2 spaces for JavaScript, TypeScript, HTML, CSS, JSON, YAML), never tabs. Fences carry the language tag of the tech stack.
* Comments and printed strings are accented Vietnamese.

---

## 6. Worked Exemplar (one lab, shape only)

> Follow the SHAPE, not the subject. The stack and domain below are illustrative.

Input: domain "Đặt phòng khách sạn", tech stack python, allowed scope: biến, kiểu dữ liệu, toán tử, `if/else`.

```markdown
## Lab 2 - Câu lệnh điều kiện: chọn mức giá theo số đêm (25 phút)

**Áp dụng:** Lesson 02

**Mục tiêu:** dùng `if/else` để áp mức giảm giá 10% cho lượt đặt từ 3 đêm trở lên.

**Các bước thực hiện:**

**Bước 1. Giữ nguyên dữ liệu của Lab 1.** Thêm vào cuối `main.py`:

    total_price = nights * price_per_night
    if nights >= 3:
        total_price = total_price * 0.9
    print("Tổng tiền:", total_price)

Kết quả mong đợi:

    Tổng tiền: 1000000

**Điểm kiểm tra Lab 2:**
- [ ] Với `nights = 2`, chương trình in `Tổng tiền: 1000000`.
- [ ] Đổi `nights = 3`, chương trình in `Tổng tiền: 1350000.0`.
```

(In a real guide the code and output sit in fenced blocks; indented blocks are used here only to keep the example inside one fence.)

What it shows: Bước 1 reuses Lab 1's variables; the checkpoints state input and result; the expected output is the real output (`1350000.0` because `0.9` is a float), not a rounded guess.

> **Wrong case:** a lab whose Step 1 already needs lists because the final scenario is "nicer" with them. Students who have not learned lists are stuck at step 1. A scope violation is always worse than a simple lab.

---

## 7. Operator procedure and verification

1. **Order of work**: finish the readings of the session FIRST. The generator reads them from the session folder (`Lesson NN - ...`) and reuses their names, data and messages. Never author a lab from the syllabus alone.
2. **Automatic loop** (`generate_session_lab_guide`): generate the opening, each lab and the closing; check with the harness gate `lab` plus the code-style rules, the text rules (banned words, emoji, bracketed tags) and the scope check; give the concrete errors back to the model and regenerate only the failing parts, at most 3 attempts. If errors remain, the draft is still written but `Bài thực hành/can_duyet_tay.md` lists them: a lecturer must review before release.
3. **Run it**: execute every step of the lab in a clean copy of the starter, in order, and compare the output with the "Kết quả mong đợi" block. Fix the text, not the output. The pipeline cannot run the code; this step is manual.
4. **Scope checker for JavaScript courses**: `python scripts/check_exercise_scope.py <course folder> --forbid <constructs> --language javascript`. Fix until 0 problems, or state the intentional change in the lab.
5. **Gate**: `python -m core.harness verify <lab_guide.md> --kind lab` (exit 0 required; exit 2 means a tool was missing, so name it).
6. Old output folders may still hold `Lesson NN/Bài thực hành/practical_lab.md` and `practical_lab.html` from the former per-lesson flow. They are not read by the pipeline any more; the lecturer deletes them after checking the new guide.

---

## 8. Môn thuộc chương trình KS26: phân tầng và bài phản biện mã AI (chỉ áp dụng khi đặc tả môn ghi `program: KS26`)

Nguồn chuẩn: `docs/ks26/KS26_AI_FIRST.md` mục 2 và 3.3. Mục này là quy trình cho người soạn và không thuộc khối `PIPELINE-RULES`; môn không ghi KS26 giữ nguyên mục 1 đến 7. Với môn KS26, mục này thắng mục 3 (số chặng và số phút) ở những chỗ khác nhau. Mã `plan_labs` chưa biết các tầng này, nên người soạn chỉnh tay kế hoạch chặng cho khớp trước khi sinh, hoặc sửa bản nháp sau khi sinh; vẫn giữ nguyên dạng tiêu đề `## Lab N - <tên ngắn> (K phút)` để cổng `lab` đọc được.

1. **Hai tầng cho mỗi buổi thực hành.**
   - Tầng `Bắt buộc`: khoảng 90 phút của buổi thực hành 2 giờ, cho sinh viên trung bình, bắt đầu từ khung code, và hoàn thành tầng này cùng bài tổng hợp tại lớp là đạt buổi học. Sắp xếp các chặng bắt buộc từ đơn giản đến đầy đủ. 30 phút còn lại dành cho bài tổng hợp tại lớp (`session_inclass_exercise_generator` mục 3).
   - Tầng `Nâng cao (tùy chọn)`: các chặng làm thêm ngoài giờ, không tính vào điều kiện đạt.
   - Ghi nhãn tầng ngay dưới tiêu đề mỗi chặng bằng dòng `**Tầng:** Bắt buộc` hoặc `**Tầng:** Nâng cao (tùy chọn)`, và đưa vào phần mở đầu một bảng thời lượng: phần Bắt buộc cộng lại khoảng 90 phút, cộng thêm 30 phút bài tổng hợp. Không đưa chữ tầng vào dòng tiêu đề `##`.
2. **Khung code chỉ có chữ ký.** Tên hàm hoặc lớp, tham số, docstring ghi đầu vào và đầu ra, thân là `raise NotImplementedError` (hoặc `pass`), kèm test mẫu. Không có thân hàm đã giải, không có chú thích chỉ từng bước thuật toán.
3. **Một chặng phản biện mã AI mỗi buổi (mức AI-2), nằm trong tầng Bắt buộc**, tính vào số chặng của kế hoạch chứ không thêm chặng ngoài kế hoạch:
   - Cho một đoạn mã (hoặc với môn toán là một lời giải) trình bày là "mã do AI sinh", giải đúng bài của buổi nhưng chứa 1-3 lỗi điển hình của chủ đề. Danh mục lỗi lấy ở mục 6 của hồ sơ nhóm môn trong `docs/ks26/ho_so_mon/`; ví dụ với môn thuật toán Python: chi phí ẩn do `pop(0)` hoặc `in` trên list trong vòng lặp, sai trường hợp biên, off-by-one, quên cập nhật con trỏ.
   - Sinh viên (a) chạy test có sẵn hoặc tự viết test biên để làm lộ lỗi, (b) nêu dòng lỗi và nguyên nhân, (c) sửa, (d) điền bảng "Nhật ký giữ – sửa – loại bỏ" gồm các cột: đoạn mã, quyết định, lý do, bằng chứng (tên test hoặc thời gian đo).
   - Phần của sinh viên không lộ lỗi (không chú thích kiểu "lỗi ở đây"). Tài liệu giảng viên ghi từng lỗi, test bắt lỗi và số test đỏ thật.
4. **Mức AI từng chặng.** Ghi `**Mức AI:** AI-0` ở chặng cài đặt cốt lõi và `**Mức AI:** AI-2` ở chặng phản biện, ngay dưới dòng tầng.
5. **Môn thuật toán.** Bài thuật toán được phép nhưng luôn đặt trong bối cảnh nghiệp vụ (tra cứu học viên, xếp hạng điểm, hàng đợi yêu cầu, nhật ký truy cập); không đặt đề khô kiểu tính tổng mảng hay in hình sao.
6. **Kết quả mong đợi lấy từ lần chạy thật**, theo mục 3 của hồ sơ nhóm môn. Ví dụ môn thuật toán Python: chạy bằng CPython thật, bảng thời gian so sánh theo tỉ lệ, không đo trong Pyodide. Môn mô hình ngôn ngữ lớn: ghi lần chạy kèm tên mô hình, phiên bản, ngày chạy và ngưỡng đánh giá thay cho văn bản chính xác.

## Yêu cầu chung cho đề bài (chốt 2026-12-23)

- Đề trọng tâm, ngắn, dễ hiểu, gắn một công việc nghiệp vụ thực tế và đúng nội dung đã học; không vượt bài học.
- Tiêu đề chuyên nghiệp theo công việc cần làm; không chứa mã môn, số buổi, số bài.
- Mỗi bài có test case sinh viên tự chạy (hoặc bảng đầu vào và kết quả mong đợi khi môn không chạy được mã), trình bày thống nhất giữa các bài.

## Đặt tên bằng tiếng Anh (chốt 2026-12-23)

Biến, hàm, lớp, khóa JSON, tên tệp và tên thư mục đều là tiếng Anh có nghĩa, không dùng tiếng Việt kể cả không dấu (`totalPrice`, `exercise_brief.md`, `reading/`). Chữ hiển thị cho sinh viên vẫn là tiếng Việt có dấu. Bảng tên thư mục và tệp: `docs/ks26/KS26_AI_FIRST.md` mục 8; khi mục khác của skill này nêu tên tiếng Việt thì dùng tên trong bảng.
