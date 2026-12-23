---
name: mini_project_generator
description: Generate the in-class mini project package of a course session to the Rikkei Education standard - one project that integrates the sessions so far, a 6-section Vietnamese brief, a 100-point rubric, a runnable starter with public pytest tests, a reference solution, hidden tests and a grading guide, accepted by the mini_project harness gate. Output language is 100% accented Vietnamese.
---

# Mini Project Generator Skill - Rikkei Education Standards

This file has two readers. The block between the `PIPELINE-RULES` markers (section 2) is the rule set the pipeline loads into `templates/prompts/mini_project_package.j2` through `core/prompts.py`. Everything outside the block is the procedure for a human operator or for Claude writing a package by hand. The acceptance authority is the gate `python -m core.harness verify "<session>/Mini project" --kind mini_project --runtime` (`core/harness/gates/mini_project.py`).

---

## 1. What a package is

```
Mini project/
  de_bai_mini_project.md          đề cho học viên (6 mục ###)
  tieu_chi_cham_diem_ai.md        tiêu chí chấm, mục chính tổng 100 điểm + 1 mục điểm cộng
  starter/                        khung mã (raise NotImplementedError) + tests/test_public.py
  tai_lieu_giang_vien/
    dap_an_mau/                   dự án hoàn chỉnh + cùng tests/test_public.py
    test_an/tests/test_hidden.py  test ẩn để chấm
    huong_dan_cham.md             hướng dẫn chấm
```

The pipeline builds it with `agents/creators/mini_project_creator.py`: generate -> write to a scratch folder -> run the gate (static + pytest) -> send the concrete errors back to the model, at most 3 attempts. A package still failing after 3 attempts is written with `tai_lieu_giang_vien/can_duyet_tay.md`.

## 2. Pipeline rules

<!-- PIPELINE-RULES:BEGIN -->
- Write every student-facing field (title, objectives, context, features, constraints, questions, milestones, submission, rubric, guide) in 100% accented Vietnamese, without emoji. Code identifiers are English snake_case (classes PascalCase); code comments, docstrings and printed messages are accented Vietnamese.
- One project for the whole session. It integrates the topics of the sessions listed as covered and asks the student to choose and justify the data structure of each part. It stays inside the allowed scope; starter and solution never use a construct of the forbidden scope.
- Closed WHAT, open HOW: each feature states the observable behaviour (inputs, outputs, errors to raise) and never the algorithm or the construct to use.
- The brief has EXACTLY 6 level-3 headings, in this order: "1. Mục tiêu", "2. Bối cảnh & Vấn đề", "3. Yêu cầu chức năng", "4. Lựa chọn cấu trúc dữ liệu", "5. Kế hoạch thực hiện", "6. Yêu cầu nộp bài". The system renders them from the JSON fields; the brief holds no rubric table.
- Features: 4 to 7 features, each mapped to one module. Constraints: 2 to 5, including the maximum complexity of the main operations.
- Data structure questions: 3 to 5 questions the student answers in README.md (which structure for which part, why, the complexity of the main operations, one alternative rejected and why).
- Milestones: 3 to 5 checkpoints covering the whole session length, each with a deliverable that can be checked (tests passing, README section written).
- Tests: `tests/test_public.py` has 6 to 12 independent tests of public behaviour; it is identical in starter and solution. `tests/test_hidden.py` has 8 to 15 other tests (other names) on edge cases and on how the modules work together. The solution passes 100% of public plus hidden tests; the starter fails the public tests.
- Rubric (separate file): `####` sections, main sections sum EXACTLY 100 points: automatic tests 40 to 50, data structure choice and README answers 15 to 25, edge cases and error handling 10 to 20, code quality 10, submission and commit history 5 to 10. Add EXACTLY one bonus section of at most 10 points, counted outside the 100.
- Submission: repository folder `[Tên Lớp]_[Môn Học]_SessionXX_MiniProject`, README.md with the answers of section 4, at least 5 commits that follow the milestones.
- Never write square-bracket tags such as [NOTE] or [TIP]; use plain labels like "Lưu ý:". Never write words or lines in ALL CAPS of 10 or more letters outside code.
- Banned words: {{BANNED_WORDS}}. Banned fluff: {{BANNED_PHRASES}}.
- The PM requirements of the session (given in the prompt) are mandatory: every deliverable they name (for example an AI review log, a table of structures and complexities) appears in the submission field and has a rubric item; the AI-use level they set for each part is stated in the brief.
- The starter never imports, instantiates or names the structure the student must choose for a part (no ready-made `deque`, no pre-wired class); it only defines the public classes and functions with `raise NotImplementedError`. Library parts built in earlier practice sessions are reused, not replaced by a built-in.
- The brief states every return key, error message and counting rule that a public or hidden test checks.
<!-- PIPELINE-RULES:END -->

## 3. Manual procedure

1. Read the PM row of the session (title, allowed scope, forbidden scope, tech stack convention) and the titles of the sessions covered.
2. Pick one problem whose parts need different structures, so that the data structure choice is a real decision.
3. Write the solution first, then the public and hidden tests, then derive the starter by replacing bodies with `raise NotImplementedError`.
4. Run the gate with `--runtime` and fix every error before handing the package out.

## Yêu cầu chung cho đề bài (chốt 2026-12-23)

- Đề trọng tâm, ngắn, dễ hiểu, gắn một công việc nghiệp vụ thực tế và đúng nội dung đã học; không vượt bài học.
- Tiêu đề chuyên nghiệp theo công việc cần làm; không chứa mã môn, số buổi, số bài.
- Mỗi bài có test case sinh viên tự chạy (hoặc bảng đầu vào và kết quả mong đợi khi môn không chạy được mã), trình bày thống nhất giữa các bài.

## Đặt tên bằng tiếng Anh (chốt 2026-12-23)

Biến, hàm, lớp, khóa JSON, tên tệp và tên thư mục đều là tiếng Anh có nghĩa, không dùng tiếng Việt kể cả không dấu (`totalPrice`, `exercise_brief.md`, `reading/`). Chữ hiển thị cho sinh viên vẫn là tiếng Việt có dấu. Bảng tên thư mục và tệp: `docs/ks26/KS26_AI_FIRST.md` mục 8; khi mục khác của skill này nêu tên tiếng Việt thì dùng tên trong bảng.
