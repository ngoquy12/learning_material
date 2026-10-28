## Quy tắc chung cho mọi môn

### Cấu trúc bài đọc và kiểm định tự động

- Bài đọc có đúng 5 mục với ID `section-1` đến `section-5`; mỗi mục tối thiểu 500 ký tự. Tổng độ dài theo ngân sách 15 phút đọc (1.500-2.000 từ, `core/reading_budget.py`), không đo bằng KB.
- Mỗi thẻ `<img>` có chú thích ngay bên dưới bằng `<figcaption>` hoặc `<i>...</i>`.
- Mọi thẻ `<table>` bọc trong `<div class="overflow-x-auto">` để không vỡ giao diện trên di động.
- Đóng đủ cặp thẻ HTML, `<pre><code class="language-xxx">...</code></pre>` và khối SVG; không để nội dung bị cắt xén giữa chừng. Khối mã Markdown đóng bằng đúng ba dấu backtick, không kèm tên ngôn ngữ ở thẻ đóng.
- Mã ví dụ đặt trong `<pre><code>`; Mục 3 có đủ 3.1, 3.2, 3.3. Mỗi mục con ở Mục 2 có khối minh họa cú pháp riêng.
- Trước mỗi khối chạy mã có khung "Yêu cầu bài toán thực hành" nêu ngữ cảnh, ràng buộc kỹ thuật và kết quả đầu ra kỳ vọng.
- Không để biến template chưa render (ví dụ `{clean_title}`) hoặc khối trực quan bị lặp.
- Hộp mã dùng đúng một lớp khung bọc trực tiếp ngoài mã; không lồng hai lớp khung.
- Tiêu đề, mục lục slide và nhãn giữ nguyên tiếng Việt có dấu 100% (không snake_case, không tiếng Việt không dấu); không dùng văn bản rập khuôn hay khái niệm lạc đề.

### Giao diện, màu sắc, ký hiệu

- Cấm emoji và ký tự biểu tượng Unicode (mũi tên, dấu tích, hình tròn màu...) trong bài đọc, mã, Quiz JSON. Thay bằng nhãn chữ như `Lưu ý:`, `Mẹo:`, `Cảnh báo:` (KHÔNG dùng thẻ ngoặc vuông viết hoa kiểu `[NOTE]`) hoặc Phosphor Icons `<i class="ph-bold ph-*"></i>`.
- Giữ chuẩn Light Mode 100%: không dùng tiền tố `dark:`, không dùng nền tối (`bg-slate-900`, `bg-black`, `bg-slate-900/60`, mã `#020617`), không phối nền tối với `text-slate-700`.
- Trên khung nền sáng pastel (`bg-amber-50`, `bg-rose-50`, `bg-emerald-50`...) dùng chữ tối (`text-slate-800`, `text-slate-900`, `text-amber-950`...), không dùng `text-white`, `text-slate-50`, `text-sky-300`. Khung `#viz-console` phải đạt độ tương phản Light Mode.
- Không dùng cụm từ sáo rỗng của AI; danh sách từ cấm chỉ có một bản ở `core/harness/text_rules.py`. Dùng "Lỗi thường gặp", "Ngoại lệ cần lưu ý", "Lưu ý thực tế".
- Khung hiển thị mã: nhãn tiêu đề phải ghi đúng tên và phiên bản công nghệ của bài, không nhầm sang ngôn ngữ khác. Thuộc tính class dùng nhãn ngôn ngữ chuẩn viết thường (`language-python`, `language-bash`), không chèn chuỗi tech stack dài, không lặp thuộc tính `class` trong một thẻ.
- Khối mã ngoặc nhọn và toán tử so sánh (`<`, `>`, `<=`, `>=`) nhúng vào HTML phải mã hóa thực thể (`&lt;`, `&gt;`) để tránh cắt xén cú pháp.
- Khối mã tương đối dài, bổ sung có thể bọc trong `<details><summary>...</summary>...</details>` đạt chuẩn truy cập WCAG.
- Thẻ so sánh ĐÚNG/SAI: cả hai cột đều có mã hoàn chỉnh và đóng đủ thẻ.

### Phạm vi kiến thức và bối cảnh nghiệp vụ

- Chỉ dùng cú pháp, thuật ngữ, kiểu dữ liệu, hàm đã dạy đến bài hiện tại; không nhắc khái niệm chưa học ở bất cứ đâu (mã chạy, chú thích, tên biến, lệnh, tiêu đề, giải thích). Danh sách cấm cụ thể lấy từ `forbidden_scope` của bài.
- Bài mở đầu về một công cụ hoặc phương pháp không đưa lệnh thực hành của các bài sau vào nội dung.
- Một bài chỉ dùng MỘT bối cảnh nghiệp vụ được giao (`chosen_domain` khi có; chế độ `--domain none` thì không gắn miền cụ thể); tên biến, tên hàm, chuỗi in ra đồng nhất theo bối cảnh đó.
- Mã trong khối trực quan và khối chạy thử phải là mã thật gắn với chủ đề bài; cấm hàm mẫu chung chung (`processContext()`, `executeStepLogic()`, `load_input_parameters()`).
- Khối trực quan từng bước: khai báo đầy đủ mảng `window.vizSteps` trong thẻ `<script>` trước khi `runVizStep()` và `updateRamMonitor()` truy xuất; thứ tự trace đi đúng vào phương thức/hàm được gọi thay vì chạy tuyến tính. Bài thực hành cấu trúc điều khiển cần canvas trạng thái biến, bộ nút điều khiển (Bắt đầu, Tạm dừng, Từng bước, Đặt lại), Code Tracker có lớp `active-line` đồng bộ dòng thực thi, và khi phù hợp có ô nhập hoặc thanh trượt để người học chỉnh giá trị.
- Id phần tử HTML phải khớp 1-1 với bộ chọn JavaScript (`getElementById`); chữ ký hàm gắn sự kiện khớp thuộc tính `onclick` (ví dụ `copyCode(this, 'id')`). Khi ghi log vào `innerText` dùng ký tự gốc (`&&`), không dùng thực thể `&amp;&amp;`.
- Bài tự kiểm tra: số lựa chọn A, B, C, D trong HTML khớp phím đáp án cấu hình trong hàm `checkSelfTest()`.

### Chuẩn đầu ra và Quiz

- Chuẩn đầu ra (kể cả nhóm `remembering_understanding`) dùng động từ Bloom đo lường được: "Liệt kê được", "Nêu được", "Trình bày được", "Giải thích được", "Viết được", "Phân biệt được", "Chỉ ra được", "Xây dựng", "Mô phỏng". Không dùng "Hiểu", "Hiểu rõ", "Ghi nhớ", "Nắm vững", "Thực hành" làm động từ chuẩn đầu ra.
- Quiz JSON (`question`, `options`, `explanation`) phải độc lập, khách quan: cấm cụm viện dẫn ngữ cảnh trung gian như "trong bài đọc", "dựa vào bài đọc", "theo bài học", "theo đoạn văn trên", "đã đề cập", "theo mã trên", "trong kịch bản".
- Khối mã Markdown trong trường `question` đóng bằng ba dấu backtick trơn.
- Bài thực hành chỉ dùng kịch bản kiểm thử viết sẵn khi chưa dạy công cụ kiểm thử; không yêu cầu người học tự xây dựng test case bằng công cụ chưa học.

### Môi trường và hệ điều hành

- Windows UTF-8: khi xử lý tiếng Việt, cấu hình `sys.stdout.reconfigure(encoding='utf-8')` và `sys.stderr.reconfigure(encoding='utf-8')`; đặt biến môi trường `PYTHONIOENCODING=utf-8` cho tiến trình con để tránh `UnicodeEncodeError` do mã hóa mặc định CP1252.
- Phát hiện môi trường ảo bằng `sys.prefix != sys.base_prefix`.
- Bài có `input()` khi kiểm thử trong sandbox phải dùng dữ liệu giả hoặc stub (`unittest.mock.patch`) để tránh treo `TimeoutExpired`.

### Kiểm chứng trước khi giao

- Mọi đoạn mã, truy vấn, kết quả in ra, mã trạng thái và đáp án quiz trong tài liệu phải được CHẠY THẬT rồi chép đúng kết quả; không tự tính tay. Câu dạng "dự đoán" có ba đáp án sai thật sự sai.
- Bài tập: đáp án mẫu qua 100% test; mã khởi tạo chạy được (không lỗi cú pháp) nhưng phần lớn test đỏ; thử ít nhất 6 lời giải sai điển hình, mỗi lần có test đỏ, ghi đúng số đỏ vào hướng dẫn giảng viên. Chạy lặp 3 lần để thấy test ổn định.
- Lỗi mà test không bắt được (ví dụ quên `return` trước khi trả lỗi, `key={index}`) ghi riêng trong hướng dẫn giảng viên để chấm ở mục chất lượng mã.
- Test không phụ thuộc đồng hồ thật, số ngẫu nhiên hay múi giờ máy: không khẳng định chuỗi `createdAt`; timer dùng fake timers; thời gian chờ đủ lớn cho máy chậm.
- Kết quả mong đợi trong lab (log máy chủ, thân JSON, hàng trong bảng) lấy từ lần chạy thật; tên cơ sở dữ liệu và cổng đặt thay đúng như tài liệu hướng dẫn sinh viên.
- Số từ bài đọc đếm một cách thống nhất (cả mã, không tính mô phỏng); đề bài 350-700 từ chữ (không tính khối mã và bảng).
