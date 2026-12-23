---
name: practice_session_generator
description: Generate the exercise set of a practice (Thực hành / Luyện tập) session to the Rikkei Education standard - 5 runnable exercise packages from level 1 to level 5 (brief, rubric, starter, reference solution with pytest, teacher guide) that share one code base across the session, accepted by the exercise harness gate. Output language is 100% accented Vietnamese.
---

# Practice Session Generator Skill - Rikkei Education Standards

A practice session reuses the exercise package of `goi_ky_nang_hoc_lieu/skills/exercise_generator/SKILL.md`: the same JSON contract (`templates/prompts/exercise_package.j2`), the same pipeline rules (its `PIPELINE-RULES` block is appended to the prompt) and the same gate (`python -m core.harness verify "<session>/Bài tập/<N>_..." --kind exercise --runtime`). This file only fixes what is specific to a practice session. Code: `agents/creators/practice_package_creator.py`.

## 1. What a practice session contains

```
Bài tập/
  1_co_ban_1_<slug>/      de_bai_bai_tap.md, tieu_chi_cham_diem_ai.md, starter/
  2_co_ban_2_<slug>/
  3_nang_cao_1_<slug>/
  4_phan_tich_1_<slug>/
  5_sang_tao_1_<slug>/
  tai_lieu_giang_vien/
    dap_an_mau/bai_N/     reference solution + the same tests
    huong_dan_bai_N.md    teacher guide
    can_duyet_tay.md      only when a package still fails the gate after 3 attempts
```

| Bài | Nhãn | Cấu trúc gói (`pdf_level`) | Học viên làm gì |
| :--- | :--- | :--- | :--- |
| 1 | Cơ bản 1 | `co_ban` | Sửa mã có sẵn: starter chạy được nhưng có 2 đến 4 lỗi logic, một phần test đỏ |
| 2 | Cơ bản 2 | `chuyen_sau` | Hiện thực các hàm theo khung, quy tắc nêu rõ |
| 3 | Nâng cao 1 | `chuyen_sau` | Hiện thực kèm báo cáo phân tích đầu vào, đầu ra và trường hợp biên |
| 4 | Phân tích 1 | `phan_tich` | Đưa ít nhất 2 lời giải, so sánh theo 5 tiêu chí, chọn và cài đặt |
| 5 | Sáng tạo 1 | `sang_tao` | Nhu cầu mở: tự đặt yêu cầu, thiết kế module, sơ đồ luồng dữ liệu |

## 2. Rules specific to a practice session

- The PM column "Nội dung chi tiết" of the practice session lists its requirements (for example an exercise that checks an AI-produced analysis by measurement, or an AI-use level). They are mandatory for the set: requirement k goes to the exercises k, k+n, ... in round robin (`requirements_for`), and when a requirement asks to check or fix what an AI produced, the brief shows that AI output verbatim with its mistakes.
- The 5 exercises practise the theory session right before it (`latest theory session` in the PM). Nothing outside the allowed scope; nothing from later sessions.
- They are generated in order. Exercise N receives the reference solutions of exercises 1 to N-1 as BASE CODE and keeps their function names and signatures, so the class builds one small code base during the session.
- Course run with `--domain none`: no business domain is imposed; every exercise uses an everyday scenario that fits the session topic. The old practice generator rotated five fixed domains; that path is kept only for stacks without a test runner.
- Every package must pass the exercise gate with `--runtime` (the solution passes 100% of the tests, the starter still fails some), plus the identifier, scope and signature checks of `build_verified_package`.

## 3. Manual procedure

1. Read the PM rows of the practice session and of the theory session before it.
2. Write exercise 1 (legacy code with bugs), then 2 to 5, each time copying the shared helpers of earlier solutions verbatim.
3. Run the gate on each folder with `--runtime`; fix every error before handing the set out.

## Yêu cầu chung cho đề bài (chốt 2026-12-23)

- Đề trọng tâm, ngắn, dễ hiểu, gắn một công việc nghiệp vụ thực tế và đúng nội dung đã học; không vượt bài học.
- Tiêu đề chuyên nghiệp theo công việc cần làm; không chứa mã môn, số buổi, số bài.
- Mỗi bài có test case sinh viên tự chạy (hoặc bảng đầu vào và kết quả mong đợi khi môn không chạy được mã), trình bày thống nhất giữa các bài.

## Đặt tên bằng tiếng Anh (chốt 2026-12-23)

Biến, hàm, lớp, khóa JSON, tên tệp và tên thư mục đều là tiếng Anh có nghĩa, không dùng tiếng Việt kể cả không dấu (`totalPrice`, `exercise_brief.md`, `reading/`). Chữ hiển thị cho sinh viên vẫn là tiếng Việt có dấu. Bảng tên thư mục và tệp: `docs/ks26/KS26_AI_FIRST.md` mục 8; khi mục khác của skill này nêu tên tiếng Việt thì dùng tên trong bảng.
