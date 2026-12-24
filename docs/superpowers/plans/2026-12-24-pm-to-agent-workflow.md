# Kế hoạch: từ PM đến học liệu bằng agent

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Agent nhận một PM, dựng đặc tả môn, viết, kiểm và soát học liệu đợt 1 mà không cần khóa AI.

**Architecture:** `core/harness/pm_spec.py` đổi PM thành `course_spec.yaml`; `reviews.py` lưu kết quả soát; `briefing.py` gom thông tin PM cho mỗi việc. `planner`, `state`, `cli` dùng ba phần này khi đặc tả có `pm`. Skill `course_from_pm` điều phối.

**Tech Stack:** Python, pydantic, PyYAML, openpyxl (đã có trong dự án).

**Spec:** `docs/superpowers/specs/2026-12-24-pm-to-agent-workflow-design.md`

## Global Constraints

- Không gọi AI, không sửa `core/sandbox/`, không đổi `main.py`.
- Đặc tả không có `pm` cho kết quả như trước; ngoại lệ duy nhất: tệp khung rỗng là `missing`.
- Không ghi đè học liệu; `init --pm` chỉ ghi `course_spec.yaml` (và bản lưu `.bak` khi `--update`).
- Chữ hiển thị là tiếng Việt có dấu, không emoji; tên tệp và khóa bằng tiếng Anh.

## Review Focus

- PM có số buổi trùng, thiếu, dạng khoảng ("1-2"), hoặc chèn buổi mới giữa môn: kết quả soát cũ không được gán nhầm.
- `--update` sau khi người dùng đã sửa đặc tả bằng tay: không mất phần PM không ghi.
- Học liệu hoặc bài đọc đổi sau khi soát: không còn "done".
- Môn còn buổi chưa hỗ trợ: mã thoát không bao giờ là 0.
- Hai agent chạy `next` cùng lúc; đường dẫn dài trên Windows.

## Task 1: `init --pm` và đặc tả mở rộng

**Files:** tạo `core/harness/pm_spec.py`; sửa `course_spec.py`, `cli.py`, `cli/curriculum_parser.py`; test `tests/harness/test_pm_spec.py`.

**Produces:** `parse_all_sessions(path, sheet=None)`; `pm_sheet_names(path) -> (list, đang chọn)`; `init_from_pm(pm, course_dir=None, sheet=None, update=False) -> InitResult(path, sheet, written, changes, removed, questions, sessions)`; `CourseSpec.pm`; `SessionSpec/LessonSpec.id, title, title_en, details, expected_output, allowed, forbidden`; `missing_titles(spec, course_dir) -> list[str]`.

- [ ] Test: PM mẫu ra 9 buổi đúng loại, đủ phạm vi; PM dạng PTIT; trùng số buổi, trùng lesson, không có buổi thì báo lỗi và không ghi tệp; câu cần trả lời đúng buổi; cột vắng hoàn toàn chỉ một câu; chạy lại không `--update` không ghi; `--update` giữ `title_en`, `lab` thêm tay, loại buổi người dùng đã chọn, và `depends_on_sessions` khi chèn buổi.
- [ ] Cài đặt, chạy test, commit.

## Task 2: `next`, `status`

**Files:** tạo `core/harness/briefing.py`; sửa `planner.py`, `state.py`, `cli.py`; test `tests/harness/test_pm_next.py`.

**Produces:** mã việc theo số buổi, số lesson của PM; `StateSnapshot.unsupported`; mã thoát 4 (phần hỗ trợ xong, còn buổi chưa hỗ trợ); `next --only <tiền tố>`; `brief(spec, task_state) -> dict`.

- [ ] Test: còn tên trống thì `next` dừng; việc đầu là bài đọc; đi hết lesson này mới sang lesson sau; quiz đầu giờ chờ cả bài đọc buổi trước; đủ nội dung, chuẩn đầu ra, công nghệ, tệp kinh nghiệm, hồ sơ môn; không có phạm vi thì có danh sách đã học và chưa học; tệp khung mọi loại là `missing`.
- [ ] Cài đặt, chạy test, commit.

## Task 3: `review` và `export-quiz`

**Files:** tạo `core/harness/reviews.py`, `core/harness/quiz_export.py`; sửa `state.py`, `cli.py`, `registry.py`; test `tests/harness/test_reviews.py`, `tests/harness/test_quiz_export.py`.

**Produces:** `review <spec> <id> --result pass|fail|needs-person --by --note`; trạng thái `needs_review`, `review_failed`, `needs_person`; `export-quiz <quiz.json> [--balance]` cho quiz lesson và quiz buổi.

- [ ] Test: cổng không đạt thì không ghi được `pass`; học liệu, bài đọc hoặc thông tin PM đổi thì về `needs_review`; ba lần `fail` thành `needs_person`; đặc tả cũ không cần soát; tệp xuất ra qua cổng quiz thật.
- [ ] Cài đặt, chạy test, commit.

## Task 4: Skill và tài liệu

**Files:** tạo `goi_ky_nang_hoc_lieu/skills/course_from_pm/SKILL.md`, `.agents/workflows/course.md`; sửa hai bản `AGENTS.md` nguồn, `docs/harness.md`, `docs/ks26/README.md`, hai skill quiz, ghi chú ở đầu hai runbook IT301; chạy `sync_agent_entrypoints.py`.

- [ ] Chạy test đồng bộ và test skill, commit.

## Task 5: Kiểm cuối

- [ ] Toàn bộ test; đi hết quy trình từ PM mẫu trong thư mục tạm; một agent độc lập soát cả nhánh; sửa lỗi quan trọng kèm test.
- [ ] Thử thật với một lesson của PM thật: chờ người dùng gửi PM.
