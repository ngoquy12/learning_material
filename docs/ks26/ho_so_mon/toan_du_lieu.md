# Hồ sơ: Toán và dữ liệu ứng dụng

Trạng thái: **Bản nháp**, chưa có lesson thử. Dùng cho: IT-302 (vector, ma trận, dot product, cosine similarity, thống kê mô tả, trực quan hóa dữ liệu).

## 1. Khối nội dung
- Công thức (hiển thị riêng một dòng hoặc trong câu), ví dụ tính tay từng bước với số nhỏ, mã Python (`numpy`, `pandas`, `matplotlib`) để kiểm lại phép tính, biểu đồ, bảng dữ liệu nhỏ.
- Mỗi công thức có một ví dụ số cụ thể ngay sau; không chứng minh hình thức (sinh viên trung bình).

## 2. Khung chạy
- Pyodide có sẵn `numpy`, `pandas`, `matplotlib`; dữ liệu nhỏ (vài chục dòng). Biểu đồ trong khung chạy: kiểm tra Pyodide hiển thị được trước khi dùng, nếu không thì dùng ảnh tĩnh sinh từ CPython.

## 3. Kiểm chứng
- Mọi phép tính tay đối chiếu với `numpy` chạy bằng CPython; làm tròn ghi rõ số chữ số.
- Biểu đồ trên trang và trong video sinh từ cùng dữ liệu đã chạy thật.

## 4. Thời gian đọc
- Đề xuất: một dòng công thức hiển thị tính như một dòng mã (công thức đọc chậm hơn văn bản). Cần bổ sung vào `dem_thoi_luong.py` khi có lesson thử (khối `$$...$$`).

## 5. Bộ hình video
- Cần thư viện mới `engine/src/lib/math.tsx`: công thức (KaTeX hoặc chữ dựng sẵn), vector trên mặt phẳng, ma trận có tô ô, phép nhân từng bước, biểu đồ cột và phân phối. `CompareBars`, `GrowthChart` dùng lại được.
- Lời đọc: đọc công thức bằng lời ("tích vô hướng của a và b bằng…"), không đọc ký hiệu.

## 6. Phản biện AI
- Thay "mã do AI sinh" bằng "lời giải do AI sinh": sai chiều ma trận khi nhân, nhầm phương sai mẫu và tổng thể, chuẩn hóa sai, cosine similarity quên chia độ dài, kết luận vượt dữ liệu (tương quan thành nhân quả), biểu đồ đánh lừa (trục không bắt đầu từ 0).
- Sinh viên làm lộ lỗi bằng tính lại với số nhỏ và `numpy`, ghi nhật ký giữ – sửa – loại bỏ.

## 7. Thực hành
- Notebook hoặc tệp `.py` có hàm cần viết và `assert` so với `numpy.allclose`; bộ kiểm tra ẩn dùng dung sai số thực.

## 8. Kinh nghiệm theo công nghệ
- Chưa có nhóm B; mở nhóm mới (ví dụ B10 Toán và dữ liệu với Python) sau lesson thử.

## Việc cần làm trước lesson thử
- Bộ dựng bài đọc hiển thị công thức (KaTeX, nhúng tại chỗ, không tải mạng lúc chạy nếu được).
- Slide: khối công thức theo hệ thiết kế KS26.
- Video: `lib/math.tsx` với thành phần công thức và ma trận.
- `dem_thoi_luong.py`: đếm dòng công thức.
