# Quy chuẩn học liệu (rút ra từ bộ mẫu IT-301)

Tài liệu này chốt chuẩn cho một bộ học liệu đạt chất lượng xuất bản, rút từ bộ mẫu của môn IT-301 Cấu trúc dữ liệu và giải thuật I
(3 session lý thuyết 01, 03, 05; 3 session thực hành 02, 04, 06; mini project 11). Chuẩn áp dụng cho mọi môn: không có giá trị nào
gắn với một môn hay một công nghệ. Ví dụ trong tài liệu lấy từ bộ mẫu chỉ để minh họa.

Tài liệu này không chép lại quy tắc cho model. Quy tắc nằm ở một nơi duy nhất cho mỗi loại tài nguyên: khối `PIPELINE-RULES` trong
`goi_ky_nang_hoc_lieu/skills/<loại>/SKILL.md`, được nạp tự động vào prompt (`core/prompts.py`). Cổng kiểm (`python -m core.harness verify`) là thẩm
quyền nghiệm thu. Khi đổi chuẩn: sửa skill và cổng, rồi sửa tài liệu này cho khớp.

## 1. Năm nguyên tắc

1. **PM là nguồn sự thật.** Phạm vi được dùng, phạm vi cấm, nội dung chi tiết và kết quả mong đợi của từng session đều lấy từ PM.
   Nội dung của các buổi sau là phạm vi cấm. Bài định hướng chỉ nêu lộ trình có trong danh sách session của PM.
2. **Sinh có cổng, không xuất bản im lặng.** Mỗi tài nguyên được sinh trong vòng: sinh, kiểm bằng cổng, trả lỗi cụ thể cho model,
   tối đa 3 lần. Hết lượt vẫn lỗi thì ghi `can_duyet_tay.md` (hoặc `*.needs_review.json`), không coi là đạt.
3. **Cổng đạt chưa phải là xong.** Cổng bắt lỗi máy móc (cấu trúc, từ cấm, định danh, test chạy được). Lỗi kiến thức, mâu thuẫn
   giữa các tài nguyên và độ khó chỉ lộ ra khi review nội dung (mục 6). Bộ mẫu này: các session lý thuyết đạt 100% cổng nhưng
   review vẫn tìm ra 20 đến 27 lỗi mỗi session (mục 8).
4. **Sai đâu sửa đó.** Sau khi xuất bản, tệp trên đĩa là bản chuẩn. Sửa bằng công cụ sửa theo mục (mục 5), không sinh lại cả tài
   nguyên trừ khi lỗi nằm ở toàn bộ tài nguyên. Lần chạy lại pipeline không được ghi đè lesson đã xuất bản.
5. **Lỗi lặp lại thì sửa ở skill hoặc cổng.** Mỗi lỗi review tìm được phải được hỏi: nó có lặp ở session khác không? Có thì sửa
   tận gốc (skill, prompt, cổng, bộ đọc PM), không chỉ sửa tệp.

## 2. Bộ tài nguyên theo loại session

### 2.1 Session lý thuyết (ví dụ Session 01, 03, 05)

| Tài nguyên | Đường dẫn | Skill | Cổng |
| :--- | :--- | :--- | :--- |
| Bài đọc (mỗi lesson) | `Lesson NN/reading/reading.html` + `reading.md` | `reading_generator` | `reading` |
| Câu hỏi bài đọc (3 câu) | `Lesson NN/reading_questions/reading_questions.md` | `reading_questions_generator` | `reading_questions` |
| Quiz lesson (5 câu) | `Lesson NN/lesson_quiz/quiz.json`, `quiz.md`, `lesson_quiz_sNN_lNN.xlsx` | `quiz_generator` | `quiz_lesson` |
| Quiz đầu giờ và cuối giờ (45 câu mỗi bộ) | `entrance_quiz/entrance_quiz.md`, `.xlsx`; `exit_quiz/exit_quiz.md`, `.xlsx` | `quizz_session` | `quiz_session` |
| Slide | `Slide bài giảng/slides_data.json` (nguồn), `.pptx`, `outline_bai_giang.md`; `Bài giảng trên lớp/slides.html` | `slide_deck`, `slide_html` | `slide_pptx`, `slide_html` |
| Lab cả buổi | `Bài thực hành/lab_guide.md` | `lab_generator` | `lab` |
| Bài tập 15 bài theo mức + bài 16 tổng hợp | `Bài tập/<N>_<mức>_<k>_<slug>/`, `tai_lieu_giang_vien/` | `exercise_generator`, `session_inclass_exercise_generator` | `exercise` |

Session lý thuyết đầu tiên của môn chỉ có quiz cuối giờ.

### 2.2 Session thực hành (ví dụ Session 02, 04, 06)

5 gói bài tập mức 1 đến 5 (`1_co_ban_1`, `2_co_ban_2`, `3_nang_cao_1`, `4_phan_tich_1`, `5_sang_tao_1`), mỗi gói có đề, tiêu chí chấm,
starter, đáp án mẫu kèm test pytest và hướng dẫn giảng viên. Bài sau dùng lại mã của bài trước. Các yêu cầu ở cột "Nội dung chi
tiết" của PM (ví dụ "có bài kiểm chứng phân tích Big-O do AI đưa ra bằng đo thực nghiệm") là bắt buộc và được chia cho các bài.
Skill: `practice_session_generator` (dùng chung luật của `exercise_generator`). Cổng: `exercise` với `--runtime`.

### 2.3 Mini project (ví dụ Session 11)

`Mini project/`: đề 6 mục (Mục tiêu, Bối cảnh & Vấn đề, Yêu cầu chức năng, Lựa chọn cấu trúc dữ liệu, Kế hoạch thực hiện, Yêu cầu
nộp bài), tiêu chí chấm 100 điểm, `starter/` gồm khung mã và test công khai, `tai_lieu_giang_vien/` gồm đáp án mẫu, test ẩn và hướng
dẫn chấm. Sản phẩm nộp mà PM nêu (ví dụ nhật ký phản biện AI, bảng cấu trúc và độ phức tạp) phải có trong đề và trong tiêu chí.
Skill: `mini_project_generator`. Cổng: `mini_project` với `--runtime` (đáp án đạt 100% test công khai và test ẩn, starter còn test đỏ).

## 3. Quy tắc chung cho mọi tài nguyên

- **Ngôn ngữ:** tiếng Việt có dấu; định danh trong mã bằng tiếng Anh; chú thích, docstring và chuỗi in ra bằng tiếng Việt có dấu
  (cổng bắt cả định danh tiếng Việt và chú thích viết không dấu). Không emoji, không thẻ ngoặc vuông, không chữ in hoa toàn bộ.
- **Mã nguồn:** fence gắn đúng ngôn ngữ, thẻ đóng là ``` trơn, thụt lề theo chuẩn ngôn ngữ (`core/code_style.py`).
- **Bối cảnh:** môn chạy `--domain none` dùng tình huống đời thường hợp với chủ đề của buổi, không nêu công ty, ngân hàng, thương hiệu
  hay ngành nghề.
- **Chính xác kỹ thuật:** nêu đúng lỗi mà môi trường chạy thật sự ném ra và kết quả thật sự in ra; không viết "treo", "cạn tài nguyên"
  khi mã không chạy vô hạn; tăng bậc hai là "tăng theo bình phương"; một dòng lệnh duyệt dữ liệu không phải thời gian hằng số; kết luận
  có điều kiện thì nêu điều kiện; mọi con số "kết quả mong đợi" phải là số mà mã thật sự tạo ra.
- **Nhất quán:** cùng một khái niệm dùng cùng thuật ngữ và cùng cách đếm ở bài đọc, câu hỏi bài đọc, quiz, slide và lab.
- **Ảnh minh họa:** chỉ vẽ cảnh của Mục 1 (người, nơi chốn, đồ vật); không có chữ, số, mã, biểu đồ hay công thức trong ảnh.
- **Đề và test khớp nhau:** đề nêu mọi tên hàm, tham số, khóa trả về, thông báo lỗi, cách đếm và con số mà test kiểm; test kiểm giá trị
  chính xác, không chỉ kiểu hay `> 0`.

## 4. Quy trình sản xuất một session

1. Chạy pipeline cho session (`main.py --session "Session NN" ...`), hoặc cả môn bằng `scripts/run_course_overnight.py` (nhiều luồng
   lấy session từ hàng đợi chung).
2. Cổng: `python -m core.harness verify "<thư mục session>" --runtime`. Sửa hết lỗi cổng trước khi review.
3. Review nội dung theo danh sách ở mục 6 (người hoặc agent chỉ đọc, chạy thử mã khi nghi ngờ).
4. Sửa đúng chỗ theo bảng ở mục 5; lỗi lặp lại thì sửa skill hoặc cổng (nguyên tắc 5).
5. Chạy lại cổng cho tài nguyên đã sửa.

## 5. Sửa đúng chỗ: dùng công cụ nào

| Lỗi | Cách sửa |
| :--- | :--- |
| Câu hỏi bài đọc lệch bài đọc | Chỉ sinh lại phần câu hỏi của lesson đó (`--lesson K --parts reading_questions`); công cụ upload đọc `reading_questions.md` bằng `parse_reading_questions` |
| Quiz lesson có câu vi phạm quy tắc | `python scripts/repair_course.py "<thư mục>"`: chỉ viết lại đúng câu sai, giữ đáp án đúng; `--dry-run` để xem lỗi |
| Quiz lesson rỗng (chưa sinh được) | `main.py --session ... --lesson K --parts quiz --force`: sinh riêng quiz, bám bài đọc trên đĩa |
| Quiz đầu/cuối giờ sai cả bộ | chuyển thư mục bộ sai (`entrance_quiz/`, `exit_quiz/`) ra ngoài môn, rồi `main.py --session ... --parts quiz`: bộ đang có trên đĩa được giữ nên phải chuyển đi trước |
| Slide sai chữ, sai đáp án | sửa `Slide bài giảng/slides_data.json` rồi `python scripts/rebuild_slides.py "<thư mục session>"` (dựng lại `.pptx`, outline, `slides.html`, chạy cổng) |
| Bài đọc, câu hỏi bài đọc, lab sai một chỗ | sửa tay tại chỗ (`reading.html` là nguồn, sửa cùng chỗ ở `reading.md`), rồi chạy cổng |
| Bài tập sai một chỗ | sửa đề, test, starter, đáp án cho khớp nhau rồi chạy `verify "<thư mục bài>" --kind exercise --runtime` |
| Bộ bài tập sai đồng loạt (bối cảnh, chú thích, phạm vi) | chuyển bộ cũ vào `storage/archive/`, rồi `main.py --session ... --parts homework` |
| Ảnh minh họa sai | sinh lại riêng ảnh đó với prompt mô tả cảnh của Mục 1 và yêu cầu không có chữ |

## 6. Danh sách review nội dung

Với mỗi session, người review đánh dấu từng mục:

- [ ] Mọi khẳng định kỹ thuật đã chạy thử được (lỗi ném ra, kết quả in ra, số liệu trong lab và checkpoint).
- [ ] Bài đọc, câu hỏi bài đọc, quiz lesson, slide, lab nói cùng một điều về cùng một khái niệm (thuật ngữ, cách đếm, kết luận).
- [ ] Quiz và câu hỏi bài đọc chỉ hỏi điều bài đọc đã dạy; nhóm "bài cũ" của quiz đầu giờ không dùng nội dung buổi hiện tại.
- [ ] Không có nội dung của phạm vi cấm hay của các buổi sau (kể cả trong mục "Tự học thêm" của lab: chỉ được nêu tên chủ đề).
- [ ] Bài đọc tập trung một vấn đề, khoảng 15 phút đọc; tiêu đề Mục 1 tổng quát; mục "lỗi thường gặp" có cả bản sai và bản đúng.
- [ ] Slide câu hỏi có đáp án đúng; slide kết nói đúng buổi tiếp theo.
- [ ] Bài tập: độ khó tăng dần thật; starter còn việc để làm; đáp án mẫu tự nhiên, không có chi phí ẩn; đề và test khớp nhau.
- [ ] Không bối cảnh doanh nghiệp khi môn chạy domain trung tính; tiếng Việt tự nhiên, viết hoa kiểu câu.
- [ ] Các yêu cầu ở cột "Nội dung chi tiết" của PM (phần AI, sản phẩm nộp) có mặt trong tài nguyên.

## 7. Lỗi đã gặp ở bộ mẫu và nơi đã chặn

| Lỗi gặp ở bộ mẫu | Chặn tận gốc ở |
| :--- | :--- |
| Quiz lesson bị loại cả bộ vì một trường sai, bản cũ nằm lại trên đĩa | `core/quiz_repair.py` (sửa theo câu trong vòng sinh), `scripts/repair_course.py` |
| Quiz "bài cũ" dùng nội dung buổi mới; quiz hỏi điều bài đọc không dạy | `core/quiz_engine.py` (`exclude_scope`, `reading_digest`), `core/lesson_summary.session_reading_digest` |
| Mục cấm "Big-Ω" bị tách thành "big" và khớp nhầm "Big-O" | `core/quiz_engine._batch_errors` |
| Slide câu hỏi `data-correct` rỗng | `frame_deck_compiler.infer_correct_letter`, cổng `slide_html` (`quiz_answer_errors`) |
| `.pptx` không dựng lại được sau khi sửa | `slides_data.json` + `scripts/rebuild_slides.py` |
| Bài tập bị gán bối cảnh doanh nghiệp dù chạy `--domain none` | `exercise_package_creator` (domain trung tính), skill `exercise_generator` |
| Chú thích tiếng Việt viết không dấu | `core/code_style.find_unaccented_vietnamese_comments` trong vòng nghiệm thu bài tập |
| Hai nhóm bài sinh song song lệch chữ ký hàm | `homework_creator.resolve_signature_drift` (đổi tên tất định) |
| Bài thực hành không có starter, đáp án, test; tên biến tiếng Việt | `practice_package_creator` (5 gói qua cổng `exercise`) |
| Mini project không có mã, không có test | `mini_project_creator` + cổng `mini_project` |
| Bài tập dùng trước kỹ thuật của buổi xa (bảng băm, hai con trỏ, cửa sổ trượt); bài tập lý thuyết dạy trước kiểu Queue | `workflow_cmd.forbidden_with_future_sessions`: bài tập (lý thuyết, thực hành, mini project) và lab đều nhận nội dung mọi buổi sau làm phạm vi cấm, tiêu đề mọi buổi đứng trước chi tiết để không bị cắt |
| Khối mô phỏng trong bài đọc mất dữ liệu từng bước (`window.vizSteps`) | `reading_creator` giữ script của bộ dựng sau bước làm sạch |
| Test kiểm khóa trả về, thông báo lỗi mà đề không nêu | `core/harness/brief_test_check.py` trong vòng nghiệm thu bài tập và mini project |
| Bài dựa vào tra cứu O(1) của set/dict trước khi học bảng băm | skill `exercise_generator` (container được dùng, tính chất của kỹ thuật bị cấm thì không) |
| Tiêu đề viết hoa từng chữ | `exercise_package_creator.sentence_case_title` |
| Đường dẫn dài làm tràn ngang slide | review và cổng `slide_html --runtime`; ghi tài liệu tham khảo dạng ngắn, không dán URL dài |
| Bài thực hành, mini project thiếu yêu cầu AI và sản phẩm nộp của PM | `curriculum_parser` giữ "Nội dung chi tiết" của session; `requirements_for`; prompt mini project |
| Bài định hướng bịa lộ trình, sản phẩm cuối môn | `course_roadmap` trong state, prompt bài định hướng |
| Lab trình bày chi tiết chủ đề cấm ở "Tự học thêm" | skill `lab_generator`, prompt `practical_lab_creator.j2` |
| Ảnh minh họa có nhãn và mã sai | `core/image_check.py` (model đọc ảnh kiểm, sinh lại tối đa 3 lần), `scripts/regen_scene_images.py`, skill `reading_generator` |
| Chạy lại pipeline ghi đè bản đã sửa của lesson đã xuất bản | `workflow_cmd` (`loaded_published`), test `test_published_not_rewritten.py` |
| Upload lên LMS lấy câu hỏi bài đọc từ `reading_questions.json` cũ, lệch bài đọc đã viết lại (IT103, 05/11) | Nguồn duy nhất là `reading_questions.md`: pipeline không tạo json nữa và gỡ json khi ghi câu hỏi mới; cổng `reading_questions` báo lỗi khi json lệch md |
| Câu hỏi bài đọc trích `reading.html` trong khi LMS nhận `reading.md` đã sửa tay | Cổng `reading_questions` và bộ sinh câu hỏi đối chiếu với `reading.md` khi có (`reading_as_html`) |

## 8. Kết quả của bộ mẫu (29/10)

| Session | Loại | Cổng `--runtime` | Đề khớp test | Review nội dung |
| :--- | :--- | :--- | :--- | :--- |
| 01 | Lý thuyết | 32/32 đạt | 15/15 bài có test | khoảng 27 lỗi tìm được, đã sửa đúng chỗ; 3 ảnh sinh lại |
| 03 | Lý thuyết | 32/32 đạt | 15/15 bài có test | khoảng 22 lỗi đã sửa; bộ bài tập và quiz buổi sinh lại |
| 05 | Lý thuyết | 32/32 đạt | 15/15 bài có test | khoảng 20 lỗi đã sửa; bộ bài tập và quiz buổi sinh lại |
| 02, 04, 06 | Thực hành | 15/15 gói đạt | 15/15 gói | 4 lần sinh; lượt review cuối 10 lỗi, đã sửa đúng chỗ |
| 11 | Mini project | đạt (26/26 test công khai và ẩn) | 2 chuỗi suy ra từ thao tác (xem mục 9) | sinh lại 2 lần, 4 lỗi cuối đã sửa |

Bài học chính: bộ đầu tiên đạt 100% cổng nhưng mỗi session vẫn có 20 đến 27 lỗi nội dung. Phần lớn lỗi lặp lại giữa các session
và đã được chặn ở skill, prompt, bộ đọc PM hoặc cổng (mục 7); lần sinh sau ít lỗi hơn hẳn (thực hành: từ khoảng 20 xuống 10 lỗi).

## 9. Còn mở

- Tệp `.pptx` của các session sinh trước khi có `slides_data.json` (Session 01, 03, 05 của bộ mẫu) chưa khớp outline đã sửa; `slides.html` (bản giảng trên lớp) đã khớp.
- Bài đọc đã sinh trước bản sửa `window.vizSteps` chạy khối mô phỏng ở chế độ dự phòng (theo dòng, không có trạng thái biến).
- Cổng đối chiếu đề và test bắt khóa trả về và chuỗi được khẳng định; chuỗi suy ra từ dữ liệu qua nhiều thao tác, cách đếm bước và quy tắc nghiệp vụ vẫn là mục review.
- Cổng chưa chạy các khối mã trong bài đọc, quiz và lab để so với "kết quả mong đợi": hiện là mục review.
- Hackathon và project cuối khóa chưa có gói chuẩn và cổng riêng.
