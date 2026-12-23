# Đặc tả môn IT-301 – Cấu trúc dữ liệu và giải thuật I (KS26)

`program: KS26` – áp dụng `docs/ks26/KS26_AI_FIRST.md`.
`ho_so: thuat_toan_python` – áp dụng `docs/ks26/ho_so_mon/thuat_toan_python.md`.

Nguồn khung: sheet "IT-301 CTDL & GT" trong `PM_RE_PTIT_KS26_FINAL_REVISED_1.xlsx` (Desktop). Tiêu đề bài học (cột "Tiêu đề bài học") là tên lesson; "Nội dung chi tiết" là phạm vi lesson. Kiến thức đã giảm tải xem sheet "IT-301 Theo dõi giảm tải".

## 1. Thông tin chung

- Học kỳ III, 30 session: 11 Lý thuyết, 11 Thực hành, 2 Mini project, 1 Hackathon (session 12), Project session 26-30.
- Người học: sinh viên năm 2, phần lớn ở mức trung bình. Đã học IT-203 (Python: biến, điều kiện, vòng lặp, chuỗi, list, tuple, dict, set, hàm, `*args`, lambda, map/filter, exception, logging, OOP: class, magic methods, `@property`, kế thừa, đa hình) và IT-204 (FastAPI, có dùng pytest ở mức API test).
- Công nghệ: Python 3.10 trở lên (CPython; máy phòng lab có 3.10, mã không dùng cú pháp của bản mới hơn); sandbox bài đọc: Pyodide v0.25.0; kiểm thử: pytest; đo hiệu năng: `timeit` (số đo lấy từ CPython, không đo trong Pyodide).
- CLO: CLO1 phân tích độ phức tạp thời gian và bộ nhớ ở mức cơ bản; CLO2 lựa chọn và cài đặt array/list, linked list, stack/queue, hash table; CLO3 vận dụng sắp xếp, tìm kiếm nhị phân, thiết kế test case biên; CLO4 đọc và phản biện mã thuật toán do AI sinh.

## 2. Bối cảnh nghiệp vụ

- Một bối cảnh xuyên suốt môn: **Rikkei Learn** – nền tảng học trực tuyến của một trung tâm đào tạo (học viên, khóa học, điểm, thanh toán học phí, yêu cầu hỗ trợ). Nhân vật cố định: chị **Lan** (trưởng bộ phận chăm sóc học viên, người nêu bài toán), anh **Hùng** (kỹ sư phụ trách hệ thống).
- Mã học viên dạng `RL` + 4 chữ số trở lên (`RL1001`). Học viên biểu diễn bằng dict `{"code": ..., "name": ...}`; thêm trường khi lesson cần (`score`, `course`).
- Session 01 dùng tình huống: **tra cứu học viên theo mã và đối soát thanh toán cuối ngày** khi số học viên tăng từ vài trăm lên 500.000.

## 3. Quy ước mã (thống nhất mọi học liệu)

- Tên biến, hàm, lớp tiếng Anh: `snake_case` cho biến và hàm, `PascalCase` cho lớp; chú thích và chuỗi in ra tiếng Việt có dấu.
- Thụt lề 4 khoảng trắng, PEP 8, chuỗi dùng ngoặc kép, f-string cho chuỗi in ra.
- Hàm tìm kiếm trả `None` khi không tìm thấy (không in trong hàm); hàm đếm bước trả bộ `(kết quả, số bước)`.
- Không dùng type hints trong Session 01-04 (giữ mã ngắn cho sinh viên trung bình).

## 4. Session 01 – Lý thuyết: Tổng quan CTDL & GT và Phân tích độ phức tạp

| Lesson | Tiêu đề bài học | Phạm vi lesson (bắt buộc, chỉ những nội dung này) | Phạm vi cấm thêm |
|---|---|---|---|
| 01 | Giới thiệu môn học và vai trò của thuật toán | Lộ trình môn và sản phẩm cuối môn ở mức 3 dòng; mức AI trong môn (AI-0 cho phần tự cài đặt, AI-2 cho phản biện mã AI); thuật toán là gì (đầu vào, đầu ra, các bước, tính đúng, tính dừng); cùng một bài toán có nhiều thuật toán (tìm tuần tự và tìm có dừng sớm trên danh sách đã xếp, so bằng bảng số bước); đánh giá hiệu quả bằng đếm số bước theo kích thước đầu vào n, vì sao không đánh giá bằng một lần chạy | Ký hiệu Big-O và tên các lớp độ phức tạp; cách cài đặt tìm kiếm nhị phân; dạy `timeit`; đệ quy |
| 02 | Đếm số bước và ký hiệu Big-O | Theo sheet | Đệ quy; cài đặt tìm kiếm nhị phân |
| 03 | Nhận diện độ phức tạp thời gian từ code | Theo sheet | Đệ quy; sắp xếp tự cài |
| 04 | Độ phức tạp không gian | Theo sheet | Đệ quy (để lại session 03) |

Phạm vi cấm chung cả môn: quick sort, counting sort, heap/top-k, tìm kiếm nhị phân trên đáp án, open addressing (cài đặt), cây, đồ thị, quy hoạch động, ký hiệu hình thức Big-Ω/Big-Θ, hệ thức truy hồi.

### Ngân sách chuẩn bị bài Session 01 (4 lesson)

| Lesson | Video | Bài đọc | Tự kiểm tra | Câu hỏi bài đọc | Quiz | Tổng |
|---|---|---|---|---|---|---|
| 01 (đầu môn) | 6 phút | 15 phút (≤ 1.500 từ gồm định hướng) | 2 phút | 4 phút | 3 phút | 30 phút |
| 02 | 5 phút | 14 phút (≤ 1.300 từ) | 2 phút | 4 phút | 3 phút | 28 phút |
| 03 | 5 phút | 14 phút (≤ 1.300 từ) | 2 phút | 4 phút | 3 phút | 28 phút |
| 04 | 4 phút | 13 phút (≤ 1.200 từ) | 2 phút | 4 phút | 3 phút | 26 phút |
| **Tổng** | | | | | | **112 phút** (dự phòng 8 phút) |

## 4A. Session 02 – Thực hành: Luyện tập nhận diện độ phức tạp thời gian, không gian và đo thực nghiệm

- Loại buổi: Thực hành (2 giờ trên lớp). Tài nguyên: hướng dẫn lab nhiều chặng có phân tầng (`lab_generator` mục 5 và 7) gồm khung code, bộ kiểm tra tự chạy, tài liệu giảng viên. Không làm bộ bài tập 6 bài (sheet không yêu cầu).
- Phạm vi: toàn bộ Session 01 (đếm bước, Big-O, bốn quy tắc đọc mã, tốt nhất/xấu nhất, `timeit`, bộ nhớ phụ, `sort()`/`sorted()`/lát cắt, `sys.getsizeof`).
- Mức AI: phần nhận diện độ phức tạp, đếm bước, đo thời gian ở mức **AI-0**; bài kiểm chứng phân tích Big-O do AI đưa ra ở mức **AI-2**.
- Cấm: **pytest** (đã dời sang Session 04, sheet "Theo dõi giảm tải"): bộ kiểm tra dùng `assert` trong tệp `check_lab.py` chạy bằng `python check_lab.py`; đệ quy; `dict`/`set` như công cụ tối ưu tra cứu (Session 13); tìm kiếm nhị phân tự cài.
- Bối cảnh: Rikkei Learn (anh Hùng, chị Lan), dữ liệu học viên `RL1001`...

```
Session 02 - Thuc hanh Luyen tap nhan dien do phuc tap va do thuc nghiem/
  Bai thuc hanh/   lab_guide.md, starter/ (complexity_lab.py, check_lab.py), Tai lieu giang vien/ (loi_giai/, ghi_chu_giang_vien.md)
```

## 4B. Session 03 – Lý thuyết: Đệ quy

| Lesson | Tiêu đề bài học | Phạm vi lesson (theo sheet) | Phạm vi cấm thêm |
|---|---|---|---|
| 01 | Tư duy đệ quy | Giải bài toán lớn bằng bài toán nhỏ hơn cùng dạng; trường hợp cơ sở và bước đệ quy; nguyên tắc "tin rằng lời gọi nhỏ hơn đã trả về đúng"; ví dụ giai thừa, tổng các số từ 1 đến n | Call stack chi tiết, RecursionError (Lesson 03); đệ quy trên list/chuỗi (Lesson 02); Fibonacci, `lru_cache` (Lesson 04) |
| 02 | Đệ quy trên danh sách và chuỗi | Tách phần tử đầu và phần còn lại; tính tổng, đếm phần tử của list, đảo ngược chuỗi, kiểm tra chuỗi đối xứng (palindrome) | Call stack chi tiết; Fibonacci; đệ quy trên cấu trúc lồng nhau (cây) |
| 03 | Call stack và lỗi thường gặp khi viết đệ quy | Theo dõi lời gọi bằng hình vẽ hoặc Python Tutor; đệ quy n tầng tốn O(n) bộ nhớ trên call stack; lỗi thiếu/sai trường hợp cơ sở, không tiến về trường hợp cơ sở, quên `return`; RecursionError và giới hạn độ sâu (`sys.getrecursionlimit()`) | Khử đệ quy bằng stack tường minh (chuyển IT-401); đổi giới hạn đệ quy như cách sửa lỗi |
| 04 | Chi phí của đệ quy và cách cải thiện | Fibonacci đệ quy: đếm số lời gọi, vẽ cây đệ quy, số lời gọi gần gấp đôi mỗi tầng (O(2ⁿ) mức trực quan); cải thiện bằng `functools.lru_cache` hoặc viết lại bằng vòng lặp; khi nào nên và không nên dùng đệ quy | Memoization tự cài bằng dict (đã bỏ); hệ thức truy hồi; ví dụ lũy thừa đệ quy (đã bỏ) |

- Bối cảnh e-learning (bài đọc, video, quiz): Rikkei Learn. Lesson 01: điểm thưởng chuỗi ngày học (ngày thứ k thưởng k điểm, tổng sau n ngày) và số cách sắp thứ tự n bài học (giai thừa). Lesson 02: danh sách điểm bài nộp, mã học viên, mã khuyến mãi đối xứng. Lesson 03: theo dõi `sum_to(3)`, lỗi của các hàm ở Lesson 01-02. Lesson 04: chương trình giới thiệu bạn học theo mô hình Fibonacci.
- Bối cảnh slide bài giảng trên lớp (ví dụ xuyên suốt riêng, không trùng e-learning): kho sản phẩm cửa hàng trực tuyến (giỏ hàng, mã đơn, mã voucher, danh mục), như Session 01.
- Số liệu phụ thuộc máy (giới hạn đệ quy, số lời gọi, thời gian `timeit`) chạy thật bằng CPython 3.10 trở lên và ghi rõ.

### Ngân sách chuẩn bị bài Session 03 (4 lesson)

| Lesson | Video | Bài đọc | Tự kiểm tra | Câu hỏi bài đọc | Quiz | Tổng |
|---|---|---|---|---|---|---|
| 01 | 5 phút | 14 phút (≤ 1.300 từ) | 2 phút | 4 phút | 3 phút | 28 phút |
| 02 | 5 phút | 14 phút (≤ 1.300 từ) | 2 phút | 4 phút | 3 phút | 28 phút |
| 03 | 5 phút | 14 phút (≤ 1.300 từ) | 2 phút | 4 phút | 3 phút | 28 phút |
| 04 | 5 phút | 14 phút (≤ 1.300 từ) | 2 phút | 4 phút | 3 phút | 28 phút |
| **Tổng** | | | | | | **112 phút** (dự phòng 8 phút) |

```
Session 03 - Ly thuyet De quy/
  Lesson 01 - Tu duy de quy/
  Lesson 02 - De quy tren danh sach va chuoi/
  Lesson 03 - Call stack va loi thuong gap khi viet de quy/
  Lesson 04 - Chi phi cua de quy va cach cai thien/
    Bai doc/ (reading.md, reading.html, hero.svg, sim.html, sim.js, selftest.json)
    Cau hoi bai doc/reading_questions.md
    Quizz lesson/ (quiz.md, Quizz_Session03_LessonNN.xlsx)
    Video/ (KICH_BAN_THU_AM.md, scenes.tsx; giọng và video.mp4 do người dùng dựng)
  Bai giang tren lop/slides.html
  Quizz session/ (quizz_cuoi_gio.md, Quizz_Session03_CuoiGio_13cot.xlsx, Quizz_Session03_CuoiGio_QLDT.xlsx)
```

## 4C. Session 04 – Thực hành: Viết, sửa lỗi hàm đệ quy và kiểm thử với pytest

- Loại buổi: Thực hành (2 giờ). Tài nguyên: hướng dẫn lab nhiều chặng có phân tầng (`lab_generator` mục 5, 7), khung code, bộ test pytest, tài liệu giảng viên. Thêm bài tổng hợp tại lớp 30 phút và bài thực hành về nhà tổng hợp (`KS26_AI_FIRST.md` 3.3.6, bổ sung 2026-11-06); tầng Bắt buộc của lab khoảng 90 phút.
- Phạm vi: Session 03 (cơ sở, bước đệ quy, đệ quy trên list/chuỗi, call stack, RecursionError, Fibonacci, `lru_cache`, vòng lặp thay đệ quy) và Session 01 (đếm bước, Big-O). **pytest cơ bản được dạy ngay trong lab** (dời từ Session 02, sheet "Theo dõi giảm tải"): hàm test tên `test_...`, `assert`, chạy `pytest -q`, đọc kết quả xanh/đỏ, test nhiều trường hợp biên (rỗng, một phần tử, giá trị nhỏ nhất). Chưa dạy `parametrize`, `pytest.raises`, fixture (Session 23).
- Mức AI: phần viết hàm đệ quy **AI-0**; bài dùng test để tìm và sửa lỗi trong hàm đệ quy "do AI sinh" **AI-2** kèm nhật ký giữ – sửa – loại bỏ.
- Cấm: khử đệ quy bằng stack tường minh, tăng giới hạn đệ quy làm cách sửa, memoization tự cài bằng dict, cây/đồ thị.
- Bối cảnh: Rikkei Learn (anh Hùng, chị Lan).

```
Session 04 - Thuc hanh De quy va kiem thu voi pytest/
  Bai thuc hanh/   lab_guide.md, starter/ (recursion_lab.py, test_recursion_lab.py, ai_recursion.py, test_ai_recursion.py, nhat_ky_phan_bien.md), Tai lieu giang vien/ (loi_giai/, ghi_chu_giang_vien.md)
```

## 4D. Session 05 – Lý thuyết: Mảng và Danh sách động

| Lesson | Tiêu đề bài học | Phạm vi lesson (theo sheet) | Phạm vi cấm thêm |
|---|---|---|---|
| 01 | Mảng và kiểu dữ liệu trừu tượng (ADT) | ADT là "làm được gì", cấu trúc dữ liệu là "làm thế nào"; mảng lưu các phần tử liền nhau nên truy cập theo chỉ số là O(1) (địa chỉ = địa chỉ đầu + chỉ số × kích thước ô) | Mảng động, capacity (Lesson 02); module `array`, NumPy (chuyển IT-302) |
| 02 | Python list là mảng động | Dung lượng (capacity) và kích thước (size); đầy thì chuyển sang vùng nhớ lớn hơn (mô hình gấp đôi); vì sao append tính trung bình vẫn nhanh; quan sát bằng `sys.getsizeof` (số đo CPython thật) | Thuật ngữ "khấu hao" hình thức; cài đặt DynamicArray (Lesson 04) |
| 03 | Chi phí các thao tác trên list | Truy cập, append, `pop()` cuối nhanh; `insert`/`pop(0)` ở đầu, `in`, `remove` chậm vì dịch chuyển hoặc duyệt; bảng tra cứu độ phức tạp các thao tác list; lỗi thường gặp: `[[0]*n]*m`, xóa phần tử khi đang duyệt | Ma trận 2 chiều chuyên sâu (IT-302); `collections.deque` (Session 09) |
| 04 | Mở hộp đen list với DynamicArray | Mục đích: hiểu vì sao có thao tác nhanh, có thao tác chậm; lớp `DynamicArray` (dùng list cố định kích thước làm "vùng nhớ" `[None] * capacity`), cài `append` và `_resize`; minh họa vì sao `insert`/`remove` phải dịch chuyển phần tử | Magic methods ngoài `__len__`, `__getitem__` (đã học IT-203 nhưng giữ mã ngắn); type hints |

- Bối cảnh e-learning: Rikkei Learn (danh sách học viên, điểm, hàng chờ hỗ trợ, nhật ký truy cập). Bối cảnh slide trên lớp (ví dụ xuyên suốt riêng): kho sản phẩm cửa hàng trực tuyến.
- Số liệu `getsizeof`, `timeit` chạy thật bằng CPython và ghi rõ máy, phiên bản; không đo trong Pyodide.

### Ngân sách chuẩn bị bài Session 05 (4 lesson)

| Lesson | Video | Bài đọc | Tự kiểm tra | Câu hỏi bài đọc | Quiz | Tổng |
|---|---|---|---|---|---|---|
| 01–04 (mỗi lesson) | 5 phút | 14 phút (≤ 1.300 từ) | 2 phút | 4 phút | 3 phút | 28 phút |
| **Tổng** | | | | | | **112 phút** (dự phòng 8 phút) |

```
Session 05 - Ly thuyet Mang va Danh sach dong/
  Lesson 01 - Mang va kieu du lieu truu tuong ADT/
  Lesson 02 - Python list la mang dong/
  Lesson 03 - Chi phi cac thao tac tren list/
  Lesson 04 - Mo hop den list voi DynamicArray/
    (cấu trúc thư mục con như Session 03)
  Bai giang tren lop/slides.html
  Quizz session/ (quizz_cuoi_gio.md, Quizz_Session05_CuoiGio_13cot.xlsx, Quizz_Session05_CuoiGio_QLDT.xlsx)
```

## 4E. Session 06 – Thực hành: Hoàn thiện DynamicArray và các bài toán xử lý mảng

- Loại buổi: Thực hành (2 giờ). Tài nguyên: hướng dẫn lab nhiều chặng có phân tầng (`lab_generator` mục 5, 7), khung code, bộ test pytest, tài liệu giảng viên. Thêm bài tổng hợp tại lớp 30 phút và bài thực hành về nhà tổng hợp (`KS26_AI_FIRST.md` 3.3.6, bổ sung 2026-11-06); tầng Bắt buộc của lab khoảng 90 phút.
- Phạm vi: Session 05 (ADT, mảng, list là mảng động, chi phí thao tác list, `DynamicArray` của Lesson 04) cộng Session 01 (đếm bước, Big-O, `timeit`), Session 03-04 (pytest cơ bản: `test_...`, `assert`, `pytest -q`, `-k`, `--tb=line`).
- Tầng Bắt buộc, mức **AI-0**:
  - Hoàn thiện `DynamicArray` đúng API của Session 05 Lesson 04 (`_data`, `_size`, `_capacity`, capacity ban đầu 1, gấp đôi khi đầy; `__len__`, `__getitem__` cho sẵn vì đã học): `append`, `_resize`, `insert(index, value)` có kiểm tra chỉ số (0 ≤ index ≤ size, sai thì `IndexError` thông báo tiếng Việt), `pop()` lấy ở cuối (rỗng thì `IndexError`), `remove(value)` (không có thì `ValueError`), `find(value)` trả chỉ số đầu tiên hoặc `None`.
  - (Từ 2026-11-06 chuyển sang tầng Nâng cao N1 khi rút lab còn 90 phút; kỹ năng xử lý mảng một lượt vẫn có trong bài tổng hợp tại lớp.) Hai hoặc ba bài toán xử lý mảng đặt trong bối cảnh nghiệp vụ, làm trên list và đếm thao tác: ví dụ đảo ngược tại chỗ bằng hai chỉ số, dồn các giá trị cần bỏ (điểm 0, yêu cầu đã hủy) về cuối giữ thứ tự, gộp bản ghi trùng liền kề.
- Bài phản biện mã AI, mức **AI-2**: một module xử lý list "do AI sinh" chạy đúng kết quả nhưng có chi phí ẩn (`pop(0)` hoặc `insert(0, ...)` trong vòng lặp, `remove` hoặc `in` trên list trong vòng lặp, `a = a + [x]`, cắt lát `a[1:]` lặp lại). Sinh viên đo bằng `timeit` trên CPython với n tăng gấp đôi, chỉ ra dòng gây chậm, sửa bằng kiến thức Session 05 (chỉ số thay vì `pop(0)`, `append` rồi đọc từ cuối, tạo list mới bằng điều kiện giữ lại, list đánh dấu `[False] * n` khi mã là số trong khoảng biết trước), ghi nhật ký giữ – sửa – loại bỏ.
- Tầng Nâng cao (ngoài giờ, theo sheet "Theo dõi giảm tải"): xoay mảng k bước; `__getitem__` nhận chỉ số âm; thu nhỏ vùng nhớ khi còn một phần tư.
- Cấm: `dict`/`set` làm công cụ tra cứu nhanh (Session 13), `collections.deque` (Session 09), sắp xếp tự cài và tìm kiếm nhị phân, NumPy/`array`, type hints.
- Bối cảnh: Rikkei Learn (anh Hùng, chị Lan): danh sách điểm, hàng chờ yêu cầu hỗ trợ `YC...`, nhật ký truy cập, mã học viên `RL...`.

```
Session 06 - Thuc hanh Hoan thien DynamicArray va bai toan xu ly mang/
  Bai thuc hanh/   lab_guide.md, starter/ (dynamic_array.py, test_dynamic_array.py, array_tasks.py, test_array_tasks.py, ai_list_code.py, do_thoi_gian.py, nhat_ky_phan_bien.md), Tai lieu giang vien/ (loi_giai/, ghi_chu_giang_vien.md)
```

## 4F. Session 07 – Lý thuyết: Danh sách liên kết

| Lesson | Tiêu đề bài học | Phạm vi lesson (theo sheet) | Phạm vi cấm thêm |
|---|---|---|---|
| 01 | Vì sao cần danh sách liên kết | Hạn chế của mảng khi chèn/xóa ở đầu (nhắc Session 05); ý tưởng node (giá trị + tham chiếu `next`) và `head`, vẽ sơ đồ; tạo và nối vài node bằng tay; so sánh với list: truy cập theo chỉ số O(n), chèn/xóa ở đầu O(1); nền cho Stack/Queue (Session 09) | Lớp `LinkedList` có phương thức (Lesson 02); `tail` (Lesson 03); danh sách đôi (Lesson 04) |
| 02 | Duyệt và tìm kiếm trên danh sách liên kết đơn | Lớp `Node` và `LinkedList` (chỉ `head`); duyệt bằng biến `current`; đếm phần tử, tìm theo giá trị, in danh sách; tạo danh sách để duyệt bằng cách nối node có sẵn | Thêm/xóa bằng phương thức (Lesson 03); `tail` |
| 03 | Thêm và xóa trên danh sách liên kết đơn | Thêm/xóa ở đầu, thêm ở cuối với con trỏ `tail`, xóa theo giá trị; quy tắc "vẽ trước, code sau"; trường hợp biên: danh sách rỗng, một phần tử, xóa `head`/`tail` | Đảo ngược danh sách, con trỏ nhanh/chậm (Session 08 ngoài giờ); node lính canh, danh sách vòng (đã bỏ) |
| 04 | Danh sách liên kết đôi | Node có `prev` và `next`; thêm/xóa ở hai đầu; khi nào cần danh sách đôi (duyệt ngược, nền cho Deque ở Session 09) | Chèn/xóa ở giữa danh sách đôi; `collections.deque`; node lính canh |

- API thống nhất cả buổi (bài đọc, video, quiz, slide đều dùng):
  - `class Node`: `__init__(self, value, next=None)`, thuộc tính `value`, `next`.
  - `class LinkedList`: `head` (Lesson 03 thêm `tail`); Lesson 02: `count()`, `find(value)` trả vị trí đầu tiên (đếm từ 0) hoặc `None`, `to_text()` trả chuỗi dạng `"A -> B -> C -> None"`; Lesson 03: `add_first(value)`, `add_last(value)`, `remove_first()` trả giá trị (rỗng thì `IndexError` thông báo tiếng Việt), `remove(value)` trả `True`/`False`.
  - Lesson 04: `class DNode` (`value`, `prev`, `next`), `class DoublyLinkedList` (`head`, `tail`): `add_first`, `add_last`, `remove_first`, `remove_last`, `to_text()`, `to_text_backward()`.
- Bối cảnh e-learning: Rikkei Learn (anh Hùng, chị Lan): hàng chờ yêu cầu hỗ trợ `YC...` (chèn/lấy ở đầu), danh sách học viên chờ xếp lớp, lịch sử bài giảng đã xem để lùi/tiến (danh sách đôi). Bối cảnh slide trên lớp (ví dụ xuyên suốt riêng): kho sản phẩm cửa hàng trực tuyến.
- Số đo `timeit` (so list và danh sách liên kết khi chèn ở đầu, truy cập theo chỉ số) chạy thật bằng CPython và ghi rõ máy, phiên bản; không đo trong Pyodide.

### Ngân sách chuẩn bị bài Session 07 (4 lesson)

| Lesson | Video | Bài đọc | Tự kiểm tra | Câu hỏi bài đọc | Quiz | Tổng |
|---|---|---|---|---|---|---|
| 01–04 (mỗi lesson) | 5 phút | ≤ 15 phút (`dem_thoi_luong.py`) | 2 phút | 4 phút | 3 phút | ≤ 29 phút |
| **Tổng** | | | | | | **≤ 116 phút** |

```
Session 07 - Ly thuyet Danh sach lien ket/
  Lesson 01 - Vi sao can danh sach lien ket/
  Lesson 02 - Duyet va tim kiem tren danh sach lien ket don/
  Lesson 03 - Them va xoa tren danh sach lien ket don/
  Lesson 04 - Danh sach lien ket doi/
    (cấu trúc thư mục con như Session 03)
  Bai giang tren lop/slides.html
  Quizz session/ (quizz_cuoi_gio.md, Quizz_Session07_CuoiGio_13cot.xlsx, Quizz_Session07_CuoiGio_QLDT.xlsx)
```

## 4G. Session 08 – Thực hành: Cài đặt danh sách liên kết đơn, đôi và kiểm thử các trường hợp biên

- Loại buổi: Thực hành (2 giờ). Tài nguyên: hướng dẫn lab nhiều chặng có phân tầng, khung code, bộ test pytest, tài liệu giảng viên, bộ kiểm tra ẩn. Thêm bài tổng hợp tại lớp 30 phút và bài thực hành về nhà tổng hợp (`KS26_AI_FIRST.md` 3.3.6, bổ sung 2026-11-06); tầng Bắt buộc của lab khoảng 90 phút.
- Phạm vi: Session 07 (đúng API mục 4F: `Node`, `LinkedList` có `head`, `tail`, `count`, `find`, `to_text`, `add_first`, `add_last`, `remove_first`, `remove`; `DNode`, `DoublyLinkedList` có `add_first`, `add_last`, `remove_first`, `remove_last`, `to_text`, `to_text_backward`; thông báo lỗi và định dạng `to_text` lấy đúng từ bài đọc Session 07 trên Desktop), Session 05 (so sánh với list), pytest mức Session 04.
- Tầng Bắt buộc, mức **AI-0**: cài các phương thức trên từ khung chỉ có chữ ký; viết test biên theo bảng "rỗng, một phần tử, thao tác trúng head, trúng tail, không tìm thấy"; một bài nghiệp vụ nhỏ dùng lớp vừa cài (hàng chờ yêu cầu hỗ trợ, lịch sử bài giảng đã xem).
- Bài phản biện mã AI, mức **AI-2**: module danh sách liên kết "do AI sinh" chạy đúng với dữ liệu thường nhưng sai ở trường hợp biên (quên cập nhật `tail` khi xóa node cuối, xóa node duy nhất không đặt `tail = None`, `remove` không xử lý trường hợp trúng `head`, danh sách đôi quên cập nhật `prev`), kèm một hàm đúng để sinh viên "giữ". Test có sẵn đều xanh; sinh viên tự viết test biên để lộ lỗi, sửa, ghi nhật ký giữ – sửa – loại bỏ.
- Tầng Nâng cao (ngoài giờ, theo sheet "Theo dõi giảm tải"): đảo ngược danh sách liên kết đơn tại chỗ; tìm phần tử giữa bằng con trỏ nhanh/chậm.
- Cấm: node lính canh, danh sách vòng, phát hiện chu trình, `collections.deque`, Stack/Queue (Session 09), type hints.
- Bối cảnh: Rikkei Learn (anh Hùng, chị Lan).

```
Session 08 - Thuc hanh Danh sach lien ket va kiem thu truong hop bien/
  Bai thuc hanh/   lab_guide.md, starter/ (linked_list.py, test_linked_list.py, doubly_linked_list.py, test_doubly_linked_list.py, ai_linked_list.py, test_ai_linked_list.py, nhat_ky_phan_bien.md), Tai lieu giang vien/ (loi_giai/, ghi_chu_giang_vien.md, kiem_tra_an/)
```

## 4H. Session 09 – Lý thuyết: Ngăn xếp (Stack), Hàng đợi (Queue) và Deque

| Lesson | Tiêu đề bài học | Phạm vi lesson (theo sheet) | Phạm vi cấm thêm |
|---|---|---|---|
| 01 | Ngăn xếp (Stack) | Stack (LIFO) như một ADT: push, pop, peek, is_empty; ví dụ chồng đĩa, nút Back của trình duyệt; cài bằng list (thêm/xóa ở cuối) và bằng danh sách liên kết (thêm/xóa ở đầu): cùng một ADT, hai cách cài, đều O(1) | Ứng dụng chi tiết (Lesson 02); Queue, deque |
| 02 | Ứng dụng của Stack | Kiểm tra dấu ngoặc hợp lệ; undo/redo bằng hai stack; nút Back/Forward bằng hai stack | Tính biểu thức hậu tố (Session 10 ngoài giờ); khử đệ quy bằng stack tường minh (IT-401) |
| 03 | Hàng đợi (Queue) | Queue (FIFO) như một ADT: enqueue, dequeue, peek, is_empty; vì sao `list.pop(0)` làm hàng đợi thì chậm (số đo CPython); cài bằng danh sách liên kết có head và tail (dùng lại Session 07); ứng dụng: hàng đợi các yêu cầu gửi tới dịch vụ AI | Hàng đợi vòng (Session 10 ngoài giờ); `collections.deque` (Lesson 04); hàng đợi ưu tiên, `queue`/đa luồng |
| 04 | Deque và lựa chọn cấu trúc phù hợp | `collections.deque`: `append`, `appendleft`, `pop`, `popleft` đều O(1); dùng làm Stack hoặc Queue trong thực tế; `deque(maxlen=N)` giữ N phần tử gần nhất (N tin nhắn gần nhất của chatbot); bảng chọn Stack, Queue hay Deque theo bài toán | Tự cài deque bằng danh sách đôi (chỉ nhắc Session 07 Lesson 04 là nền); hàng đợi vòng; heap |

- API thống nhất cả buổi:
  - Lesson 01: `class ArrayStack` (list bên trong, `_items`) và `class LinkedStack` (dùng `Node(value, next=None)` của Session 07, thuộc tính `head`), cùng các phương thức `push(value)`, `pop()`, `peek()`, `is_empty()`, `size()`; `pop`/`peek` khi rỗng báo `IndexError("ngăn xếp rỗng")`.
  - Lesson 02: `is_balanced(text)` (ba loại ngoặc `()[]{}`); undo/redo và Back/Forward dùng hai stack (list dùng như stack bằng `append`/`pop`, nói rõ đó là ADT của Lesson 01).
  - Lesson 03: `class LinkedQueue` (`head`, `tail`, `_size`): `enqueue(value)`, `dequeue()`, `peek()`, `is_empty()`, `size()`; rỗng báo `IndexError("hàng đợi rỗng")`.
  - Lesson 04: `from collections import deque`.
- Bối cảnh e-learning: Rikkei Learn (anh Hùng, chị Lan): undo trong trình soạn bài nộp, nút Quay lại trên trang khóa học, hàng đợi yêu cầu gửi trợ lý AI chấm bài, chatbot hỏi đáp giữ N tin nhắn gần nhất. Bối cảnh slide trên lớp (ví dụ xuyên suốt riêng): kho sản phẩm cửa hàng trực tuyến.
- Số đo `timeit` (list.pop(0) so với hàng đợi liên kết và deque) chạy thật bằng CPython, ghi máy, phiên bản; không đo trong Pyodide.

### Ngân sách chuẩn bị bài Session 09 (4 lesson)

| Lesson | Video | Bài đọc | Tự kiểm tra | Câu hỏi bài đọc | Quiz | Tổng |
|---|---|---|---|---|---|---|
| 01–04 (mỗi lesson) | 5 phút | ≤ 15 phút (`dem_thoi_luong.py`) | 2 phút | 4 phút | 3 phút | ≤ 29 phút |
| **Tổng** | | | | | | **≤ 116 phút** |

```
Session 09 - Ly thuyet Stack Queue va Deque/
  Lesson 01 - Ngan xep Stack/
  Lesson 02 - Ung dung cua Stack/
  Lesson 03 - Hang doi Queue/
  Lesson 04 - Deque va lua chon cau truc phu hop/
    (cấu trúc thư mục con như Session 03)
  Bai giang tren lop/slides.html
  Quizz session/ (quizz_cuoi_gio.md, Quizz_Session09_CuoiGio_13cot.xlsx, Quizz_Session09_CuoiGio_QLDT.xlsx)
```

## 4I. Session 10 – Thực hành: Cài đặt và ứng dụng Stack, Queue và Deque

- Loại buổi: Thực hành (2 giờ): lab tầng Bắt buộc khoảng 90 phút + bài tổng hợp tại lớp 30 phút; bài thực hành về nhà tổng hợp 60-90 phút (mục 4Z).
- Phạm vi: Session 09 (đúng API mục 4H: `ArrayStack`, `LinkedStack`, `is_balanced`, undo/redo hai stack, `LinkedQueue`, `collections.deque`, `maxlen`), cộng Session 01-08; pytest mức Session 04.
- Tầng Bắt buộc, mức **AI-0**: cài `ArrayStack`, `LinkedStack`, `LinkedQueue` từ khung chữ ký (thông báo lỗi đúng bài đọc Session 09); một hoặc hai bài ứng dụng trong bối cảnh nghiệp vụ (kiểm tra ngoặc trong mẫu chứng chỉ, hàng chờ hỗ trợ, lịch sử thao tác có hoàn tác).
- Bài phản biện mã AI, mức **AI-2** (theo sheet): mã Stack/Queue "do AI sinh" dùng `list.pop(0)` làm hàng đợi (chi phí ẩn, đo bằng `timeit` với n gấp đôi), lấy phần tử khi rỗng (không kiểm tra hoặc báo lỗi sai loại), quên đặt `tail = None` khi hàng rỗng; kèm một hàm đúng để giữ.
- Tầng Nâng cao (ngoài giờ, theo sheet "Theo dõi giảm tải"): hàng đợi vòng (circular buffer) có giới hạn; tính biểu thức hậu tố.
- Cấm: heap/hàng đợi ưu tiên, module `queue`/đa luồng, khử đệ quy bằng stack, type hints.

```
Session 10 - Thuc hanh Stack Queue va Deque/
  Bai thuc hanh/ (lab_guide.md, starter/, Tai lieu giang vien/)
  Bai tong hop tren lop/
  Bai thuc hanh ve nha/
```

## 4J. Session 11 – Mini project 1: Thư viện CTDL tuyến tính và ứng dụng nhỏ

- Loại buổi: Mini project, làm **cá nhân** (2 giờ trên lớp để khởi động, phần còn lại làm ở nhà; hạn nộp do giảng viên quy định). Chưa có skill riêng: làm theo `KS26_AI_FIRST.md` mục 3.4 và bảng mục 4 (đề, khung code, test chấm tự động, tiêu chí chấm, tài liệu giảng viên).
- Hai phần:
  - **Phần 1 – Thư viện (mức AI-0):** hoàn thiện gói `ctdl` gồm `DynamicArray` (Session 05-06), `LinkedList`, `DoublyLinkedList` (Session 07-08), `ArrayStack`/`LinkedStack`, `LinkedQueue` (Session 09-10), đúng API đã học; sinh viên được dùng lại code của chính mình ở các buổi thực hành. Bộ test công khai và bộ kiểm tra ẩn chấm tự động.
  - **Phần 2 – Ứng dụng (mức AI-2, kèm nhật ký phản biện):** chọn **một** trong 4-6 đề tài nghiệp vụ Rikkei Learn cho sẵn; mỗi đề tài có yêu cầu chức năng, dữ liệu mẫu, đầu vào/đầu ra và test chấm cơ bản; sinh viên phải tự chọn cấu trúc trong thư viện cho từng chức năng và **không** gom lại code các bài lab thành ứng dụng.
- Nộp: mã thư viện và ứng dụng, test, **bảng giải thích lựa chọn cấu trúc và độ phức tạp** (mỗi chức năng: cấu trúc chọn, thao tác chính, Big-O, lý do, phương án đã loại), nhật ký giữ – sửa – loại bỏ cho phần dùng AI, số đo `timeit` cho ít nhất một quyết định.
- Chấm: thư viện (test tự động), ứng dụng (test + chạy demo), bảng giải thích, nhật ký AI; tiêu chí chấm 100 điểm có mô tả mức đạt; phân tầng để sinh viên trung bình đạt từ 50 điểm.
- Phạm vi: Session 01-10; cấm dict/set làm công cụ tra cứu nhanh (Session 13), sắp xếp tự cài, cây/đồ thị, heap.

```
Session 11 - Mini project 1 Thu vien CTDL tuyen tinh/
  de_bai.md, tieu_chi_cham.md, starter/ (ctdl/, tests/, de_tai_X/), Tai lieu giang vien/ (loi_giai/, kiem_tra_an/, ghi_chu_giang_vien.md)
```

## 4K. Session 12 – Hackathon 01

- Loại buổi: Hackathon, làm **cá nhân**, mức **AI-0**, 90 phút thực hành trên máy + trắc nghiệm. Skill: `hackathon_exam_generator` (Phần A chuẩn IT108, Phần B hồ sơ `thuat_toan_python`).
- Phạm vi: Session 01-11. Cấm như phạm vi chung của môn, thêm: đệ quy trên cấu trúc lồng nhau, `pytest.raises`/`parametrize`/fixture, dict/set làm công cụ tra cứu nhanh.
- Bối cảnh: mỗi đề một doanh nghiệp giả định khác Rikkei Learn (đề 01: nhà sách trực tuyến BookNest). API và thông báo lỗi dùng đúng mục 4F, 4H.
- Đề thực hành (100 điểm): 4.1 phân tích độ phức tạp 3 hàm (15); 4.2 hoàn thiện `LinkedQueue` (22); 4.3 ứng dụng `ArrayStack` cho thao tác Hoàn tác (13); 4.4 đệ quy viết một hàm và sửa một hàm lỗi trường hợp cơ sở (15); 4.5 viết 3 test biên bằng pytest, chấm bằng bản đột biến (12); 4.6 phản biện mã "do AI sinh" có lỗi sửa list khi đang duyệt (18, câu phân hoá); 4.7 nộp bài GitHub (5). Bộ chấm tự động 62 điểm, chấm tay 38 điểm.
- Trắc nghiệm: 200 câu, 20 chủ đề × 10 (4 EASY, 4 MEDIUM, 2 HARD), Tag `IT301-CTDLGT`, template import LMS sheet "Trắc nghiệm".
- Quy trình: đề mẫu 01 → người dùng duyệt → bộ 12 đề (10 chính thức, 2 dự phòng) cùng thao tác, cùng thang điểm.

```
Session 12 - Hackathon 01/
  IT301_Hackathon01_De01_MAU/ (1. Phat cho sinh vien/, 2. Giang vien - KHONG phat cho SV/), IT301_Hackathon01_De01_MAU.zip
  Trac nghiem/ (Trac_nghiem_Hackathon01_IT301 (200 cau).xlsx, .md, ghi_chu_cau_gan_trung.md)
  Nguon de/ (de_thi_01.txt, dap_an_01.txt)
```

## 4L. Session 13 – Lý thuyết: Bảng băm (Hash Table)

| Lesson | Tiêu đề bài học | Phạm vi lesson (theo sheet) | Phạm vi cấm thêm |
|---|---|---|---|
| 01 | Vì sao cần bảng băm | Tìm trong list là O(n), tra cứu trong dict/set trung bình O(1) (nối bảng chi phí Session 05, số đo `timeit` CPython khi n gấp đôi); ý tưởng hàm băm biến khóa thành chỉ số trong mảng các ô (bucket); khóa phải hashable: chuỗi, số, tuple dùng được, list thì không (`TypeError`), vì sao (list thay đổi được) | Va chạm và chaining (Lesson 02); hệ số tải (Lesson 03); bài toán ứng dụng (Lesson 04) |
| 02 | Va chạm và kỹ thuật chaining | Vì sao va chạm luôn có thể xảy ra (nhiều khóa hơn số ô); mỗi ô chứa một list các cặp `[key, value]`; cài đặt mẫu `HashTable` với `put` (khóa đã có thì cập nhật), `get`, `size`; duyệt một ô để tìm khóa | Open addressing (chuyển IT-401); hệ số tải và mở rộng (Lesson 03); `remove` (Session 14) |
| 03 | Hệ số tải và mở rộng bảng băm | Hệ số tải = số cặp / số ô; độ dài trung bình một chuỗi; quá ngưỡng (bài học dùng 0,75) thì tạo bảng gấp đôi và băm lại mọi khóa vì chỉ số phụ thuộc số ô (giống `_resize` của DynamicArray); vì sao dict/set chỉ nhanh "trung bình": hàm băm kém hoặc nhiều khóa trùng chỉ số làm một chuỗi dài, xấu nhất O(n); minh họa bằng mô phỏng | Mã cài đặt `_resize`/băm lại (Session 14 ngoài giờ); con số ngưỡng nội bộ của CPython; open addressing |
| 04 | Dùng dict/set giải bài toán thực tế | Đếm tần suất (`dict.get(k, 0) + 1`), loại trùng (set; giữ thứ tự bằng set đã gặp + list), tra cứu nhanh (đổi list sang set/dict trước vòng lặp), gom nhóm (dict của list, `setdefault`); đánh đổi thời gian–bộ nhớ: dùng thêm bộ nhớ để đổi lấy tốc độ, ví dụ cache kết quả gọi dịch vụ AI bằng dict (nhắc `lru_cache` Session 03) | Tìm cặp có tổng bằng x, hai con trỏ (Session 21); sắp xếp tự cài; `collections.Counter`, `defaultdict` chỉ nhắc tên, không dạy |

- API thống nhất cả buổi:
  - Lesson 01-02: `class HashTable` (chaining): `__init__(self, capacity=8)`, thuộc tính `_buckets` (list gồm `capacity` list rỗng), `_size`, `_capacity`; `_index(key)` dùng **hàm băm dạy học cố định** để kết quả không đổi giữa các lần chạy: `h = 0; for ch in key: h = h * 31 + ord(ch)` rồi trả `h % self._capacity` (khóa là chuỗi). Nói rõ: `hash()` của Python với chuỗi đổi giá trị giữa các lần chạy chương trình, nên bài học không in số `hash()` của chuỗi.
  - `put(key, value)` (khóa đã có thì cập nhật, không tăng `_size`), `get(key, default=None)` (không có thì trả default), `size()`; Lesson 03 thêm `load_factor()` trả `_size / _capacity`.
  - Session 14 thêm `remove(key)` trả `True`/`False`, `contains(key)`, và (Nâng cao) `_resize`.
- Bối cảnh e-learning: Rikkei Learn (anh Hùng, chị Lan): tra cứu học viên theo mã `RL...` khi số học viên lớn, đếm số lần nộp bài, loại mã trùng khi nhập danh sách, gom học viên theo khóa học, cache câu trả lời của trợ lý AI cho câu hỏi lặp lại. Bối cảnh slide trên lớp (ví dụ xuyên suốt riêng): kho sản phẩm cửa hàng trực tuyến (mã SKU, tồn kho, đơn hàng).
- Số đo `timeit` (`in` trên list so với set/dict) chạy thật bằng CPython, ghi máy và phiên bản; so theo tỉ lệ khi n gấp đôi; không đo trong Pyodide.
- Cấm chung: open addressing, cài đặt `_resize`, `__hash__`/`__eq__` cho lớp tự định nghĩa (Session 14 ngoài giờ), cây, sắp xếp tự cài, hai con trỏ, type hints.

### Ngân sách chuẩn bị bài Session 13 (4 lesson)

| Lesson | Video | Bài đọc | Tự kiểm tra | Câu hỏi bài đọc | Quiz | Tổng |
|---|---|---|---|---|---|---|
| 01–04 (mỗi lesson) | 5 phút | ≤ 15 phút (`dem_thoi_luong.py`) | 2 phút | 4 phút | 3 phút | ≤ 29 phút |
| **Tổng** | | | | | | **≤ 116 phút** |

```
Session 13 - Ly thuyet Bang bam/
  Lesson 01 - Vi sao can bang bam/
  Lesson 02 - Va cham va ky thuat chaining/
  Lesson 03 - He so tai va mo rong bang bam/
  Lesson 04 - Dung dict va set giai bai toan thuc te/
    (cấu trúc thư mục con như Session 09, có Video/popup.md)
  Bai giang tren lop/slides.html
  Quizz session/ (quizz_cuoi_gio.md, Quizz_Session13_CuoiGio_13cot.xlsx, Quizz_Session13_CuoiGio_QLDT.xlsx)
  Bai tap ve nha/
```

## 4M. Session 14 – Thực hành: Cài đặt bảng băm (chaining) và giải bài toán tra cứu với dict/set

- Loại buổi: Thực hành (2 giờ): lab tầng Bắt buộc khoảng 90 phút + bài tổng hợp tại lớp 30 phút; bài thực hành về nhà tổng hợp 60-90 phút (mục 4Z).
- Phạm vi: Session 13 (đúng API mục 4L) cộng Session 01-12; pytest mức Session 04.
- Tầng Bắt buộc, mức **AI-0**: hoàn thiện `HashTable` chaining từ khung chữ ký (`_index` cho sẵn): `put`, `get`, `contains`, `remove`, `size`, `load_factor`; test biên (bảng rỗng, hai khóa cùng ô, cập nhật khóa đã có, xóa khóa không có, xóa phần tử giữa chuỗi); một hoặc hai bài nghiệp vụ dùng dict/set (đếm tần suất, gom nhóm, loại trùng giữ thứ tự).
- Bài phản biện mã AI, mức **AI-2** (theo sheet): mã "do AI sinh" dùng list để tra cứu trong vòng lặp (`in`/`index` trên list), chạy đúng nhưng chậm; sinh viên đo `timeit` với n gấp đôi, chuyển sang dict/set, đo lại; kèm một hàm đúng để giữ và một chỗ dùng set làm mất thứ tự khi đề yêu cầu giữ thứ tự; nhật ký giữ – sửa – loại bỏ.
- Tầng Nâng cao (ngoài giờ, theo sheet "Theo dõi giảm tải"): `_resize` khi hệ số tải vượt 0,75 (gấp đôi, băm lại); `__hash__`/`__eq__` để dùng đối tượng tự định nghĩa làm khóa dict.
- Cấm: open addressing, sắp xếp tự cài, hai con trỏ, tìm cặp có tổng bằng x (Session 21), type hints.

```
Session 14 - Thuc hanh Bang bam va tra cuu voi dict set/
  Bai thuc hanh/ (lab_guide.md, starter/, Tai lieu giang vien/)
  Bai tong hop tren lop/
  Bai thuc hanh ve nha/
```

## 4Z. Bổ sung cho mọi buổi (2026-11-06)

- Buổi lý thuyết (01, 03, 05, 07, 09): thêm `Bai tap ve nha/` (ngân hàng 16 bài, 4 mức × 4, phạm vi buổi đó và các buổi trước) và `Video/popup.md` cho mỗi lesson (2-3 câu).
- Buổi thực hành (02, 04, 06, 08): lab Bắt buộc rút còn khoảng 90 phút (chặng ít cốt lõi nhất chuyển sang Nâng cao, giữ bài phản biện mã AI); thêm `Bai tong hop tren lop/` (30 phút) và `Bai thuc hanh ve nha/` (60-90 phút), tổng hợp các buổi trước.
- Công cụ tự kiểm tra: trước Session 04 dùng tệp `kiem_tra.py` với `assert` (chạy `python kiem_tra.py`); từ Session 04 dùng pytest ở mức đã dạy.

## 5. Bộ tài nguyên và thư mục

Theo `docs/ks26/KS26_AI_FIRST.md` mục 4. Gốc thư mục học liệu trên máy: `Desktop/KS26_hoc_lieu/IT-301 CTDL GT/`.

```
Session 01 - Ly thuyet Tong quan CTDL GT va do phuc tap/
  Lesson 01 - Gioi thieu mon hoc va vai tro cua thuat toan/
    Bai doc/            reading.md, reading.html
    Cau hoi bai doc/    reading_questions.md
    Quizz lesson/       quiz.md
    Video/              SCRIPT.md
```

## 6. Kiểm chứng

- Mọi đoạn mã chạy thật bằng CPython; kết quả in ra chép nguyên văn. Số đo thời gian ghi rõ là đo trên máy kiểm thử và so sánh theo tỉ lệ.
- Ngoài kho mã Learning-Material: tự làm các bước ở `docs/ks26/KS26_AI_FIRST.md` mục 5 và ghi trong báo cáo.
