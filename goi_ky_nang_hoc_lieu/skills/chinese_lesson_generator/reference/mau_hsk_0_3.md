# Mẫu quan sát từ môn HSK 0-3 trên lms-admin

Nguồn: trang chi tiết học liệu của môn HSK 0-3 (mã `XUEBA-01`) trên lms-admin, đọc bằng trình duyệt và công cụ `lms_get_course_outline`, `lms_get_lesson_content`. Chỉ ghi lại cái đã thấy; chỗ chưa xem được ghi rõ là chưa xem.

## 1. Cây môn học

- 18 buổi (chương). Buổi 1 đến 6 có học liệu đã duyệt (APPROVED); Buổi 7 đến 18 đang chờ duyệt (PENDING) và chưa có video, bài đọc.
- Buổi 1: Lesson 01 Ngữ âm, Lesson 02 Thanh mẫu, Lesson 03 HSK 3.0; bài tập về nhà 4 phần.
- Buổi 2: ba lesson trống (Bài khóa 2, Bài khóa 3, Ngữ âm), chưa có video, bài đọc, bài tập.
- Buổi 3: Lesson 01 Vận mẫu, 02 Thanh điệu và biến điệu thanh 3, 03 Bài khóa 1 và từ vựng, 04 và 05 Bài khóa 3, từ vựng và bài tập; bài tập 5 phần.
- Buổi 4 đến 6: mỗi buổi 4 lesson (Ngữ âm, Bài khóa 1, 2, 3); bài tập 5 phần cộng "Vở viết bài tập".
- Mỗi lesson đã duyệt gồm: Cấu hình video (liên kết YouTube, thời lượng 400 đến 650 giây), Tài liệu / Bài đọc (tệp HTML trên kho lưu trữ), Trắc nghiệm (quiz 5 câu liên kết). Tab "Câu hỏi bài học" của bài đọc để trống ở lesson đã mở.
- Quy trình giảng dạy theo loại tiết (Lý thuyết, Language Focus, Mini Project, Thực hành, Thi giữa môn, Communicative Practice) còn để trống.

## 2. Bài đọc kiểu `ngu_am` (Buổi 1 Lesson 01, "Ngữ âm tiếng Hán")

Mở đầu: dòng eyebrow `HSK 1 (HSK 3.0) · Buổi 1 · Lesson 01`, tiêu đề `语音 Ngữ âm tiếng Hán`, câu phụ nêu 11 thanh mẫu đầu tiên, khung "Sau bài này, bạn có thể" 4 ý, khung "Nội dung" 10 mục.

Mười mục: 1 Tiếng Hán gồm những gì (概述), 2 Pinyin và chữ Hán, 3 Cấu tạo âm tiết (so sánh với tiếng Việt, phân tích 6 âm tiết mẫu: māo 猫, jiě 姐, yú 鱼, èr 二, lǎo 老, tóng 同), 4 Thanh mẫu là gì, 5 Bốn nhóm thanh mẫu theo vị trí cấu âm, 6 Bật hơi và không bật hơi, 7 Hướng dẫn phát âm chi tiết, 8 Lỗi người Việt hay mắc, 9 Luyện tập (9.1 đọc to theo hàng, 9.2 tự kiểm tra 5 câu), 10 Tóm tắt.

Thành phần lặp lại: 8 bảng, mười nút "nghe" (giọng đọc của trình duyệt), các khung Mẹo nhớ, Lưu ý, Góc chuyên gia, Thử nghiệm tờ giấy; chân trang nói nút nghe chỉ để tham khảo.

Phông chữ trong trang: Be Vietnam Pro, Noto Sans SC, Segoe UI, Roboto, PingFang SC, Microsoft YaHei.

## 3. Bài đọc kiểu `bai_khoa` (Buổi 3 Lesson 03, "Bài khóa 1 và từ vựng")

Chín mục: 1 Bài khóa (câu dẫn cảnh, hai lời thoại 王一飞 và 陈天中, mỗi dòng gồm chữ Hán, pinyin, nghĩa), 2 Từ vựng 6 từ (请问, 你, 叫, 什么, 名字, 我) trong bảng `# | Từ | Pinyin | Từ loại | Nghĩa | Số nét`, 3 Giải thích từ vựng (mỗi từ một `h3`), 4 Trật tự câu cơ bản (Chủ ngữ, Vị ngữ, Tân ngữ), 5 Câu hỏi với 什么, 6 叫 hay 是, 7 Lỗi thường gặp (bảng Sai, Đúng, Giải thích), 8 Luyện tập (8.1 thay thế và luyện nói theo cặp, 8.2 tự kiểm tra 5 câu dạng `details`), 9 Tóm tắt.

Có 5 bảng, 5 phần tử `details`, nút nghe cho từng từ và câu.

## 4. Quiz lesson

Quiz "XUEBA - Session 01 - Lesson 01", 5 câu, một đáp án mỗi câu, tổng điểm hiển thị 5/100:

1. Theo cấu tạo ngữ âm tiếng Hán, một âm tiết gồm những thành phần nào? (câu này kết thúc bằng hai dấu hỏi)
2. Trong âm tiết "hǎo" (好), thanh mẫu và vận mẫu lần lượt là gì?
3. Thanh mẫu nào sau đây thuộc nhóm âm cuống lưỡi?
4. Cặp thanh mẫu nào chỉ khác nhau ở đặc điểm bật hơi / không bật hơi?
5. Âm tiết nào sau đây là âm tiết khuyết thanh mẫu (零声母)?

Quiz "XUEBA - Session 02 - Lesson 03" (gắn với Buổi 3 Lesson 03), 5 câu:

1. Từ 请问 (qǐngwèn) thường được dùng trong trường hợp nào? (đáp án đúng: khi muốn hỏi người khác một cách lịch sự; nhiễu: cảm ơn, chào tạm biệt, xin lỗi)
2. Câu hỏi tên nào dưới đây có trật tự từ đúng?
3. Trong câu 我叫陈天中。, thành phần "陈天中" đóng vai trò gì?
4. Từ 名字 (tên) được đọc đúng là:
5. A hỏi: 你叫什么名字？ Câu trả lời nào đúng?

Màn hình quiz của lms-admin không có ô giải thích riêng cho từng câu trong phần xem chi tiết; chỉ có nội dung, loại câu (1 đáp án hoặc nhiều đáp án), điểm số và danh sách đáp án.

## 5. Bài tập về nhà Buổi 1 (30 + 20 + 20 + 30 điểm)

| Phần | Hình thức | Mức | Câu |
|---|---|---|---|
| 1 Luyện phát âm, đề bài "Ghi âm" | Ghi âm | Dễ | `b – p – m – f` đọc từng thanh mẫu, mỗi âm hai lần; `d – t – n – l – g – k – h` đọc hai lượt; đóng hai vai đọc `王一飞：小语，你好！ / 小语：王老师，你好！` |
| 2 Trắc nghiệm, "Chọn phương án đúng" | Trắc nghiệm | Dễ | Thanh mẫu bật hơi trong cặp b / p là âm nào; "大家" có nghĩa là gì |
| 3 Sắp xếp câu, "Sắp xếp thành câu" | Tự luận | Khá | `好 / 大家`; `您 / 老师 / 好` |
| 4 Viết / Tự luận, "Viết chữ Hán" | Tự luận | Giỏi | Viết hai lời chào "Xin chào!" và "Chào thầy/cô!"; viết một câu chào bạn học; nâng cao: viết hai câu chào khác nhau cho bạn học và thầy/cô |

Buổi 3: Luyện phát âm; Trắc nghiệm ("请问" có nghĩa là gì; "名字" có nghĩa là gì); Sắp xếp câu (`叫 / 我 / 李文`); Viết chữ Hán (viết "Tôi tên là Lý Văn"; viết một câu hỏi tên người đối thoại); Ngữ pháp "Luyện ngữ pháp" (xác định chủ ngữ, vị ngữ, tân ngữ trong 我叫陈天中。; điền từ vào `我 ___ 白家月。(là)`).

Buổi 4 trở đi có thêm "Vở viết bài tập" (mức Dễ): "Viết từ mới, bài khóa. Mỗi từ mới viết ít nhất 1 dòng."

Mọi phần: hình thức nộp "Làm trên LMS", mỗi câu 10 điểm, trường tiêu chí chấm để trống. Các câu hỏi có ba kiểu thêm trong hộp thoại: câu tự chấm, câu ghi âm, câu tự luận; ngoài ra có "Nhập từ Excel" (chưa mở mẫu nên chưa biết cột).

## 6. Chưa xem

- Quiz cấp buổi (vào lớp, ra lớp) của môn.
- Mẫu tệp Excel nhập bài tập về nhà.
- Bài đọc, quiz và bài tập của Buổi 4 đến 6 ngoài phần mô tả bài tập đọc được qua công cụ.
- Nội dung video (chỉ có liên kết và thời lượng).
