## Quy tắc chung cho mọi môn

### Cấu trúc bài đọc và kiểm định tự động

- Bài đọc có đúng 5 mục với ID `section-1` đến `section-5`. Tổng độ dài theo ngân sách 15 phút đọc (văn bản không tính mã 1.000–1.300 từ, trần 1.400, lesson đầu môn 1.700; `core/reading_budget.py`), không đo bằng KB.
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
- Trang nền sáng: không dùng tiền tố `dark:`; nền trang, mục, thẻ và khung thông báo không dùng nền tối (`bg-slate-900`, `bg-black`, mã `#020617`). Chỉ khung mã và console được dùng nền tối (hệ KS26: `#171719`). Không phối nền tối với `text-slate-700`.
- Trên khung nền sáng pastel (`bg-amber-50`, `bg-rose-50`, `bg-emerald-50`...) dùng chữ tối (`text-slate-800`, `text-slate-900`, `text-amber-950`...), không dùng `text-white`, `text-slate-50`, `text-sky-300`. Khung `#viz-console` phải đạt độ tương phản Light Mode.
- Không dùng cụm từ sáo rỗng của AI; danh sách từ cấm chỉ có một bản ở `core/harness/text_rules.py`. Dùng "Lỗi thường gặp", "Ngoại lệ cần lưu ý", "Lưu ý thực tế".
- Khung hiển thị mã: nhãn tiêu đề phải ghi đúng tên và phiên bản công nghệ của bài, không nhầm sang ngôn ngữ khác. Thuộc tính class dùng nhãn ngôn ngữ chuẩn viết thường (`language-python`, `language-bash`), không chèn chuỗi tech stack dài, không lặp thuộc tính `class` trong một thẻ.
- Khối mã ngoặc nhọn và toán tử so sánh (`<`, `>`, `<=`, `>=`) nhúng vào HTML phải mã hóa thực thể (`&lt;`, `&gt;`) để tránh cắt xén cú pháp.
- Khối mã tương đối dài, bổ sung có thể bọc trong `<details><summary>...</summary>...</details>` đạt chuẩn truy cập WCAG.
- Lỗi thường gặp trong bài đọc viết theo bốn phần, mỗi nhãn một đoạn: Tình huống, Chạy thử, Vì sao, Cách sửa; môn có mã thêm khối mã sai đặt trước Chạy thử. Không ghép hai cột mã đúng và mã sai; Cách sửa chỉ tới đoạn mã đúng đã có trong bài.

### Phạm vi kiến thức và bối cảnh nghiệp vụ

- Chỉ dùng cú pháp, thuật ngữ, kiểu dữ liệu, hàm đã dạy đến bài hiện tại; không nhắc khái niệm chưa học ở bất cứ đâu (mã chạy, chú thích, tên biến, lệnh, tiêu đề, giải thích). Danh sách cấm cụ thể lấy từ `forbidden_scope` của bài.
- Bài mở đầu về một công cụ hoặc phương pháp không đưa lệnh thực hành của các bài sau vào nội dung.
- Không dùng phép so sánh hay ví dụ mà người đọc phải biết thuật toán hoặc khái niệm của bài sau mới hiểu được (người đọc hiểu ngược ý); nói bằng lời thường (ví dụ "nhiều nhất n bước" thay cho tên một ký hiệu độ phức tạp chưa dạy).
- Mục 3 áp dụng lần lượt từng ý của Mục 2 trên cùng một bối cảnh; ví dụ chỉ gọi lại một hàm thư viện hay lặp Mục 2 với số lớn hơn là lệch mạch. Mọi con số nêu trong bài có dữ liệu minh họa đi kèm.
- Một bài chỉ dùng MỘT bối cảnh nghiệp vụ được giao (`chosen_domain` khi có; chế độ `--domain none` thì không gắn miền cụ thể); tên biến, tên hàm, chuỗi in ra đồng nhất theo bối cảnh đó.
- Mã trong khối trực quan và khối chạy thử phải là mã thật gắn với chủ đề bài; cấm hàm mẫu chung chung (`processContext()`, `executeStepLogic()`, `load_input_parameters()`).
- Khối trực quan từng bước: khai báo đầy đủ mảng `window.vizSteps` trong thẻ `<script>` trước khi `runVizStep()` và `updateRamMonitor()` truy xuất; thứ tự trace đi đúng vào phương thức/hàm được gọi thay vì chạy tuyến tính. Bài thực hành cấu trúc điều khiển cần canvas trạng thái biến, bộ nút điều khiển (Bước trước, Tiếp theo, Đặt lại, Tự động chạy), Code Tracker có lớp `active-line` đồng bộ dòng thực thi; không thêm ô nhập hay điều khiển khác. Mỗi trang tối đa 1 mô phỏng.
- Id phần tử HTML phải khớp 1-1 với bộ chọn JavaScript (`getElementById`); chữ ký hàm gắn sự kiện khớp thuộc tính `onclick` (ví dụ `copyCode(this, 'id')`). Khi ghi log vào `innerText` dùng ký tự gốc (`&&`), không dùng thực thể `&amp;&amp;`.
- Bài tự kiểm tra: số lựa chọn A, B, C, D trong HTML khớp phím đáp án cấu hình trong hàm `checkSelfTest()`.

### Chuẩn đầu ra và Quiz

- Chuẩn đầu ra (kể cả nhóm `remembering_understanding`) dùng động từ Bloom đo lường được: "Liệt kê được", "Nêu được", "Trình bày được", "Giải thích được", "Viết được", "Phân biệt được", "Chỉ ra được", "Xây dựng", "Mô phỏng". Không dùng "Hiểu", "Hiểu rõ", "Ghi nhớ", "Nắm vững", "Thực hành" làm động từ chuẩn đầu ra.
- Quiz JSON (`question`, `options`, `explanation`) phải độc lập, khách quan: cấm cụm viện dẫn ngữ cảnh trung gian như "trong bài đọc", "dựa vào bài đọc", "theo bài học", "theo đoạn văn trên", "đã đề cập", "theo mã trên", "trong kịch bản".
- Khối mã Markdown trong trường `question` đóng bằng ba dấu backtick trơn.
- Phương án nhiễu hợp lý và cùng độ dài: đáp án đúng không dài hơn phương án sai từ 1,5 lần trở lên; phương án sai phải liên quan câu hỏi; phương án "sai" không được đúng trong một cách hiểu khác (khi cần, nêu giả thiết trong câu hỏi, ví dụ "trên danh sách đã có 2 phần tử"). Bài chọn cấu trúc hoặc cách làm chỉ khóa một đáp án khi đúng một lựa chọn là tốt nhất; còn lại chấp nhận mọi lựa chọn có lý.
- Bài thực hành chỉ dùng kịch bản kiểm thử viết sẵn khi chưa dạy công cụ kiểm thử; không yêu cầu người học tự xây dựng test case bằng công cụ chưa học.

### Môi trường và hệ điều hành

- Windows UTF-8: khi xử lý tiếng Việt, cấu hình `sys.stdout.reconfigure(encoding='utf-8')` và `sys.stderr.reconfigure(encoding='utf-8')`; đặt biến môi trường `PYTHONIOENCODING=utf-8` cho tiến trình con để tránh `UnicodeEncodeError` do mã hóa mặc định CP1252.
- Phát hiện môi trường ảo bằng `sys.prefix != sys.base_prefix`.
- Bài có `input()` khi kiểm thử trong sandbox phải dùng dữ liệu giả hoặc stub (`unittest.mock.patch`) để tránh treo `TimeoutExpired`.

### Kiểm chứng trước khi giao

- Mọi đoạn mã, truy vấn, kết quả in ra, mã trạng thái và đáp án quiz trong tài liệu phải được CHẠY THẬT rồi chép đúng kết quả; không tự tính tay. Câu dạng "dự đoán" có ba đáp án sai thật sự sai.
- Bài tập: đáp án mẫu qua 100% test; mã khởi tạo chạy được (không lỗi cú pháp) nhưng phần lớn test đỏ; thử ít nhất 6 lời giải sai điển hình, mỗi lần có test đỏ, ghi đúng số đỏ vào hướng dẫn giảng viên. Chạy lặp 3 lần để thấy test ổn định.
- Lỗi mà test không bắt được (ví dụ quên `return` trước khi trả lỗi, `key={index}`) ghi riêng trong hướng dẫn giảng viên để chấm ở mục chất lượng mã.
- Bộ chấm gọi công cụ kiểm thử bên ngoài (ví dụ `pytest`) phải kiểm tra công cụ đó đã cài trước khi chạy (`importlib.util.find_spec`); thiếu thì dừng và báo cài, không báo "bắt đủ lỗi" vì mọi lần chạy đều đỏ. Công cụ chấm test của người học chỉ tính test xanh với lời giải đúng.
- Bộ kiểm tra ẩn phải bắt lời giải sai mà test công khai bỏ lọt: lỗi bộ nhớ phụ, lỗi chi phí ẩn (so tỉ lệ thời gian khi n gấp 2 hoặc gấp 4, ngưỡng rộng), sửa dữ liệu đầu vào tại chỗ, sai liên kết ở trường hợp biên. Mỗi bài thử ít nhất một lời giải sai hợp lý và ghi kết quả vào ghi chú giảng viên.
- Số đo thời gian lấy khi máy rảnh (đo lúc máy bận làm số tuyệt đối cao gấp nhiều lần): dùng `timeit` lấy giá trị nhỏ nhất của nhiều lần lặp, đối chiếu với một mốc đã biết, lệch nhiều thì đo lại. Bài đọc chỉ nêu số đo khi dữ liệu bài học có số từ lần chạy thật; không có thì đếm số bước. Cùng một phép đo ở các bài khác nhau phải ra cùng cỡ số; so sánh theo tỉ lệ tăng khi n tăng, không theo giá trị tuyệt đối.
- Số liệu và thông báo lỗi trong bài phải đúng trên phiên bản thấp nhất của máy lab (ví dụ kích thước đối tượng, ranh giới độ sâu đệ quy, nguyên văn thông báo lỗi khác nhau giữa các bản). Chọn ví dụ cho cùng kết quả ở mọi bản được hỗ trợ, hoặc dùng mốc an toàn nằm xa ranh giới.
- Kết quả không cố định giữa các lần chạy (ví dụ `hash()` của chuỗi, thứ tự duyệt tập hợp chuỗi) không được in làm kết quả mong đợi hay đáp án; dùng hàm hoặc dữ liệu cố định do bài tự định nghĩa.
- Lời đọc video mô tả từng bước của một lỗi (ví dụ dịch sai chiều) phải được chạy thật và đối chiếu với chuỗi hiển thị trên màn hình.
- Test không phụ thuộc đồng hồ thật, số ngẫu nhiên hay múi giờ máy: không khẳng định chuỗi `createdAt`; timer dùng fake timers; thời gian chờ đủ lớn cho máy chậm.
- Kết quả mong đợi trong lab (log máy chủ, thân JSON, hàng trong bảng) lấy từ lần chạy thật; tên cơ sở dữ liệu và cổng đặt thay đúng như tài liệu hướng dẫn sinh viên.
- Số từ bài đọc đếm theo `core/reading_budget.py`: không tính mã, khối kết quả in ra và mô phỏng; bảng, phần tự kiểm tra và khối "Học cùng AI" có tính. Đề bài tập 350-700 từ chữ (không tính khối mã và bảng).
