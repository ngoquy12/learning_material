# Hồ sơ: Thuật toán với Python

Trạng thái: **Đã kiểm chứng** qua IT-301 Session 01-09 (2026-10-28 đến 2026-11-05). Dùng cho: IT-301, IT-401 và môn khác dạy cấu trúc dữ liệu, thuật toán bằng Python.

## 1. Khối nội dung
- Mã Python chạy được (khung chạy), mã tĩnh kèm kết quả, mã sai (`<!-- bad -->`) ở Mục 4, bảng số liệu đo thật, mô phỏng thuật toán ở mục 2.4.
- Mã luôn nằm trong khối `python`; khối `text` chỉ dùng cho kết quả in ra.

## 2. Khung chạy
- Pyodide v0.25 trong bài đọc; dữ liệu nhỏ (n tối đa vài nghìn, đệ quy nông). Tối đa 3 khung chạy mỗi bài; phần dùng lại đặt trong "mã chuẩn bị sẵn" (`prelude-id`, `prelude=`), bộ dựng giữ cả `def`, `class` và decorator.

## 3. Kiểm chứng
- Chạy thật mọi đoạn mã bằng CPython; mã hợp Python 3.10 trở lên (máy phòng lab có 3.10).
- Số đo `timeit`, `sys.getsizeof`, giới hạn đệ quy lấy từ CPython thật, ghi máy và phiên bản; so tỉ lệ khi n gấp đôi, không so giá trị tuyệt đối; không đo trong Pyodide.
- Thông báo lỗi khác nhau giữa các phiên bản Python thì không hỏi nguyên văn trong quiz.

## 4. Thời gian đọc
- `dem_thoi_luong.py` mặc định: từ văn bản / 150 + dòng mã / 20 + 0,5 phút mỗi khung chạy + 2 phút mô phỏng; ≤ 15 phút.
- Bài tự cài một lớp (DynamicArray, LinkedList) dài mã: rút văn bản, chuyển ví dụ phụ thành bảng kết quả hoặc câu ví dụ trong dòng.

## 5. Bộ hình video (`engine/src/lib/dsa.tsx`)
`ArrayTrace`, `VarPanel`, `GrowthChart`, `CompareBars`, `HalvingSteps`, `NestedGrid`, `MemoryRow`, `CallStack`, `RecursionTree`, `CapacityArray`, `ShiftArray`, `LinkedChain`, `StackPile`, `QueueLine`. IT-401 cần thêm cây và đồ thị (viết vào cùng tệp theo cùng phong cách).

## 6. Phản biện mã AI
- Chi phí ẩn: `pop(0)`, `insert(0, ...)`, `in`/`remove` trên list trong vòng lặp, `a = a + [x]`, cắt lát lặp lại.
- Sai biên: thiếu hoặc sai trường hợp cơ sở, không tiến về cơ sở, quên `return`; quên cập nhật `tail`, `prev`; xóa trúng `head`; off-by-one; `[[0]*n]*m`; sửa list khi đang duyệt.
- Sinh viên làm lộ lỗi bằng test biên (pytest) hoặc đo `timeit` với n gấp đôi; bộ kiểm tra ẩn so tỉ lệ thời gian với ngưỡng an toàn, không phụ thuộc máy.

## 7. Thực hành
- pytest mức tối thiểu: hàm `test_...`, `assert`, `pytest -q`, `-k`, `--tb=line`; kiểm báo lỗi bằng `try` / `assert False` / `except` khi chưa dạy `pytest.raises`.
- Bộ kiểm tra ẩn, `cham_test_bien.py` chạy test biên của sinh viên trên các bản cài lỗi; phòng lab cài sẵn pytest.

## 7A. Hackathon
- Đề lập trình trên starter-kit Python theo `hackathon_exam_generator` Phần B (B2-B5): phân tích độ phức tạp (chấm tay), hoàn thiện cấu trúc đúng API, ứng dụng nghiệp vụ, đệ quy viết và sửa, viết test biên bắt bản đột biến, phản biện mã "do AI sinh" ở mức đọc (AI-0). Ví dụ: IT-301 Session 12 đề 01 (BookNest).

## 8. Kinh nghiệm theo công nghệ
- `lessons_learned` B9 (Python cho CTDL & GT).

## Ví dụ đã duyệt
- Bài đọc, video: IT-301 Session 01-09 trên `Desktop/KS26_hoc_lieu/IT-301 CTDL GT/`; slide: `goi_ky_nang_hoc_lieu/skills/slide_html/reference/vi_du_IT301_S01/`; video: `goi_ky_nang_hoc_lieu/skills/video_generator/reference/vi_du_IT301_L01/`.
