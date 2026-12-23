---
name: exercise_generator
description: Generate the 15-exercise suite of one course session (plus the in-class synthesis exercise 16) to the Rikkei Education exercise standard - enterprise scenarios, closed HOW, edge-case traps, scope isolation, a runnable starter and reference solution per exercise, a 100-point rubric, and a 3-attempt acceptance loop against the harness gate. Output language is 100% accented Vietnamese.
---

# Exercise Generator Skill - Rikkei Education Standards

This file has two readers. The block between the `PIPELINE-RULES` markers (section 2) is the rule set the pipeline loads into the exercise prompts (`templates/prompts/exercise_package.j2` and `templates/prompts/homework_creator.j2`, through `core/prompts.py`): short commands, with numbers. Everything outside the block is the procedure for a human operator or for Claude writing a suite by hand. The in-class exercise 16 has its own skill: `session_inclass_exercise_generator`.

---

## 1. What a suite is

One session produces **15 exercises** by cognitive level plus **1 in-class synthesis exercise** (16 folders in total):

| Exercises | Level | Folder prefix | Starter |
| :-: | :--- | :--- | :--- |
| 1-6 | Basic application: read legacy code, find logic bugs | `N_co_ban_K_<slug>` (K = 1..6) | Legacy code that runs but has subtle logic bugs; part of the tests is red |
| 7-9 | Advanced application: design and implement a new feature | `N_nang_cao_K_<slug>` (K = 1..3) | Function skeleton (`raise NotImplementedError`) plus tests; every test is red |
| 10-12 | Analysis: at least 2 solutions, trade-off table, pick one | `N_phan_tich_K_<slug>` | Skeleton plus tests |
| 13-15 | Creative: open requirement, own architecture | `N_sang_tao_K_<slug>` | Minimal skeleton plus tests for the fixed contract |
| 16 | In-class synthesis (instructor demo) | `16_tong_hop_demo_giang_vien_tren_lop` | None: brief and rubric only |

The folder prefix is the Claude form `N_<level>_<K>_` (Claude samples: `1_co_ban_1_...`, `3_nang_cao_1_...`). Only the leading number matters to the gate and the reviewer. A suite with fewer than 15 exercises is valid (the reviewer reports it as a warning).

### 1.1 Folder layout

```
Bài tập/
  <N>_<level>_<K>_<slug>/        N = 1..15
    de_bai_bai_tap.md            5 headings of level 3
    tieu_chi_cham_diem_ai.md     rubric, 100 points + Bonus
    starter/                     runnable project, tests included
  16_tong_hop_demo_giang_vien_tren_lop/
    de_bai_bai_tap.md            4 sections of level 2
    tieu_chi_cham_diem_ai.md
  tai_lieu_giang_vien/
    dap_an_mau/bai_<N>/          reference solution, 100% of tests pass
    huong_dan_bai_<N>.md         teacher guide
    can_duyet_tay.md             only when an exercise failed the acceptance loop
  HOP_DONG_CHUNG.md              shared contract: shared function names and signatures, naming, scope
  tieu_chi_danh_gia.md           optional aggregate of all rubrics
```

The reviewer keeps exactly these root entries (plus `images/`, folders whose name starts with `_` such as a shared project template, and files the contract names). Anything else at the root or inside an exercise folder is deleted.

### 1.2 Order of work and shared base code

Root causes of past defects were process gaps, not individual exercises: exercises written before the readings drifted from them; solutions used constructs the course had not taught; shared base code was rewritten per exercise and diverged.

1. Write and finish the lesson readings FIRST. Write exercises afterwards, reusing the exact function names, Vietnamese labels, fixed error messages and data conventions the readings introduced.
2. The pipeline generates exercise 1 alone, then the remaining exercises in dependent groups of 3 that follow the Bloom tiers (`[2,3]`, `[4,5,6]`, `[7,8,9]`, `[10,11,12]`, `[13,14,15]`). Groups run in parallel, exercises inside a group run one after another. Every exercise receives the reference-solution code of exercise 1 and of the earlier exercises of its group as BASE CODE and must copy shared helpers verbatim. This adds no model call: the call count stays at most 15 x 3 attempts for the packages plus 1 call for exercise 16.
3. After the groups finish, the pipeline runs `find_signature_drift` over all reference solutions and writes any drift into `can_duyet_tay.md`. `HOP_DONG_CHUNG.md` is written from the finished solutions (no model call) and lists each shared function with its signature.
4. In a JavaScript starter, mark provided code with `// ===== Mã nền (có sẵn, KHÔNG sửa) =====` ... `// ===== HẾT MÃ NỀN =====`, then `// ===== BÀI LÀM: <tên bài> =====`. In Python use the same markers with `#`. The scope checker skips marked base code; unmarked base code counts as student code.

---

## 2. Rules for the model (loaded into the prompt)

<!-- PIPELINE-RULES:BEGIN -->
- Write every student-facing field (title, objectives, context, rules, requirements, submission, rubric, guide) in 100% accented Vietnamese, without emoji. Code identifiers are English; code comments and printed messages are accented Vietnamese.
- Closed HOW, open WHAT and WHY: state the business outcome and why the customer needs it. Never write algorithm steps ("Bước 1: dùng vòng lặp for") and never name the construct to use.
- Use a realistic scenario with a role (customer, clerk, analyst). When the prompt gives an everyday scenario instead of a business domain, take an everyday situation that fits the session topic and never name a company, brand or business sector. Pure math puzzles (GCD, star triangles, array sums) are forbidden. Embed 1 or 2 edge-case traps (duplicate, over a limit, empty data, invalid state).
- Stay inside the allowed scope. Starter files and solution files must not use any construct that the forbidden scope of the prompt names; constructs that the allowed scope or earlier lessons teach (for example classes or a caching decorator taught in a lesson) are allowed and must not be banned in the brief, the rubric or the guide. Techniques listed for later sessions (in the forbidden scope) are never required, hinted at or named. The gate scans both and returns the failing line.
- The brief has EXACTLY 5 headings of level 3, in this order: "1. Mục tiêu", "2. Bối cảnh & Vấn đề", "3. Quy tắc nghiệp vụ" (basic exercises: "3. Mã nguồn hiện tại"), "4. Yêu cầu đầu ra", "5. Yêu cầu nộp bài". The title is `## <center>[Cơ bản 1] Tiêu đề</center>` with the label Cơ bản, Nâng cao, Phân tích or Sáng tạo. The brief holds no rubric table.
- Brief length outside code blocks: 200 to 450 words (the gate warns outside 150 to 900). Context: 50 to 100 words. One task per exercise; short sentences; a student reads the brief once and knows what to build. Cut stories, repeated rules and general advice.
- Basic exercises (1-6): the starter is legacy code that runs but has 2 to 4 subtle logic bugs from different topics of the session. The context states only the symptoms the customer sees, never the cause. Code comments are neutral developer notes; comments such as "LOGIC ERROR", "BUG", "BROKEN" are forbidden. The report table has the 6 fixed columns, exactly 1 filled row and the next rows filled with `...`; the report needs at least 3 test cases.
- Advanced exercises (7-9): the starter is a function skeleton. The deliverables are an analysis and design report (input/output, own solution idea, ordered steps) and the implementation that guards the edge cases.
- Analysis exercises (10-12): do not suggest option A or B. The requirements demand at least 2 different solutions of the student, a comparison table with 5 criteria (tốc độ, bộ nhớ, dễ đọc, dễ bảo trì, mức phù hợp), the chosen solution, its design and its implementation.
- Creative exercises (13-15): open need, technical constraints and the product to submit; the student defines requirements, designs modules and draws a data-flow diagram in Mermaid.
- Mermaid flowcharts use only 5 shapes: terminator `([Bắt đầu])`, input or output parallelogram `[/Đầu vào: .../]`, decision `{"Điều kiện?"}` with labelled branches `-->|Đúng|` and `-->|Sai|`, process rectangle `["Hành động"]`, flowline `-->`. The parallelogram is for input and output only, never for a processing step.
- Rubric (separate file): `####` sections, main sections sum EXACTLY 100 points. Ranges: automatic functionality 30 to 50, edge-case data 15 to 30, analysis or test-case report 15 to 30, code quality 10, submission and commit history 10. Add EXACTLY one Bonus section of at most 10 points, counted outside the 100.
- Every exercise, at every level, ships test cases the student can run alone (browser JavaScript: `starter/tests.html` with `harness.js`; other stacks: the test file and the one command that runs it). The brief shows at least 3 of them as a table: input, expected output.
- Title: a professional task name taken from the business job (for example "Tính tổng tiền giỏ hàng"). Never put a course code, session number or lesson number in a title.
- Every exercise practises a named point of the lesson content and needs nothing taught later.
- Tests: write 6 to 12 independent tests that check public behaviour (return values, exceptions). The test files are identical in starter and solution. The solution passes 100% of the tests; the starter must still fail some tests, so students have work to do.
- Submission: name the repository folder `[Tên Lớp]_[Môn Học]_SessionXX_Ex0Y` (XX = session number, Y = exercise number) and ask for at least 3 commits.
- Base code: when the prompt has a BASE CODE section, copy its function names, parameter lists and fixed messages verbatim. Never redefine a shared helper with another signature; if you need a new variant, give it a new name.
- Adapt to the tech stack of the course; never assume a framework the stack does not name. Python core and C: functions, structs or dicts, console I/O, no HTTP status codes. Java core: classes, collections, custom exceptions. JavaScript for the web: objects, arrays, ES6 functions, JSON, DOM. Web framework stacks (NestJS, Spring Boot, FastAPI): routes, DTOs, request validation, HTTP status codes. SQL: ANSI keywords in uppercase, snake_case tables and columns.
- Never write square-bracket tags such as [NOTE] or [TIP]; use plain labels like "Lưu ý:". Never write words or lines in ALL CAPS of 10 or more letters outside code.
- Banned words: {{BANNED_WORDS}}. Banned fluff: {{BANNED_PHRASES}}.
- The brief states every function name, parameter, return key, error message, counting rule and exact number that a test checks; a student who follows the brief exactly passes every test. Tests check exact values; a test that only checks a type, `>= 0` or `> 0` does not count. When the exercise is about cost, tests check exact step counts or how the count grows when n doubles, and the reference solution has no hidden quadratic cost (deleting from the front or the middle of a list inside a loop).
- Built-in containers that the allowed scope teaches (for example sets and dictionaries) may be used for lookup and counting even when their internal technique (for example hashing) is taught in a later session. Never explain that internal technique and never claim an average-case bound ("trung bình O(1)"): describe the lookup as fast and say its mechanism comes in a later session. Do not replace such a container by a list scan when that makes the solution quadratic.
<!-- PIPELINE-RULES:END -->

---

## 3. Level details (operator reference)

### 3.1 Basic application (1-6)

Objective: read legacy code, trace its flow, detect business-logic bugs and edge-case gaps. Structure: business context (the correct rules), current problem (customer complaint, symptoms only), flawed legacy code (syntactically valid, no spoiler comments), output deliverables (test-case report with at least 3 cases, corrected source code).

The test-case table has exactly these columns: `STT`, `Dữ liệu đầu vào (Input)`, `Kết quả thực tế bị lỗi (Buggy Output)`, `Kết quả kỳ vọng đúng (Expected Output)`, `Dòng code gây lỗi (Failing Line of Code)`, `Giải thích nguyên nhân (Logic Note)`. Row 1 is fully filled as an example; rows 2 and following hold `...` for the student.

### 3.2 Advanced application (7-9)

One realistic enterprise problem. The student proposes one solution, designs the steps and implements. Deliverables: Part 1 analysis and design report (I/O analysis, own solution idea, ordered steps); Part 2 implementation with error guards.

### 3.3 Analysis (10-12)

Multi-solution analysis and trade-offs. The prompt states only the business problem and its constraints. Deliverables: at least 2 solutions, 5-criterion comparison table, selected solution, design (pseudocode or flowchart) and complete code.

### 3.4 Creative (13-15)

Open customer need, technical constraints, Clean Code expectations. Deliverables: architecture design with a Mermaid data-flow diagram, and a complete product that handles exceptions gracefully.

---

## 4. Code formatting matrix

| Tech stack | Fence tag | Naming | Indentation |
| :--- | :--- | :--- | :--- |
| Python | `python` | `snake_case`, `PascalCase` classes | 4 spaces (PEP 8, type hints) |
| C / C++ | `c` / `cpp` | `snake_case`, `UPPER` macros | 4 spaces |
| Java | `java` | `camelCase`, `PascalCase` classes | 4 spaces |
| JavaScript / TypeScript | `javascript` / `typescript` | `camelCase`, `const` and `let` | 2 spaces |
| HTML / CSS | `html` / `css` | `kebab-case` (BEM) | 2 spaces |
| SQL | `sql` | UPPERCASE keywords, `snake_case` names | 4 spaces |

Directives (the same text is in `core/code_style.py`, which the prompt loads):

1. All identifiers are English. Comments and printed messages are accented Vietnamese.
2. Leave one blank line before every opening code fence and after every closing fence. Never attach a fence to a colon on the same line.
3. Use the language tag of the stack on every fence.

---

## 5. Brief document

```markdown
## <center>[Cơ bản 1] Tiêu đề bài tập</center>

### **1. Mục tiêu**
### **2. Bối cảnh & Vấn đề**
### **3. Quy tắc nghiệp vụ**        (basic: ### **3. Mã nguồn hiện tại**)
### **4. Yêu cầu đầu ra**
### **5. Yêu cầu nộp bài**
```

The pipeline assembles the brief from the JSON the model returns (`render_brief` in `agents/creators/exercise_package_creator.py`), so headings, fence labels and blank lines around fences do not depend on the model. Target 200 to 450 words outside code (concise, one task); the gate warns outside 150 to 900 words.

---

## 6. Rubric document

Separate file `tieu_chi_cham_diem_ai.md`, built by `render_criteria`:

```markdown
### **Tiêu chí chấm điểm (AI / Mentor)**

**[Cơ bản 1] Tiêu đề — Tổng điểm: 100 điểm**

#### **1. Hiện thực hóa logic nghiệp vụ — 45 điểm**
#### **2. Kiểm chuẩn dữ liệu và chặn bẫy biên — 20 điểm**
#### **3. Báo cáo phân tích hoặc báo cáo test case — 15 điểm**
#### **4. Chất lượng mã nguồn — 10 điểm**
#### **5. Quy chuẩn nộp bài và lịch sử commit — 10 điểm**
#### **Điểm cộng khuyến khích (Bonus) — 10 điểm**
```

The 45/20/15/10/10 split is what the Claude samples use. The gate checks that the main sections sum to 100 and that a Bonus section exists.

---

## 7. Acceptance loop and verification

For Python the pipeline (`build_verified_package`) runs: generate, write the package to a scratch folder, run the harness gate `exercise` with `--runtime` (real pytest on the solution and on the starter), then check the scope (`core.validators.code_scope_linter` on starter and solution, base-code markers skipped), English identifiers, spoiler comments, and signature drift against the BASE CODE. Concrete errors go back to the model; at most 3 attempts. An exercise that still fails is written anyway and listed in `tai_lieu_giang_vien/can_duyet_tay.md`; it is never published silently.

Run by hand before reporting done:

- `python -m core.harness verify <exercise folder> --kind exercise --runtime` (exit 0 required; exit 2 means a tool such as Node or mysqld was missing, so name it).
- `python scripts/check_exercise_scope.py <course folder> --forbid <constructs> --language <language>` for JavaScript courses and for hand-written suites. A reported drift is either a bug to fix or an intentional change that must be stated in the exercise statement.
- If the gate flags a construct that is genuinely needed, do not keep it quietly: teach it in a reading first, or redesign the exercise so students never write it.

Stacks without a test runner in the pipeline (JavaScript, Node, React, Java, C, SQL, non-code subjects) still use the older brief-and-rubric path; their starter, solution and guide are written by hand.

---

## 8. Môn thuộc chương trình KS26 (chỉ áp dụng khi đặc tả môn ghi `program: KS26`)

Nguồn chuẩn: `docs/ks26/KS26_AI_FIRST.md` mục 2 và 3.3. Mục này là quy trình cho người soạn (operator) và không thuộc khối `PIPELINE-RULES`: môn không ghi KS26 giữ nguyên mọi quy tắc ở các mục 1 đến 7 (bộ 15 bài cộng bài tổng hợp tại lớp, thang 5 hoặc 6 bài đã có cho một số môn). Với môn KS26, mục này thắng các mục 1, 2 và 7 ở những chỗ khác nhau. Không thêm bài số 17 và không thêm bài riêng nào ngoài các thư mục nêu dưới đây.

1. **Bài tập về nhà buổi lý thuyết: ngân hàng 16 bài** (chốt 2026-11-06), 4 mức × 4 bài: Cơ bản C1-C4, Nâng cao N1-N4, Phân tích P1-P4, Sáng tạo S1-S4. Đề giao mặc định theo cơ cấu 6 bài (2 Cơ bản, 2 Nâng cao, 1 Phân tích, 1 Sáng tạo) chọn từ ngân hàng; giảng viên và hệ thống quyết số bài giao thực tế. Mỗi bài ngắn và dễ đọc: đề khoảng 100-150 từ, một bối cảnh nghiệp vụ của môn, Đầu vào/Đầu ra kèm bảng ví dụ, dòng `Mức AI`. Phạm vi: buổi đó và mọi buổi trước. Dùng bộ 15 bài ở các mục 1 đến 7 chỉ khi đặc tả môn đòi.
   - Mỗi bài một thư mục `Session NN/homework/<N>_<level>_<k>_<slug>/` (N từ 1 đến 16, ví dụ `5_advanced_1_order_total`; cổng `exercise` cần số N đứng đầu tên): `exercise_brief.md`, `grading_criteria.md`, `starter/` (bài Cơ bản và Nâng cao: chữ ký, docstring, `raise NotImplementedError`, kèm tệp tự kiểm tra).
   - Tài liệu giảng viên của cả ngân hàng ở `Session NN/homework/teacher_materials/`: `reference_solutions/exercise_<N>/`, `hidden_tests/`, `teacher_guide_exercise_<N>.md` (ghi đáp án, các lỗi cài sẵn, số test đỏ và xanh thật).
   - Công cụ tự kiểm tra theo hồ sơ nhóm môn (`docs/ks26/ho_so_mon/`). Starter chạy được và còn đỏ; lời giải xanh hoàn toàn; bộ kiểm tra ẩn loại ít nhất một lời giải sai hợp lý của từng bài.
2. **Phân tầng.** Mức Cơ bản và Nâng cao là `Bắt buộc` khi được giao; mức Phân tích và Sáng tạo là `Nâng cao (tùy chọn)`, trừ khi đặc tả môn quy định khác. Nhãn tầng nằm ở dòng tiêu đề, ví dụ `## <center>[Cơ bản 1 - Bắt buộc] Tiêu đề</center>`. Năm tiêu đề cấp 3 của đề giữ nguyên.
3. **Closed HOW cho sinh viên trung bình.** Mức Cơ bản và Nâng cao được và nên có khung code: tên hàm, tham số, docstring ghi đầu vào và đầu ra, thân là `raise NotImplementedError` (hoặc `pass`), kèm test mẫu. Khung không chứa thân hàm đã giải và không có gợi ý từng bước thuật toán. Mức Phân tích và Sáng tạo giữ nguyên quyền tự chủ như trong khối quy tắc.
4. **Bài phản biện mã AI.** Ngân hàng có ít nhất một bài mức Nâng cao hoặc Phân tích là bài phản biện mã AI (mức AI-2): đoạn "mã do AI sinh" giải đúng bài toán nhưng chứa 1-3 lỗi điển hình của chủ đề; sinh viên phát hiện bằng test, sửa và điền bảng "Nhật ký giữ – sửa – loại bỏ" (đoạn mã, quyết định, lý do, bằng chứng). Bài này thay cho câu chuyện "mã legacy có lỗi" của mục 3.1 ở đúng bài đó; đề không lộ lỗi, tài liệu giảng viên liệt kê lỗi và số test đỏ thật.
5. **Mức AI từng phần.** Mỗi bài ghi `Mức AI` cho từng phần: phần cài đặt cốt lõi AI-0, phần phản biện và mở rộng AI-2.
6. **Buổi thực hành.** Ngoài lab có hai bài tổng hợp, cùng một tình huống nghiệp vụ, gộp kiến thức các buổi trước đến buổi hiện tại: bài tổng hợp tại lớp 30 phút (xem `session_inclass_exercise_generator` mục 3, thư mục `in_class_exercise/`) và một bài thực hành về nhà tổng hợp 60-90 phút (thư mục `home_practice/`, chấm tự động bằng test có sẵn và bộ kiểm tra ẩn, có thể có một phần AI-2 kèm nhật ký). Tầng Bắt buộc của lab rút còn khoảng 90 phút (`lab_generator` mục 8). Bộ năm bài của `practice_session_generator` là đường riêng của dự án; chỉ dùng cho môn KS26 khi đặc tả buổi thực hành nêu rõ.
7. **Môn thuật toán.** Bài thuật toán (tìm kiếm, sắp xếp, cấu trúc tuyến tính, băm) được phép nhưng luôn đặt trong bối cảnh nghiệp vụ của môn; điều cấm đề toán khô ở khối quy tắc vẫn áp dụng cho phần dẫn đề.
8. **Phạm vi Python.** Với môn học sau môn lập trình Python, phạm vi cho phép gồm mọi thứ đã dạy ở môn Python (lớp, ngoại lệ, list, dict, set và phương thức của chúng) cộng nội dung môn hiện tại đến buổi đang soạn; theo kho kinh nghiệm Python dùng tệp dành cho môn sau môn Python (`goi_ky_nang_hoc_lieu/skills/lessons_learned/tech/python_dsa.md`, nạp khi `tech_stack` có `dsa` hoặc `ctdl`), không dùng phần dành cho môn nhập môn trong `goi_ky_nang_hoc_lieu/skills/lessons_learned/tech/python.md`.
9. **Cổng kiểm chứng.** Quy trình mục 7 giữ nguyên cho các bài có chạy test: `python -m core.harness verify <thư mục bài> --kind exercise --runtime`.

## Đặt tên bằng tiếng Anh (chốt 2026-12-23)

Biến, hàm, lớp, khóa JSON, tên tệp và tên thư mục đều là tiếng Anh có nghĩa, không dùng tiếng Việt kể cả không dấu (`totalPrice`, `exercise_brief.md`, `reading/`). Chữ hiển thị cho sinh viên vẫn là tiếng Việt có dấu. Bảng tên thư mục và tệp: `docs/ks26/KS26_AI_FIRST.md` mục 8; khi mục khác của skill này nêu tên tiếng Việt thì dùng tên trong bảng.
