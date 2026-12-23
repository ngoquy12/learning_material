// Sinh tự động từ KICH_BAN_THU_AM.md bởi scripts/build_script_ts.py. Không sửa tay.
export type SceneText = {id: string; title: string; text: string};
export const META = {"lesson": "Lesson 01", "title": "Giới thiệu môn học và vai trò của thuật toán", "course": "IT-301 Cấu trúc dữ liệu và giải thuật I", "header": "IT-301 Cấu trúc dữ liệu và giải thuật I · Lesson 01"};
export const SCENES: SceneText[] = [
  {
    "id": "canh01",
    "title": "Mở đầu",
    "text": "Chào mừng các em đã quay trở lại với hệ thống E-learning của Rikkei Education. Trong nội dung bài học này, chúng ta sẽ cùng nhau làm quen với môn Cấu trúc dữ liệu và giải thuật một, rồi đi vào nội dung đầu tiên của môn: thuật toán là gì, và làm sao biết một thuật toán tốt hay chưa tốt."
  },
  {
    "id": "canh02",
    "title": "Môn học này học gì",
    "text": "Môn học của chúng ta có bốn chặng. Đầu tiên, các em học cách đo xem một thuật toán chạy nhanh hay chậm, và làm quen với đệ quy. Tiếp theo, chúng ta tự tay xây những cấu trúc dữ liệu quen thuộc như danh sách liên kết, ngăn xếp, hàng đợi. Chặng thứ ba là tra cứu, sắp xếp và tìm kiếm, những việc mà phần mềm nào cũng làm hằng ngày. Và chặng cuối là tối ưu lời giải, kiểm thử, và đọc mã do AI viết để xem nó đúng hay sai."
  },
  {
    "id": "canh03",
    "title": "Học xong làm được gì",
    "text": "Vậy học xong, các em làm được gì? Các em nhìn một đoạn mã là ước lượng được nó chạy nhanh hay chậm khi dữ liệu lớn lên, tự cài đặt được các cấu trúc dữ liệu, và khi AI đưa cho một đoạn mã thì đủ sức chỉ ra chỗ sai rồi sửa lại. Cuối môn, mỗi bạn làm một ứng dụng Python dùng chính thư viện do mình viết. Và đây cũng là kiến thức gần như chắc chắn gặp lại khi các em đi phỏng vấn."
  },
  {
    "id": "canh04",
    "title": "Bài toán thực tế",
    "text": "Bây giờ chúng ta cùng chuyển sang phần tiếp theo. Các em thử hình dung thế này. Ở nền tảng học trực tuyến Rikkei Learn, mỗi khi có học viên gọi lên tổng đài, chị Lan nhập mã học viên để xem tên. Năm đầu chỉ có hai trăm học viên, gõ mã xong là kết quả hiện ra ngay lập tức. Hai năm sau, số học viên lên tới năm trăm nghìn, và lần nào tra cứu cũng phải chờ, dù mã nguồn không hề thay đổi một dòng nào. Vậy tại sao lại chậm đi? Muốn trả lời, chúng ta cần hiểu thuật toán là gì."
  },
  {
    "id": "canh05",
    "title": "Thuật toán là gì",
    "text": "Nói đơn giản, thuật toán là một dãy bước rõ ràng, giúp biến đầu vào thành đầu ra. Với chị Lan, đầu vào là danh sách học viên và mã cần tìm, còn đầu ra là tên học viên, hoặc None nếu không có ai mang mã đó. Các bước thì rất tự nhiên: xét lần lượt từng học viên, gặp mã trùng thì trả về tên, xét hết mà không thấy thì trả về None. Viết bằng Python, ba bước này chính là hàm find student với một vòng for. Cách xét lần lượt từ đầu đến cuối như vậy gọi là tìm kiếm tuần tự."
  },
  {
    "id": "canh06",
    "title": "Tính đúng và tính dừng",
    "text": "Nhưng viết ra được thì chưa đủ, thuật toán còn phải có hai tính chất. Một là tính đúng: đầu vào hợp lệ nào cũng cho kết quả đúng, kể cả khi mã không có trong danh sách. Hai là tính dừng: thuật toán phải kết thúc, không chạy mãi, cũng không dừng giữa chừng vì lỗi. Hàm của chúng ta có đủ cả hai: vòng for tự dừng sau học viên cuối cùng, còn dòng return None lo cho trường hợp không tìm thấy."
  },
  {
    "id": "canh07",
    "title": "Đếm số bước",
    "text": "Bây giờ đến một câu hỏi quan trọng: hai thuật toán cùng đúng, làm sao biết cái nào nhanh hơn? Chắc nhiều bạn nghĩ ngay đến bấm giờ. Nhưng số giây lại phụ thuộc vào máy, nên chúng ta đếm số bước, ở đây là số lần so sánh mã. Với ba học viên: tìm mã đứng đầu chỉ cần một bước, mã đứng cuối mất ba bước. Còn mã không có thì sao? Cũng ba bước, vì phải xét hết mới dám nói là không có. Gọi n là số học viên, thì tìm kiếm tuần tự cần nhiều nhất n bước. Hai trăm học viên thì nhiều nhất hai trăm bước, còn năm trăm nghìn học viên thì có thể lên tới năm trăm nghìn bước. Đó chính là lý do chị Lan phải chờ."
  },
  {
    "id": "canh08",
    "title": "Ba ví dụ trong bài đọc",
    "text": "Trong bài đọc có ba ví dụ để các em luyện đúng ba ý vừa rồi: mô tả thuật toán kiểm tra học phí, chạy thử hàm với mã có, mã không có và danh sách rỗng, và một ví dụ khá bất ngờ: hai cách tìm cùng đúng, nhưng một cách mất một nghìn bước, cách kia chỉ năm mươi mốt bước."
  },
  {
    "id": "canh09",
    "title": "Lỗi thường gặp: quên trường hợp không tìm thấy",
    "text": "Các em lưu ý phần quan trọng sau đây. Có bạn viết hàm tìm học viên bằng vòng while, vòng lặp chỉ dừng khi gặp đúng mã cần tìm. Thử với mã có thì chạy đúng, thế là yên tâm nộp bài. Nhưng nếu tìm mã R L hai không không không, một mã không hề có, thì sao? Mình theo dõi biến i nào: không, một, hai, không lần nào khớp, rồi i tăng lên ba. Danh sách chỉ có ba phần tử, đánh số từ không đến hai, làm gì có vị trí số ba, thế là Python báo lỗi Index Error. Thuật toán dừng vì lỗi, tức là vi phạm tính dừng. Cách sửa là dùng vòng for và return None, và từ nay mỗi khi viết hàm tìm kiếm, các em luôn thử thêm một mã không có và một danh sách rỗng."
  },
  {
    "id": "canh10",
    "title": "Lỗi thường gặp: kết luận sau một lần chạy nhỏ",
    "text": "Lỗi thứ hai thì khó nhận ra hơn một chút. Có bạn thử hàm với năm học viên, thấy kết quả hiện ra ngay, liền kết luận hàm đã đủ nhanh. Năm học viên thì đúng là chỉ mất nhiều nhất năm bước, nhưng dữ liệu thật có tới năm trăm nghìn học viên cơ. Vì vậy, trước khi kết luận, các em đếm số bước theo n, rồi thay n bằng kích thước dữ liệu thật."
  },
  {
    "id": "canh11",
    "title": "Kết luận",
    "text": "Tóm lại, qua bài học này các em cần nhớ ba ý. Một, thuật toán là dãy bước biến đầu vào thành đầu ra. Hai, một thuật toán dùng được phải đúng và phải dừng. Ba, để so sánh hai thuật toán, chúng ta đếm số bước theo n. Bây giờ các em mở bài đọc, chạy thử ba ví dụ, bấm vào phần mô phỏng để tận mắt thấy số bước thay đổi, rồi làm phần tự kiểm tra ở cuối bài. Cảm ơn các em đã theo dõi, hẹn gặp lại trong các bài học tiếp theo."
  }
];
