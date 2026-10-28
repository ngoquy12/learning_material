# TÀI LIỆU HƯỚNG DẪN 03: BƯỚC 2 - SINH BÀI ĐỌC HTML

## 1. Mục Đích
Tạo ra các tệp bài đọc `reading.html` theo chuẩn giao diện nền sáng hiện đại, tích hợp trình chạy Python trực tiếp trên trình duyệt (Pyodide Wasm Sandbox), sơ đồ Mermaid và các câu hỏi tự đánh giá (Interactive Self-Test).

---

## 2. Các Tiêu Chuẩn Bắt Buộc Của Bài Đọc (`reading.html`)

1. **Giao Diện Nền Sáng và Typography**:
   - Sử dụng font chữ Inter và Montserrat cao cấp.
   - Màu sắc chủ đạo: Đỏ thương hiệu Rikkei (`#be111c`).
2. **Trình Chạy Code Trực Tiếp (Pyodide Wasm Sandbox)**:
   - Cho phép học viên thực thi mã nguồn trực tiếp trên trình duyệt mà không cần cài đặt runtime.
3. **High-Contrast Code Trackers**:
   - Dòng highlight code sử dụng nền tương phản rõ ràng và chữ đậm nổi bật 100%.
4. **Căn Trái Tuyệt Đối Cho Self-Test Accordion (.selftest-question)**:
   - Các câu hỏi và đáp án tự kiểm tra bắt buộc sử dụng `text-align: left !important;` và `justify-content: flex-start !important;`.
5. **Tiếng Việt Có Dấu Nghiêm Ngặt**:
   - Tất cả văn bản, nhãn SVG, node Mermaid phải dùng đúng dấu tiếng Việt (NFC Unicode).

---

## 3. Nghiệm thu
`python -m core.harness verify "<Lesson>/Bài đọc/reading.html" --kind reading` chạy cổng bài đọc (cấu trúc 5 mục, từ cấm, emoji, ngân sách từ). Trang tổng hợp bài đọc cả buổi (`reading_all.html`) đã bị gỡ, không còn được sinh.
