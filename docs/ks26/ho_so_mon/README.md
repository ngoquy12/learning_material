# Hồ sơ nhóm môn (tầng 2 của chuẩn KS26)

Chuẩn KS26 chia làm ba tầng. Khi các tầng nói khác nhau, tầng hẹp hơn thắng tầng rộng hơn trong phạm vi của nó, nhưng không được bỏ một yêu cầu bắt buộc của tầng trên.

| Tầng | Tệp | Nội dung | Thay đổi khi |
|---|---|---|---|
| 1. Chuẩn KS26 chung | `docs/ks26/KS26_AI_FIRST.md`, `docs/ks26/KS26_DESIGN_SYSTEM.md` | Bốn mức AI, ngân sách tự học, cấu trúc bài đọc, lab hai tầng, bài phản biện mã AI, slide trên lớp, video, quiz, hệ thiết kế | Chương trình KS26 đổi quy định |
| 2. Hồ sơ nhóm môn | `docs/ks26/ho_so_mon/<ten>.md` | Những gì phụ thuộc loại kiến thức: loại khối nội dung, khung chạy, cách kiểm chứng, bộ hình video, mẫu lỗi cho phản biện AI, cách tính thời gian đọc, kinh nghiệm theo công nghệ | Mở một nhóm môn mới, hoặc lesson thử rút ra luật mới |
| 3. Đặc tả môn | `docs/ks26/vi_du_dac_ta_mon/course_spec_<ma>.md` | Phạm vi từng session và lesson, phạm vi cấm, phiên bản công nghệ, bối cảnh nghiệp vụ, API thống nhất, ngân sách từng buổi | Mỗi lần sản xuất thêm session |

## Danh sách hồ sơ

| Hồ sơ | Môn KS26 | Trạng thái |
|---|---|---|
| `thuat_toan_python.md` | IT-301, IT-401 | **Đã kiểm chứng** qua IT-301 Session 01-09 |
| `toan_du_lieu.md` | IT-302 | Bản nháp, cần lesson thử |
| `ung_dung_ai_llm.md` | IT-303, IT-304, IT-402, IT-403, IT-501, IT-502 | Bản nháp, cần lesson thử |
| `ha_tang_devops.md` | IT-404 | Bản nháp, cần lesson thử |

Môn IT-1xx, IT-2xx đã sản xuất trước KS26 bằng gói gốc; khi làm lại theo KS26 thì chọn hồ sơ gần nhất hoặc lập hồ sơ mới theo mẫu dưới.

## Mỗi hồ sơ trả lời đủ 8 câu

1. **Khối nội dung:** bài đọc, slide, video gồm những loại khối nào (mã chạy được, mã tĩnh, công thức, sơ đồ, bảng số liệu, kết quả ghi lại từ lần chạy thật, lệnh terminal).
2. **Khung chạy trong bài đọc:** có hay không, chạy bằng gì (Pyodide, JavaScript, AlaSQL), giới hạn cỡ dữ liệu.
3. **Kiểm chứng:** chạy bằng gì, so cái gì, ghi lại máy và phiên bản thế nào; kết quả không cố định (LLM, ngẫu nhiên) thì kiểm thế nào.
4. **Thời gian đọc:** các khối đặc thù được tính thế nào trong `dem_thoi_luong.py`.
5. **Bộ hình video:** thư viện thành phần trong `engine/src/lib/` dùng cho nhóm môn này.
6. **Phản biện mã AI (AI-2):** mẫu lỗi điển hình để cài vào "mã do AI sinh", cách sinh viên làm lộ lỗi (test, đo, eval).
7. **Thực hành:** công cụ kiểm thử, bộ kiểm tra ẩn, cách chấm.
8. **Kinh nghiệm theo công nghệ:** trỏ tới nhóm B của `goi_ky_nang_hoc_lieu/skills/lessons_learned/SKILL.md`.

## Mở một nhóm môn mới

1. Chọn hồ sơ; nếu chưa có thì chép hồ sơ gần nhất, ghi trạng thái "Bản nháp".
2. Viết đặc tả môn theo `docs/ks26/vi_du_dac_ta_mon/mau_dac_ta_mon_KS26.md`, ghi dòng `ho_so: <ten>`.
3. Hồ sơ còn là bản nháp: làm **một lesson thử** đủ bộ (bài đọc, câu hỏi, quiz, video, slide một buổi) trước khi chạy hàng loạt. Người duyệt xem, sửa, rồi ghi luật rút ra vào hồ sơ (và vào `lessons_learned` nếu là luật chung). Làm xong mục "Việc cần làm trước lesson thử" của hồ sơ.
4. Khi lesson thử đạt, đổi trạng thái hồ sơ thành "Đã kiểm chứng" và ghi môn, session đã dùng.
