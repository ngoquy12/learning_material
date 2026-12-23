---
title: Ngôn ngữ C (C11 cơ bản, GCC)
match: c, c11, gcc
---

- Bài khai báo biến chỉ dùng khai báo và gán đơn giản (`int`, `float`, `char`), không tự định nghĩa hàm, không `if`/`switch`, không vòng lặp.
- Bài `printf()`/`scanf()` không nhắc "hàm", "toán tử" (kể cả khi giải thích `&`) hay vòng lặp. Bài giới thiệu C chỉ mô tả `main()` là điểm khởi chạy và `printf()` là câu lệnh in; không dùng các thuật ngữ "hàm", "toán tử", "kiểu dữ liệu" chưa học.
- Bài toán tử logic (`&&`, `||`, `!`) trước bài rẽ nhánh: không dùng từ "điều kiện"; dùng "biểu thức logic", "tiêu chuẩn", "giá trị đúng/sai (1/0)". Bài toán tử so sánh gán kết quả vào biến `int` (0 hoặc 1), không dùng `if/else`, `&&`, `||`.
- Bài vòng lặp `break`/`continue` chỉ thao tác biến đơn trong `main()`, không mảng, không hàm tự định nghĩa.
- Nhập mảng bằng vòng lặp `for` truyền đúng địa chỉ `&array[i]` vào `scanf()`.
- Khai báo `char a[N] = "..."`: phần tử còn lại tự gán `'\0'` theo C99/C11; chỉ mảng không khởi tạo (`char a[N];`) mới chứa giá trị rác.
- Bài `fgets()` và bộ đệm bàn phím: dùng "Lưu ý thực tế", "Các lỗi thường gặp", không dùng "hàm" khi bài chưa dạy. Bài nhập xuất mảng struct không đưa dọn bộ đệm hay hàm tự định nghĩa vào nếu ngoài phạm vi; định dạng cột bằng `%-Ns`, `%-N.2f`.
- Bài mảng: khối trực quan từng bước cho thấy `index` và giá trị phần tử thay đổi qua từng bước; không thêm ô nhập hay điều khiển khác.
- Mã theo quy ước của `core/code_style.py`: thụt lề 4 khoảng trắng, `snake_case`.
