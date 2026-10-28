# TÀI LIỆU HƯỚNG DẪN 04: BƯỚC 3 - SINH SLIDE DECK, QUIZ EXCEL VÀ BÀI TẬP VỀ NHÀ

## 1. Mục Đích
Tự động hóa sản xuất các tài nguyên phụ trợ giảng dạy hoàn chỉnh: Slide bài giảng PowerPoint (`.pptx`) và HTML, Bộ Quiz trắc nghiệm 45 câu Excel, và Bộ 16 bài tập về nhà phân tầng theo thang Bloom có rubric chấm điểm.

---

## 2. Slide Bài Giảng PowerPoint và HTML (`Slide bài giảng/`)
- Tự động tạo bộ Slide bài giảng chính thức định dạng **PowerPoint (`Slide_Bai_Giang_Session_XX.pptx`)** và **HTML tương tác (`slides.html`)**. `slides.html` được dựng từ `outline_bai_giang.md` vào khung `skills/slide_html/reference/slides_frame.html` (không dựng từ trang Visualizer) và ghi ở `Bài giảng trên lớp/`; chưa có dàn ý thì bước này báo lỗi thay vì ghi bản thay thế. Cổng `slide_html` của `python -m core.harness verify` nghiệm thu tệp này.
- Tuân thủ nghiêm ngặt nguyên tắc **3-30-300 Typography** (tối đa 3 ý/slide, 30 chữ/ý, font size >= 18px), Card Color Coding hiện đại, Bento Grid, và không chứa emoji.
- Tự động sinh file **`outline_bai_giang.md`** hỗ trợ giảng viên lên lớp với kịch bản chi tiết và phân bổ thời gian.
- Xuất file **`slide_deck_review_report.md`** đánh giá kiểm định chất lượng slide.

---

## 3. Bộ Quiz Đầu Giờ và Cuối Giờ (45 Câu Excel `.xlsx`)
- **Quiz Đầu Giờ (Entrance Quiz)**: 45 câu trắc nghiệm (30 câu ôn tập kiến thức Session cũ + 15 câu gợi mở chủ đề mới).
- **Quiz Cuối Giờ (Exit Quiz)**: 45 câu trắc nghiệm (100% câu hỏi mới) củng cố toàn bộ trọng tâm bài học vừa học.
- Tuân thủ **9 nguyên tắc sư phạm Quizz**: Không hỏi lý thuyết suông, 100% tình huống thực tế, 4 đáp án đồng đều độ dài, phân bổ ngẫu nhiên đáp án đúng.
- Mỗi bộ gồm một tệp `.md` và một tệp `.xlsx`. Buổi đầu tiên của môn (không có bài trước) chỉ sinh bộ cuối giờ.
- Xuất bản tệp Excel chuẩn định dạng LMS:
  - `Session XX._Quizz_Dau_Gio_*.xlsx`
  - `Session XX._Quizz_Cuoi_Gio_*.xlsx`

---

## 4. Bộ Bài Tập Về Nhà 16 Thư Mục và Rubric Chấm Điểm (`Bài tập/`)
Bộ bài tập gồm **15 bài theo cấp độ và 1 bài tổng hợp trên lớp** (16 thư mục con, không có bài thứ 17), kèm file tiêu chí chấm điểm tổng hợp ở thư mục gốc:
- **`tieu_chi_danh_gia.md`**: Bảng Rubric 100 điểm phân bổ theo 5 tiêu chuẩn đánh giá.
- **16 Thư mục bài tập**:
  - `1_co_ban_1_...` đến `6_co_ban_6_...`: Bài tập đọc mã cũ, tìm lỗi cú pháp và logic (Debugging).
  - `7_nang_cao_1_...` đến `9_nang_cao_3_...`: Bài tập xử lý nghiệp vụ thực tế.
  - `10_phan_tich_1_...` đến `12_phan_tich_3_...`: Bài tập phân tích, so sánh ít nhất hai giải pháp.
  - `13_sang_tao_1_...` đến `15_sang_tao_3_...`: Mini project thiết kế module hoàn chỉnh (quyền tự chủ tối đa cho học viên).
  - `16_tong_hop_demo_giang_vien_tren_lop`: Bài tập tổng hợp live-coding trên lớp.
- Mỗi thư mục con bao gồm 2 file Markdown chuẩn hóa: `de_bai_bai_tap.md` và `tieu_chi_cham_diem_ai.md`; bài 1 đến 15 của môn có bộ chạy test còn có `starter/`, đáp án mẫu và hướng dẫn nằm ở `tai_lieu_giang_vien/`.
- Mỗi buổi có thêm MỘT tệp `Bài thực hành/lab_guide.md` (bước `--parts practical_lab`), không còn bài thực hành theo từng lesson.
