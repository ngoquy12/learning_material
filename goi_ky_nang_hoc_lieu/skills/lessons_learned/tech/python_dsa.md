---
title: Python cho cấu trúc dữ liệu và giải thuật (môn sau môn Python)
match: dsa, ctdl
---

- Phạm vi được dùng: toàn bộ kiến thức môn Python đã học trước (`list`, `tuple`, `dict`, `set` và các phương thức của chúng, hàm, `*args`, lambda, comprehension, exception, OOP gồm class, magic methods, `@property`, module chuẩn). Phạm vi cấm lấy từ đặc tả môn (các chủ đề của buổi sau và danh sách chủ đề đã chuyển sang môn khác). Các luật "chưa dạy thì không dùng" của `python.md` không áp dụng ở đây.
- Không dùng chú thích kiểu (type hints) nâng cao, `dataclass`, `typing.Protocol`, generics nếu môn Python chưa dạy; nếu dùng type hints đơn giản thì thống nhất trong cả môn.
- Số đo thời gian (`timeit`), giới hạn đệ quy (`sys.getrecursionlimit()` là 1000 trên CPython), bảng so sánh tốc độ lấy từ lần chạy thật bằng CPython rồi nhúng vào bài; không đo trong Pyodide. Dữ liệu bài học không cung cấp số đo thì đếm số bước, không nêu thời gian. Ghi rõ số đo phụ thuộc máy, so sánh theo tỉ lệ tăng khi n tăng, không theo giá trị tuyệt đối.
- Ví dụ trong sandbox Pyodide giữ nhỏ (n tối đa vài nghìn, đệ quy nông) để chạy nhanh trong trình duyệt.
- Cài đặt cấu trúc dữ liệu tự viết (DynamicArray, LinkedList, Stack, Queue, HashTable) theo OOP đã học: tên lớp `PascalCase`, phương thức `snake_case`, có `__len__` khi cần; báo lỗi bằng exception chuẩn (`IndexError`, `KeyError`, `ValueError`) với thông báo tiếng Việt.
- Kiểm thử bằng `pytest` (hàm `test_...`, `assert`); trường hợp biên tối thiểu: rỗng, một phần tử, phần tử trùng, đã sắp xếp hoặc đảo ngược, phần tử không tồn tại.
- Bảng băm minh họa dùng hàm băm dạy học cố định do bài tự định nghĩa (ví dụ `h * 31 + ord(ch)`), vì `hash()` của chuỗi đổi giữa các lần chạy; không in kết quả của `hash()` chuỗi làm đáp án.
- Bài chọn cấu trúc dữ liệu không khóa đáp án khi `list` cũng làm tốt; hoặc chỉ có một lựa chọn tốt nhất, hoặc chấp nhận mọi lựa chọn có lý.
- Phản biện mã do AI sinh: các lỗi điển hình nên dùng là `pop(0)` hoặc `in` trên list trong vòng lặp, `[[0]*n]*m`, sửa list khi đang duyệt, off-by-one trong tìm kiếm nhị phân, quên cập nhật `tail`, bỏ sót phần còn lại khi trộn hai dãy.
