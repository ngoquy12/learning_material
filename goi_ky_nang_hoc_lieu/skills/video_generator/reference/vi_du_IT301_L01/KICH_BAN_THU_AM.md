# Kịch bản thu âm – Lesson 01: Giới thiệu môn học và vai trò của thuật toán

Môn: IT-301 Cấu trúc dữ liệu và giải thuật I · 11 phân cảnh · Thời lượng dự kiến: xem dòng cuối mục "Cách thu âm"

Video nói phần chính của bài đọc theo giọng giảng bài. Ví dụ chi tiết, mã đầy đủ và câu tự kiểm tra để sinh viên xem trong bài đọc.

## Cách thu âm

- **Cách 1 (nên dùng):** mỗi phân cảnh một file, đặt tên `canh01.m4a` đến `canh11.m4a`. Đọc vấp câu nào thì thu lại riêng file đó.
- **Cách 2:** thu một file liền, **nghỉ khoảng 3 giây giữa hai phân cảnh** để tách file theo khoảng lặng.
- Định dạng `.m4a` hoặc `.wav`. Phòng yên tĩnh, micro cách miệng 15–20 cm, giữ nguyên khoảng cách suốt buổi thu.
- Đọc như đang giảng cho lớp: giọng vui, có lên xuống ở câu hỏi. Không cần đọc đúng từng chữ; anh thấy chỗ nào nói chưa thuận miệng thì cứ nói theo cách của mình, miễn giữ đúng ý và đúng các con số.
- Chữ **in đậm** là chỗ nên nhấn giọng.
- Tên tiếng Anh (find student, return None, Index Error) đọc theo thói quen của anh, giữ giống nhau suốt video.
- Thời lượng dự kiến khoảng 6 đến 6 phút 30 giây ở tốc độ giảng bài tự nhiên. Video sẽ khớp theo độ dài giọng thật.

---

## Phân cảnh 1 – Mở đầu
File: `canh01`

> Chào mừng các bạn đến với buổi học hôm nay. Trong nội dung bài học này, chúng ta sẽ cùng nhau làm quen với môn **Cấu trúc dữ liệu và giải thuật một**, rồi đi vào nội dung đầu tiên của môn: **thuật toán là gì**, và làm sao biết một thuật toán **tốt hay chưa tốt**.

Hình: tên bài, logo Rikkei Education, hai ý "Định hướng môn học" và "Thuật toán và cách đánh giá".

## Phân cảnh 2 – Môn học này học gì
File: `canh02`

> Trước hết, môn học này gồm những gì? Môn học của chúng ta có **bốn chặng**. Đầu tiên, các em học cách đo xem một thuật toán chạy nhanh hay chậm, và làm quen với đệ quy. Tiếp theo, chúng ta tự tay xây những cấu trúc dữ liệu quen thuộc như danh sách liên kết, ngăn xếp, hàng đợi. Chặng thứ ba là tra cứu, sắp xếp và tìm kiếm, những việc mà phần mềm nào cũng làm hằng ngày. Và chặng cuối là tối ưu lời giải, kiểm thử, và **đọc mã do trí tuệ nhân tạo viết** để xem nó đúng hay sai.

Hình: bốn thẻ chặng hiện lần lượt theo lời nói.

## Phân cảnh 3 – Học xong làm được gì
File: `canh03`

> Vậy học xong, các em làm được gì? Các em nhìn một đoạn mã là **ước lượng được** nó chạy nhanh hay chậm khi dữ liệu lớn lên, **tự cài đặt được** các cấu trúc dữ liệu, và khi trí tuệ nhân tạo đưa cho một đoạn mã thì đủ sức **chỉ ra chỗ sai** rồi sửa lại. Cuối môn, mỗi bạn làm một ứng dụng Python dùng chính thư viện do mình viết. Và đây cũng là kiến thức gần như chắc chắn gặp lại khi các em đi phỏng vấn.

Hình: ba thẻ "Làm được gì" hiện lần lượt; sau đó thẻ "Sản phẩm cuối môn" và nhãn "Phỏng vấn".

## Phân cảnh 4 – Bài toán thực tế
File: `canh04`

> Giờ mình đi vào nội dung đầu tiên của môn. Các em thử hình dung thế này. Ở nền tảng học trực tuyến nền tảng học trực tuyến, mỗi khi có học viên gọi lên tổng đài, chị Lan nhập mã học viên để xem tên. Năm đầu chỉ có hai trăm học viên, gõ mã xong là kết quả hiện ra **ngay lập tức**. Hai năm sau, số học viên lên tới **năm trăm nghìn**, và lần nào tra cứu cũng phải chờ, dù mã nguồn **không hề thay đổi một dòng nào**. Vậy tại sao lại chậm đi? Muốn trả lời, chúng ta cần bắt đầu từ khái niệm thuật toán.

Hình: hai khung "200 học viên – hiện ngay" và "500.000 học viên – phải chờ"; dấu hỏi lớn ở cuối.

## Phân cảnh 5 – Thuật toán là gì
File: `canh05`

> Vậy thuật toán là gì? Nói đơn giản, **thuật toán là một dãy bước rõ ràng, giúp biến đầu vào thành đầu ra**. Với chị Lan, đầu vào là danh sách học viên và mã cần tìm, còn đầu ra là tên học viên, hoặc giá trị rỗng nếu không có ai mang mã đó. Các bước thì rất tự nhiên: xét lần lượt từng học viên, gặp mã trùng thì trả về tên, xét hết mà không thấy thì trả về giá trị rỗng. Viết bằng Python, ba bước này chính là hàm tìm học viên với một vòng lặp. Cách xét lần lượt từ đầu đến cuối như vậy gọi là **tìm kiếm tuần tự**.

Hình: thẻ Đầu vào – Đầu ra – Các bước; sau đó hiện hàm `find_student`, dòng đang nói được tô sáng.

## Phân cảnh 6 – Tính đúng và tính dừng
File: `canh06`

> Nhưng viết ra được thì chưa đủ, thuật toán còn phải có hai tính chất. Một là **tính đúng**: đầu vào hợp lệ nào cũng cho kết quả đúng, kể cả khi mã không có trong danh sách. Hai là **tính dừng**: thuật toán phải kết thúc, không chạy mãi, cũng không dừng giữa chừng vì lỗi. Hàm của chúng ta có đủ cả hai: vòng lặp tự dừng sau học viên cuối cùng, còn dòng trả về giá trị rỗng lo cho trường hợp không tìm thấy.

Hình: hai thẻ "Tính đúng", "Tính dừng"; tô sáng vòng `for` rồi dòng `return None`.

## Phân cảnh 7 – Đếm số bước
File: `canh07`

> Còn khi hai thuật toán cùng đúng, làm sao biết cái nào nhanh hơn? Chắc nhiều bạn nghĩ ngay đến bấm giờ. Nhưng số giây lại phụ thuộc vào máy, nên chúng ta **đếm số bước**, ở đây là số lần so sánh mã. Với ba học viên: tìm mã đứng đầu chỉ cần một bước, mã đứng cuối mất ba bước. Còn mã không có thì sao? Cũng ba bước, vì phải xét hết mới dám nói là không có. Gọi n là số học viên, thì **tìm kiếm tuần tự cần nhiều nhất n bước**. Hai trăm học viên thì nhiều nhất hai trăm bước, còn năm trăm nghìn học viên thì có thể lên tới năm trăm nghìn bước. Đó chính là lý do chị Lan phải chờ.

Hình: bảng ba dòng (đứng đầu: 1, đứng cuối: 3, không có: 3) hiện từng dòng; sau đó "n = 200 → 200 bước", "n = 500.000 → 500.000 bước".

## Phân cảnh 8 – Ba ví dụ trong bài đọc
File: `canh08`

> Để luyện đúng ba ý vừa rồi, bài đọc có ba ví dụ: mô tả thuật toán kiểm tra học phí, chạy thử hàm với mã có, mã không có và danh sách rỗng, và một ví dụ khá bất ngờ: hai cách tìm cùng đúng, nhưng một cách mất **một nghìn bước**, cách kia chỉ **năm mươi mốt bước**.

Hình: ba thẻ Ví dụ 1, 2, 3 như trong bài đọc; thẻ 3 mở ra hai cột "1.000 bước" và "51 bước".

## Phân cảnh 9 – Lỗi thường gặp: quên trường hợp không tìm thấy
File: `canh09`

> Còn khi viết sai, lỗi thường nằm ở đâu? Có bạn viết hàm tìm học viên bằng vòng lặp điều kiện, vòng lặp chỉ dừng khi gặp đúng mã cần tìm. Thử với mã có thì chạy đúng, thế là yên tâm nộp bài. Nhưng nếu tìm một mã không hề có trong danh sách thì sao? Mình theo dõi biến i nào: không, một, hai, không lần nào khớp, rồi i tăng lên ba. Danh sách chỉ có ba phần tử, đánh số từ không đến hai, **làm gì có vị trí số ba**, thế là Python báo lỗi chỉ số vượt phạm vi. Thuật toán dừng vì lỗi, tức là vi phạm tính dừng. Cách sửa là dùng vòng lặp và trả về giá trị rỗng, và từ nay mỗi khi viết hàm tìm kiếm, các em **luôn thử thêm một mã không có và một danh sách rỗng**.

Hình: hàm `find_student_bad` khung đỏ; bảng theo dõi `i` = 0, 1, 2, 3 hiện từng dòng; dòng cuối đỏ "IndexError: list index out of range".

## Phân cảnh 10 – Lỗi thường gặp: kết luận sau một lần chạy nhỏ
File: `canh10`

> Thế còn lỗi thứ hai? Nó khó nhận ra hơn một chút. Có bạn thử hàm với năm học viên, thấy kết quả hiện ra ngay, liền kết luận hàm đã đủ nhanh. Năm học viên thì đúng là chỉ mất nhiều nhất năm bước, nhưng dữ liệu thật có tới năm trăm nghìn học viên cơ. Vì vậy, trước khi kết luận, các em **đếm số bước theo n**, rồi thay n bằng kích thước dữ liệu thật.

Hình: hai cột "Dữ liệu thử: 5 bước" và "Dữ liệu thật: 500.000 bước".

## Phân cảnh 11 – Kết luận
File: `canh11`

> Trước khi kết thúc, mình gom lại ba ý chính. Một, thuật toán là dãy bước biến đầu vào thành đầu ra. Hai, một thuật toán dùng được phải **đúng** và phải **dừng**. Ba, để so sánh hai thuật toán, chúng ta **đếm số bước theo n**. Bây giờ các em mở bài đọc, chạy thử ba ví dụ, bấm vào phần mô phỏng để tận mắt thấy số bước thay đổi, rồi làm phần tự kiểm tra ở cuối bài. Cảm ơn các em đã theo dõi, hẹn gặp lại trong các bài học tiếp theo.

Hình: ba ý tóm tắt hiện lần lượt; nút "Mở bài đọc"; logo Rikkei Education.
