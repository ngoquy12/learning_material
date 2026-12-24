# Tài liệu chuẩn chương trình KS26

Thư mục này là bộ tài liệu chuẩn KS26 (AI-first, bốn mức AI), áp cho mọi môn. Phần đã chuyển: bài đọc, câu hỏi bài đọc, quiz lesson, quiz đầu giờ và cuối giờ. Slide, lab, bài tập, mini project, video và đề thi chuyển ở đợt 2 và 3, tới lúc đó vẫn theo skill của từng loại.

Khi tài liệu ở đây khác với `.agents/AGENTS.md` hoặc `docs/quy_chuan_chi_tiet.md` ở phần đã chuyển, tài liệu ở đây thắng.

## Danh sách tệp

| Tệp hoặc thư mục | Nội dung |
|---|---|
| `KS26_AI_FIRST.md` | Nguồn duy nhất cho điểm khác biệt KS26: bốn mức AI, khối "Học cùng AI", phân tầng Bắt buộc / Nâng cao, bài phản biện mã AI, khung code chỉ có chữ ký, bộ bài tập mặc định, bộ tài nguyên theo loại buổi, nơi chạy kiểm chứng |
| `KS26_DESIGN_SYSTEM.md` | Hệ thiết kế dùng chung cho slide, bài đọc và video của môn KS26 (phông, màu, thành phần) |
| `ho_so_mon/` | Hồ sơ theo nhóm môn: `thuat_toan_python`, `toan_du_lieu`, `ung_dung_ai_llm`, `ha_tang_devops`, và `README.md` giải thích cách dùng |
| `vi_du_dac_ta_mon/` | Đặc tả môn mẫu và ví dụ: `mau_dac_ta_mon_KS26.md` (khuôn), `course_spec_it301.md`, `course_spec_node.md`, `course_spec_react.md`, cùng các brief bài đọc và bài tập của hai môn Node và React |
| `mau/` | Mẫu tham chiếu: `reading.html`, `reading_ks26.html`, `slide_template.html`, `SLIDE TEMPLATE.pptx`, `reading_master.html.j2`, `classroom_lecture.html.j2`, `PM_Template_Standard.xlsx`. Chỉ dùng để tham khảo, mã dự án không nạp trực tiếp |
| `KHAC_BIET_TAI_LIEU_CHUNG.md` | Bảng so sánh các tài liệu chuẩn chung của gói KS26 với tài liệu cùng tên của dự án, kèm đề xuất để người dùng duyệt |

## Skill đi kèm

- `goi_ky_nang_hoc_lieu/skills/video_generator/`: dựng video bài học (giọng đọc tổng hợp và cảnh Remotion) cho môn KS26.
- `goi_ky_nang_hoc_lieu/skills/hackathon_exam_generator/`: ra đề Hackathon và thi cuối môn cho môn KS26.

Hai skill này cần công cụ ngoài cài trên máy người dùng (xem phần đầu `SKILL.md` của từng skill). Các skill khác của dự án đọc tài liệu trong thư mục này theo chỉ dẫn trong từng `SKILL.md`.
