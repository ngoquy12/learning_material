# Hồ sơ: Ứng dụng AI, LLM và Agent

Trạng thái: **Bản nháp**, chưa có lesson thử. Dùng cho: IT-303 (học máy ứng dụng), IT-304 (RAG, LLM), IT-402 (Agent, MCP), IT-403 (đa tác nhân), IT-501 (vận hành, đánh giá, chi phí), IT-502 (bảo mật Agentic AI).

## 1. Khối nội dung
- Mã Python gọi thư viện hoặc API, cấu hình (prompt, tham số model, JSON schema của tool), sơ đồ luồng xử lý (pipeline, agent loop), bảng chỉ số đánh giá, đoạn hội thoại mẫu.
- **Kết quả ghi lại từ lần chạy thật**: mã tĩnh kèm kết quả đã chạy, ghi model, phiên bản, ngày chạy, tham số (temperature, seed nếu có).

## 2. Khung chạy
- Phần lớn không chạy được trong trình duyệt (model lớn, khóa API, chi phí). Chỉ dùng khung chạy cho phần thuần Python nhỏ (chia đoạn văn bản, tính cosine trên vector có sẵn, chấm điểm eval trên dữ liệu ghi sẵn). Phần còn lại dùng kết quả ghi lại.

## 3. Kiểm chứng
- Kết quả không cố định: chạy nhiều lần, ghi khoảng dao động; câu hỏi và quiz chỉ dựa vào tính chất ổn định (định dạng, có trích dẫn hay không, điểm eval vượt ngưỡng), không dựa vào câu chữ cụ thể của model.
- Ghi rõ chi phí (token, tiền) và thời gian chờ của lần chạy; không đưa khóa API vào học liệu.
- Model và API thay đổi theo thời gian: đặc tả môn ghi phiên bản đã dùng và ngày kiểm.

## 4. Thời gian đọc
- Dòng cấu hình và prompt tính như dòng mã; đoạn hội thoại mẫu tính như văn bản. Kết quả ghi lại tính như mã tĩnh.

## 5. Bộ hình video
- Cần thư viện mới `engine/src/lib/flow.tsx`: sơ đồ luồng có bước sáng dần, khung hội thoại, bảng chỉ số, thanh chi phí. `CodeView`, `CompareBars`, `VarPanel` dùng lại được.

## 6. Phản biện AI
- Mẫu lỗi: rò rỉ dữ liệu giữa tập huấn luyện và kiểm tra, chọn chỉ số sai cho bài toán (accuracy trên dữ liệu lệch), không có baseline, chunk quá to hoặc mất ngữ cảnh, trả lời không có trích dẫn, prompt injection qua tài liệu, tool thiếu kiểm tra quyền, vòng lặp agent không giới hạn bước, không đo chi phí.
- Sinh viên làm lộ lỗi bằng bộ eval nhỏ, test với đầu vào xấu, đọc log và đo token; ghi nhật ký giữ – sửa – loại bỏ.

## 7. Thực hành
- Môi trường chạy ở máy sinh viên hoặc máy phòng lab (thư viện, khóa API hoặc model chạy cục bộ) phải chốt trong đặc tả môn trước khi viết lab. Bộ kiểm tra ẩn dùng eval có ngưỡng và kiểm tra cấu trúc kết quả, không so nguyên văn.

## 8. Kinh nghiệm theo công nghệ
- Chưa có nhóm B; mở nhóm mới sau lesson thử (ví dụ B11 LLM và Agent).

## Việc cần làm trước lesson thử
- Bộ dựng bài đọc: khối "kết quả ghi lại" có nhãn model, ngày chạy.
- Video: `lib/flow.tsx`.
- Chốt môi trường chạy cho lab và cách cấp khóa API hoặc model cục bộ.
