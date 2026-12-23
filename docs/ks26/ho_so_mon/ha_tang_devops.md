# Hồ sơ: Hạ tầng và DevOps

Trạng thái: **Bản nháp**, chưa có lesson thử. Dùng cho: IT-404 (container, cấu hình, secrets, CI/CD, hạ tầng đám mây).

## 1. Khối nội dung
- Lệnh terminal, tệp cấu hình (Dockerfile, compose, YAML của CI), sơ đồ kiến trúc dịch vụ, kết quả lệnh ghi lại.

## 2. Khung chạy
- Không có khung chạy trong trình duyệt (R11 của `reading_generator`): dùng khối lệnh tĩnh kèm kết quả ghi lại; mô phỏng ở mục 2.4 mô tả luồng (build, run, deploy) bằng JavaScript.

## 3. Kiểm chứng
- Chạy thật mọi lệnh trong container hoặc máy kiểm thử, ghi phiên bản Docker, hệ điều hành; không đưa secrets thật vào học liệu.

## 4. Thời gian đọc
- Dòng lệnh và dòng cấu hình tính như dòng mã.

## 5. Bộ hình video
- Dùng chung `lib/flow.tsx` (khi có) cho sơ đồ dịch vụ và pipeline; `CodeView` cho Dockerfile, YAML.

## 6. Phản biện AI
- Mẫu lỗi: secrets trong image hoặc mã, image chạy quyền root, không ghim phiên bản, thiếu healthcheck, CI không chạy test trước khi deploy, dữ liệu mất khi container khởi động lại.

## 7. Thực hành
- Kiểm bằng lệnh và script kiểm tra trạng thái (container chạy, cổng mở, pipeline xanh).

## 8. Kinh nghiệm theo công nghệ
- `lessons_learned` B8 (Docker, DevOps).

## Việc cần làm trước lesson thử
- Chốt môi trường lab (Docker cục bộ hay máy ảo), dịch vụ CI dùng cho bài.
