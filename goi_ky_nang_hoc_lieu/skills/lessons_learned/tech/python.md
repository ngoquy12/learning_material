---
title: Python (core, 3.x)
match: python, py, pyodide
---

Phạm vi: các luật "chưa dạy thì không dùng" trong mục này (ví dụ chưa dùng `insert`, `pop`, `remove`) dành cho môn Python nhập môn, nơi người học chưa biết lập trình. Chúng KHÔNG áp dụng cho các môn học sau môn Python; môn cấu trúc dữ liệu và giải thuật dùng `python_dsa.md`.

- Không dùng đối số mặc định có thể thay đổi (`def f(lst=[])`); dùng `lst=None` rồi `if lst is None: lst = []`.
- Chuỗi nhiều dòng dùng ba dấu nháy; chuỗi chứa `\n` trong `print()` hoặc f-string giữ nguyên trên một dòng trong cặp nháy để tránh `SyntaxError: unterminated string literal`.
- Trích mã Python từ trường JSON phải dùng bộ phân tích đúng (`json.loads`) hoặc regex lọc ký tự phân cách cuối dòng (`",`).
- Biểu thức logic có nguy cơ chia cho 0 phải bảo vệ bằng ngắn mạch: `x != 0 and (10 / x > 1)`. Bài toán tử logic cần bảng giá trị chân lý và minh họa đánh giá ngắn mạch.
- Cập nhật hoặc xóa phần tử danh sách theo chỉ số: kiểm tra `0 <= index < len(list)` trước khi gán hoặc dùng `del` để tránh `IndexError`. Không thay đổi kích thước danh sách trong lúc duyệt.
- `sort()` và `reverse()` sửa tại chỗ: gọi trực tiếp trên danh sách gốc, không gán kết quả (sẽ là `None`).
- Bài duyệt/đọc danh sách chỉ dùng `in`, `for`, `enumerate()`, `range()`, `len()`; bài thêm phần tử chỉ dùng `.append()`, `.extend()`, toán tử `+` (không `.insert()` nếu bài chưa dạy); bài xóa chỉ dùng `del` kèm kiểm tra chỉ số bằng `len()` khi chưa dạy `remove()`, `pop()`.
- Bài biến, toán tử, rẽ nhánh ban đầu chỉ dùng `int`, `float`, `str`, `bool`; không nhắc `list`, `set`, `tuple`, `dictionary` trong mã, chú thích, tên biến hay lệnh `pip list`. Không dùng `isinstance`, `if/elif/else` trong bài chưa học rẽ nhánh. Bài vòng lặp `while` cơ bản không dùng `break`/`continue` khi chưa dạy.
- Bài môi trường (venv, CLI) chỉ dùng lệnh terminal (`python -m venv`, `source`, `pip install`, `which`), không dùng `def`, vòng lặp, điều kiện, cấu trúc dữ liệu.
- Bài dữ liệu lồng nhau chỉ mô tả "danh sách chứa các dictionary" và truy xuất hai tầng `list[index][key]`; không dùng thuật ngữ vượt cấp "mô hình list of dictionaries" (trong chú thích, tên biến) hay `oop` khi chưa học.
- Menu console tương tác: `while True` kết hợp `input()`, phân nhánh `if/elif/else` có xử lý lựa chọn sai, thoát an toàn bằng `break`.
- Mã theo PEP 8: thụt lề 4 khoảng trắng (khớp `core/code_style.py`). Slide về toán tử: khối `<code>` chỉ chứa mã thực thi, trình bày đủ toán tử số học (`+ - * / // % **`) và toán tử gán rút gọn (`+= -= *= /=`).
- Bài về Python/Pyodide: không dùng `pyodide.js` hay `runPythonCode` cho môn không phải Python.
- Bài Python core không giới thiệu trước `APIRouter`, `SQLAlchemy`, `FastAPI`, `Pydantic`.
- Trực quan hóa OOP: trace `window.vizSteps` nhảy đúng vào `__init__`, phương thức thể hiện, `__str__` để `updateRamMonitor` cập nhật đúng bảng bộ nhớ.
