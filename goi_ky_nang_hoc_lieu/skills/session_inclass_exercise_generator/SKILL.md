---
name: session_inclass_exercise_generator
description: Generate the 30-minute in-class synthesis exercise (exercise 16 of the session suite, after the 15 exercises by level) for a theory session. It combines all concepts of the session into one enterprise scenario with explicit Input/Output, closed HOW (no code spoilers), a fixed 4-section layout (Mục tiêu, Mô tả bối cảnh và I/O, Các bước thực hiện và quy định kỹ thuật, Checklist nghiệm thu), a 100-point rubric with a Bonus section, 100% accented Vietnamese and no emoji or AI clichés.
---

# Session In-Class Synthesis Exercise Generator Skill - Rikkei Education Standards

This file has two readers. The block between the `PIPELINE-RULES` markers (section 0) is the rule set the pipeline appends to the exercise 16 prompt (`generate_inclass_synthesis_exercise` in `agents/creators/homework_creator.py`, loaded with `core.skills.with_pipeline_rules`). Everything outside the block is the procedure for an operator. The 15 exercises by level follow `exercise_generator`.

Exercise 16 is the instructor's live demo of about 30 minutes. It is the 16th folder of the suite (`Bài tập/16_tong_hop_demo_giang_vien_tren_lop/`), with only a brief and a rubric: no starter, no reference solution, no teacher guide. There is no exercise 17.


## 0. Rules for the model (loaded into the prompt)

<!-- PIPELINE-RULES:BEGIN -->
- Write the whole document in 100% accented Vietnamese, without emoji. Code identifiers are English.
- The exercise synthesizes ALL core concepts of the session in one task that a student finishes in about 30 minutes under teacher guidance. Basic to intermediate level: crisp, focused, not bloated.
- Keep the exact enterprise domain of the session. Never switch to another business.
- Closed HOW, open WHAT and WHY: give explicit Input and Output (format, types, sample table) but no code skeleton, no algorithm step, no hint of the construct to use.
- Layout, exactly this order: one title line `# Bài tập tổng hợp trên lớp: <tên bài toán>`, then 4 headings of level 2: "## 1. Mục tiêu bài tập", "## 2. Mô tả bối cảnh & Yêu cầu bài toán (Input / Output)", "## 3. Các bước thực hiện & Quy định kỹ thuật", "## 4. Checklist đánh giá kết quả (Nghiệm thu)". Do not add other headings of level 1 or 2.
- Section 2 has a sample table "Bảng ví dụ minh họa Input/Output" of at least 2 rows: one standard case and one edge or exception case, with concrete values.
- Section 4 is a checkbox list of 4 to 6 measurable items; each item names a concrete input and the expected result.
- The brief is short: 250 to 600 words outside code. Use only the constructs of the allowed scope; never require the forbidden scope.
- Never write square-bracket tags such as [NOTE] or [TIP]; use plain labels like "Lưu ý:". Never write words or lines in ALL CAPS of 10 or more letters.
- Banned words: {{BANNED_WORDS}}. Banned fluff: {{BANNED_PHRASES}}.
<!-- PIPELINE-RULES:END -->

## 0.1 Principles (operator reference)

1. **Session-wide synthesis**: apply all core concepts delivered across the lessons of the session (for example loops, `range()`, `while` conditions and `break` / `continue` together).
2. **30-minute scope**: completed in class under teacher guidance.
3. **Closed HOW, open WHAT and WHY**: explicit Input and Expected Output; students design the solution logic themselves.
4. **Unified domain**: the same enterprise scenario as the other exercises of the session (the pipeline passes `unified_domain`; with `--domain none` the scenario stays neutral).
5. **Fixed 4-section layout** (names in the rules block).
6. **Quality**: no clichés, no emoji, 100% accented Vietnamese.

## 0.2 Rubric

The pipeline builds `tieu_chi_cham_diem_ai.md` of exercise 16 deterministically with `render_criteria` (the same `####` format and Bonus section as the other 15 exercises): main sections sum to 100 points, one Bonus section of 10 points. The model does not write the rubric of exercise 16.

## 0.3 Gate

`python -m core.harness verify "Bài tập/16_tong_hop_demo_giang_vien_tren_lop" --kind exercise` applies the rule set of exercise 16: the four `##` sections in order, banned words, emoji, square-bracket tags and ALL CAPS are errors; the rubric must total 100 and have a Bonus section. The five-heading rule and the word range of exercises 1-15 do not apply to it.

---

## 1. OUTPUT FILE FORMAT STANDARD

The session in-class synthesis exercise MUST be formatted as a clean Markdown document. It is
generated as exercise #16 of the session's homework suite (see
`agents/creators/homework_creator.py::generate_inclass_synthesis_exercise`, invoked from
`generate_session_homework_suite`) and saved at
`Bài tập/16_tong_hop_demo_giang_vien_tren_lop/de_bai_bai_tap.md`, with its grading rubric at
`tieu_chi_cham_diem_ai.md` in the same folder:

```markdown
# Bài tập tổng hợp trên lớp: [Tên bài toán nghiệp vụ doanh nghiệp]

## 1. Mục tiêu bài tập
- Vận dụng tổng hợp toàn bộ kiến thức trong Session [Tên Session] để xây dựng giải pháp phần mềm.
- Triển khai chức năng nghiệp vụ [Mô tả tính năng chính] với dữ liệu đầu vào và đầu ra xác định.
- Rèn luyện kỹ năng tổ chức mã nguồn sạch (Clean Code), xử lý ngoại lệ và bắt lỗi dữ liệu đầu vào.

## 2. Mô tả bối cảnh & Yêu cầu bài toán (Input / Output)
- **Bối cảnh doanh nghiệp**: [Mô tả chi tiết 2-3 câu bối cảnh bài toán thực tế của doanh nghiệp...]
- **Dữ liệu đầu vào (Input)**: [Quy định rõ định dạng, kiểu dữ liệu và thông số đầu vào...]
- **Kết quả đầu ra (Output)**: [Quy định rõ kết quả in ra màn hình / console output hoặc cấu trúc dữ liệu trả về...]

### Bảng ví dụ minh họa Input/Output:
| Trường hợp (Case) | Dữ liệu đầu vào (Input) | Kết quả kỳ vọng (Expected Output) | Ghi chú nghiệp vụ |
| :--- | :--- | :--- | :--- |
| **Trường hợp 1 (Chuẩn)** | `[Input mẫu 1]` | `[Output mẫu 1]` | Xử lý luồng thành công. |
| **Trường hợp 2 (Ngoại lệ)** | `[Input mẫu 2]` | `[Output mẫu 2]` | Bắt lỗi và thông báo hợp lệ. |

## 3. Các bước thực hiện & Quy định kỹ thuật
- **Tài nguyên & Môi trường**: Thực thi trên môi trường `{tech_stack}`.
- **Yêu cầu kỹ thuật**:
  - Kết hợp sử dụng các cấu trúc điều khiển và cú pháp cốt lõi đã học trong Session.
  - Xử lý an toàn các trường hợp dữ liệu không hợp lệ hoặc biên.
  - Tuân thủ quy chuẩn đặt tên biến/hàm (`snake_case` / `camelCase`) và tổ chức mã nguồn rõ ràng.
  *(LƯU Ý: Học viên tự chủ động thiết kế giải thuật và cấu trúc chương trình. Không cung cấp mã nguồn gợi ý).*

## 4. Checklist đánh giá kết quả (Nghiệm thu)
- [ ] Xây dựng hoàn chỉnh chương trình đáp ứng đúng bối cảnh nghiệp vụ doanh nghiệp.
- [ ] Trả về kết quả Output chính xác theo đúng bảng ví dụ minh họa cho các trường hợp dữ liệu đầu vào.
- [ ] Bắt lỗi ngoại lệ và xử lý dữ liệu biên an toàn không gây crash chương trình.
- [ ] Mã nguồn đạt chuẩn Clean Code, đặt tên biến/hàm đúng quy chuẩn và có chú thích rõ ràng.
```

---

## 2. CODE & SCENARIO ADAPTATION BY TECH STACK

| Tech Stack Category | In-Memory Storage & Flow Control | Input/Output Presentation | Technical Constraints |
| :--- | :--- | :--- | :--- |
| **Python Core** (`python/core`) | `for`, `while`, `range()`, `break`/`continue`, `list`/`dict` | Console I/O, `input()`, `print()` | `snake_case`, PEP 8, native exceptions (`ValueError`). **NO FastAPI / NO HTTP status.** |
| **C / C++** (`c/cpp`) | `for`, `while`, `do-while`, `struct`, array | Standard I/O `scanf`/`printf`, `cin`/`cout` | Memory safety, pointer bounds, ANSI C / C++11. |
| **Java Core** (`java/core`) | `for`, `while`, `ArrayList`, `Scanner` | System console I/O | Clean OOP, camelCase/PascalCase, Java Code Conventions. |
| **JavaScript** (`javascript/web`) | `for`, `while`, array methods, DOM/CLI | Console log / Prompt I/O | ES6 standards, camelCase, `const`/`let`. |
