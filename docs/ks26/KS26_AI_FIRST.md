# Chuẩn bổ sung cho chương trình KS26 (AI-first)

Áp dụng cho mọi môn. Tệp này là chuẩn chung để sản xuất học liệu (xuất phát từ chương trình KS26, PTIT – Rikkei), không còn điều kiện theo chương trình. Khi một skill khác nói khác tệp này, tệp này thắng.

Phạm vi đã áp dụng trong mã (đợt 1): bài đọc, câu hỏi bài đọc, quiz lesson, quiz đầu giờ và cuối giờ, tên thư mục của các phần này. Phần của đợt 2 và 3 (slide, lab, bài tập, mini project, video, đề thi) chưa được pipeline áp dụng; skill của các phần đó còn điều kiện riêng thì theo skill cho tới khi đợt tương ứng xong.

Lý do có tệp này: các môn trước (ReactJS, NodeJS, Python nhập môn...) được thiết kế khi sinh viên chưa được dùng AI để học. Từ KS26, sinh viên được dùng AI như công cụ nghề nghiệp, có kiểm soát theo 4 mức AI-0 đến AI-3 (sheet "AI Assessment Framework" trong file khung chương trình KS26). Học liệu vì vậy phải dạy sinh viên dùng AI đúng cách và kiểm chứng kết quả của AI, đồng thời vẫn xác minh được năng lực tự làm của từng người.

## 0. Ba tầng chuẩn

| Tầng | Tệp | Phạm vi |
|---|---|---|
| 1. Chuẩn KS26 chung | tệp này, `KS26_DESIGN_SYSTEM.md` | Mọi môn, không gắn công nghệ |
| 2. Hồ sơ nhóm môn | `docs/ks26/ho_so_mon/<ten>.md` | Khối nội dung, khung chạy, kiểm chứng, thời gian đọc, bộ hình video, mẫu lỗi phản biện AI theo loại kiến thức (thuật toán, toán và dữ liệu, ứng dụng AI, hạ tầng) |
| 3. Đặc tả môn | `docs/ks26/vi_du_dac_ta_mon/course_spec_<ma>.md` (mẫu: `mau_dac_ta_mon_KS26.md`) | Phạm vi từng lesson, phạm vi cấm, API thống nhất, bối cảnh, ngân sách buổi |

Đặc tả môn ghi dòng `ho_so: <ten>`. Hồ sơ còn là bản nháp thì làm một lesson thử đủ bộ trước khi sản xuất hàng loạt (`docs/ks26/ho_so_mon/README.md`).

---

## 1. Đối tượng và nguyên tắc chung

1. **Đa số sinh viên ở mức trung bình.** Ưu tiên trực quan, ví dụ đời thường, nhận diện mẫu; không định nghĩa hình thức, không chứng minh; mỗi lesson tối đa 1-2 ý mới; nói rõ "vì sao phải học"; chỉ dạy đến mức CLO yêu cầu.
2. **Học liệu e-learning và buổi trên lớp là hai việc khác nhau.** Gói skill sản xuất học liệu để sinh viên tự học trên e-learning (bài đọc 15 phút mỗi lesson, quiz, slide, video). Buổi trên lớp 2 giờ của KS26 là hoạt động giảng dạy riêng; các con số "1,5 giờ" trong skill gốc chỉ là mốc kích thước của một bộ slide cấp buổi, không phải thời lượng lớp học.
3. **Nguồn đầu vào là sheet chi tiết môn trong file khung KS26** (cột Session, Lesson, Tiêu đề bài học, Nội dung chi tiết, Note) cộng với đặc tả môn (`course_spec_<mã>.md`) bổ sung phạm vi được dùng, phạm vi cấm, phiên bản công nghệ và bối cảnh nghiệp vụ. Tiêu đề bài học trong sheet là tên lesson của học liệu; không tự đổi.
4. **Loại buổi khai báo tường minh** trong đặc tả: Lý thuyết, Thực hành, Mini project, Hackathon, Thi cuối môn, Project. Lesson đầu tiên của Session 01 KHÔNG mặc định là buổi định hướng. Loại buổi ghi trong PM quyết định; tên buổi chỉ được xét khi PM không ghi loại.

## 1A. Ngân sách chuẩn bị bài (bắt buộc)

Sinh viên chuẩn bị bài trên e-learning trong **2 giờ buổi tối** trước mỗi buổi lý thuyết, rồi lên lớp 2 giờ để giảng viên hệ thống lại. Tổng khối lượng tự học của một buổi phải **≤ 120 phút**, chừa khoảng 10% dự phòng. Với buổi 4 lesson, mỗi lesson khoảng **27 phút**:

| Hoạt động ở nhà | Ngân sách / lesson | Quy định |
|---|---|---|
| Video | 5-7 phút | Trần cứng 10 phút; mục tiêu 5-7 phút để một buổi 4 lesson vẫn trong 120 phút. Trọng tâm nhưng đủ ý: nói đủ mọi mục trong phạm vi lesson, không đọc lại toàn bài. Sản xuất bằng `video_generator` (giọng tổng hợp + Remotion), không quay |
| Bài đọc (đọc + chạy ví dụ + mô phỏng) | 14-15 phút | **Thời gian ước lượng ≤ 15 phút** (lesson đầu môn ≤ 16 phút); văn bản không tính mã 1.000-1.300 từ, trần 1.400 (lesson đầu môn trần 1.700 kể cả khối định hướng); tối đa 3 khung chạy mã và 1 mô phỏng |
| Tự kiểm tra cuối bài | 1-2 phút | **2 câu** trắc nghiệm |
| Câu hỏi bài đọc | 3-4 phút | 3 câu, sinh viên trả lời ngắn 1-2 câu mỗi câu |
| Quiz lesson | 3 phút | 5 câu, 30 giây mỗi câu |

- Buổi có ít hơn 4 lesson được phép dùng phần thời gian dư cho ví dụ, nhưng mỗi bài đọc vẫn không quá 1.300 từ.
- Đặc tả môn ghi bảng ngân sách cho từng buổi lý thuyết; người soạn kiểm tra tổng ≤ 120 phút trước khi viết.
- **Cách đo (chốt 2026-11-05)**, chạy `goi_ky_nang_hoc_lieu/skills/reading_generator/scripts/dem_thoi_luong.py reading.md` (thêm `--first` cho lesson đầu môn):
  - Từ văn bản: cụm có chữ hoặc số trên `reading.md`, không tính khối mã, khối kết quả, chú thích HTML, URL, ký hiệu Markdown; bảng, câu tự kiểm tra, "Học cùng AI" có tính. Trang HTML hiện thêm vài trăm từ nhãn giao diện là bình thường.
  - Dòng mã: dòng không trống của khung chạy, mã tĩnh, mã sai.
  - Thời gian ước lượng cho sinh viên trung bình = từ văn bản / 150 + dòng mã / 20 + 0,5 phút mỗi khung chạy + 2 phút mô phỏng. Với 1.300 từ, 3 khung chạy và 1 mô phỏng, phần mã còn khoảng 45-55 dòng; bài ít chữ hơn được nhiều mã hơn (ví dụ bài tự cài một lớp).
  - Văn bản trên 1.300 từ nhưng thời gian vẫn ≤ 15 phút: đạt, nhưng ưu tiên rút gọn.
- Cách viết gọn: một đoạn mã chính viết đầy đủ một lần, các mục sau chỉ nêu phần thay đổi hoặc gọi lại hàm đó; khung chạy mã dùng "mã chuẩn bị sẵn" (phần đã có ở mục trước, chạy ẩn trước mã của khung) thay vì chép lại; Mục 3.1 chỉ 1-2 dòng; ví dụ đúng/sai đặt ở Mục 4.

## 2. Bốn mức AI và cách ghi trong học liệu

| Mức | Tên | Sinh viên được làm | Dùng trong học liệu nào |
|---|---|---|---|
| AI-0 | Không dùng AI | Tự làm, không tra cứu AI | Phần cài đặt cốt lõi của thực hành, quiz, câu hỏi bài đọc, Hackathon |
| AI-1 | AI hỗ trợ học tập | Nhờ AI giải thích khái niệm, gợi ý hướng; không nhờ sinh lời giải | Khối "Học cùng AI" trong bài đọc |
| AI-2 | AI pair programming | Nhờ AI sinh mã, test, review dưới sự kiểm soát; phải ghi nhật ký | Bài phản biện mã AI ở buổi thực hành, phần ứng dụng của Mini project |
| AI-3 | Agent-led engineering | Giao nhiệm vụ cho coding agent theo đặc tả và quality gate | Dự án (RK-Lab, Project) theo khung của môn |

Mỗi đề thực hành, bài tập, Mini project và đề thi ghi rõ mức AI cho từng phần, ngay ở đầu phần đó (ví dụ "Mức AI: AI-0").

## 3. Áp dụng theo loại học liệu

### 3.1. Bài đọc (`reading_generator`)
- Thêm khối **"Học cùng AI"** ở Mục 5, đặt trước bộ tự kiểm tra, tối đa 80 từ, tính vào số từ văn bản của bài (mục 1A). Khối gồm đúng hai ý:
  1. Một câu lệnh mẫu để nhờ AI giải thích hoặc ra thêm câu hỏi luyện tập về đúng chủ đề bài (mức AI-1), có ràng buộc "không đưa lời giải hoàn chỉnh".
  2. Một việc kiểm chứng: chạy lại một đoạn mã trong bài hoặc so với một con số trong bài để phát hiện khi AI trả lời sai.
- **Lesson đầu môn có khối "Định hướng môn học" riêng**, đặt trước Mục 1, gồm đúng ba phần theo thứ tự: môn học này học gì → học xong làm được gì → lợi ích cho sinh viên (môn sau, việc làm, làm việc cùng AI và mức AI của môn). Không trộn định hướng với nội dung kỹ thuật của lesson; Mục 1 bắt đầu bằng bài toán thực tế của chủ đề. Kịch bản video của lesson này cũng theo thứ tự đó. Chi tiết: khối `PIPELINE-RULES` của `reading_generator`.
- Không dạy cách dùng công cụ AI cụ thể (Cursor, Copilot...), không quảng bá sản phẩm.
- Số đo, kết quả chạy và cách kiểm chứng theo mục 3 của hồ sơ nhóm môn. Ví dụ hồ sơ `thuat_toan_python`: số đo `timeit`, giới hạn đệ quy lấy từ CPython thật, không đo trong sandbox Pyodide; hồ sơ `ung_dung_ai_llm`: kết quả ghi lại từ lần chạy thật kèm model, phiên bản, ngày chạy.

### 3.2. Câu hỏi bài đọc, quiz lesson, quiz cấp buổi
- Giữ mức AI-0 và nguyên tắc chống tra cứu: câu hỏi bám dữ liệu, mã, con số riêng của bài để AI chung không trả lời thay được.
- Quiz cấp buổi của KS26 gồm **cả bộ đầu giờ và bộ cuối giờ** (mỗi bộ 45 câu ngân hàng, 15 câu đề phát; chốt 2026-12-23). Buổi lý thuyết đầu tiên của môn chưa có bài trước nên chỉ có bộ cuối giờ.
- **Câu hỏi popup trong video (chốt 2026-11-06).** Mỗi video lesson có đúng 2 câu trắc nghiệm hiện giữa video, tệp `video/popup.md` viết đúng khuôn `quiz.md` (bốn phương án, đáp án, giải thích, phản hồi khi chọn sai), thêm dòng `**Mốc:** "cụm"` chép nguyên văn từ một câu của lời đọc; popup hiện khi giọng đọc xong câu đó.
  - Câu hỏi hỏi về **nội dung riêng của video**: ví dụ, nhân vật, con số, hình minh họa mà video vừa nói ("Trong video, khi chị Lan hỏi..., con số được nêu là bao nhiêu?"). Không hỏi kiến thức chung mà sinh viên tự suy ra được hoặc tra AI được. Không hỏi con số sinh viên tự tính được từ dữ kiện có trong chính câu hỏi (ví dụ "n bằng 4 thì bảng có bao nhiêu ô").
  - Mỗi câu ở một cảnh khác nhau, xếp theo thứ tự xuất hiện, tránh cảnh mở đầu và cảnh kết; mức AI-0.
  - Kiểm tra cụm mốc: `python scripts/tao_popup.py <Lesson|Session> --check`. Sau khi có giọng (`voice/timeline.json`), chạy không có `--check` để ghi `**Thời điểm:**` vào `popup.md` và xuất `video/Popup_SessionNN_LessonNN.xlsx` (định dạng tệp nhập quiz, thêm sheet "Mốc thời gian").

### 3.3. Buổi thực hành (`lab_generator`) và bài tập (`exercise_generator`)
1. **Phân tầng bắt buộc/nâng cao.** Mỗi buổi thực hành có:
   - Tầng **Bắt buộc**: lab khoảng 90 phút cho sinh viên trung bình (gồm bài phản biện mã AI), có khung code sẵn; 30 phút còn lại của buổi dành cho bài tổng hợp tại lớp (mục 3.3.6). Hoàn thành tầng này và bài tổng hợp là đạt buổi học.
   - Tầng **Nâng cao (tùy chọn)**: làm thêm ngoài giờ, không tính vào điều kiện đạt; dùng cho sinh viên khá giỏi.
   - Ghi rõ nhãn tầng ở đầu mỗi bài hoặc mỗi chặng lab.
2. **Khung code chỉ cho chữ ký, không cho lời giải.** Khung gồm: tên hàm hoặc lớp, tham số, docstring mô tả đầu vào/đầu ra, `raise NotImplementedError` (hoặc `pass`) ở thân, và test mẫu. Không có thân hàm giải sẵn, không có chú thích chỉ từng bước thuật toán. Đây là cách diễn giải chính thức của nguyên tắc "Closed How" cho KS26.
3. **Một bài phản biện mã AI mỗi buổi thực hành (mức AI-2).**
   - Cho sinh viên một đoạn mã "do AI sinh" giải đúng bài toán của buổi nhưng chứa 1-3 lỗi điển hình của chủ đề (ví dụ: chi phí ẩn `pop(0)` trong vòng lặp, sai trường hợp biên, off-by-one, quên cập nhật `tail`).
   - Sinh viên: (1) chạy test có sẵn hoặc tự viết test biên để phát hiện lỗi; (2) chỉ ra dòng gây lỗi và nguyên nhân; (3) sửa; (4) ghi **nhật ký giữ – sửa – loại bỏ** (bảng: đoạn mã, quyết định, lý do, bằng chứng).
   - Người soạn tự cài lỗi có chủ đích (hoặc lấy mã thật do AI sinh rồi kiểm chứng), ghi danh sách lỗi, test bắt lỗi và số test đỏ thật vào tài liệu giảng viên. Đề cho sinh viên không lộ lỗi (không chú thích kiểu "LỖI Ở ĐÂY").
   - Phần cài đặt cốt lõi của buổi vẫn ở mức AI-0.
4. **Bài tập về nhà buổi lý thuyết: ngân hàng 16 bài** (chốt 2026-11-06), 4 mức × 4 bài: Cơ bản (C1-C4), Nâng cao/vận dụng (N1-N4), Phân tích (P1-P4), Sáng tạo (S1-S4). Đề giao mặc định theo cơ cấu chuẩn 6 bài (2 cơ bản, 2 nâng cao, 1 phân tích, 1 sáng tạo) chọn từ ngân hàng; giảng viên và hệ thống quyết số bài giao thực tế. Mỗi bài **ngắn và dễ hiểu**: đề khoảng 100-150 từ, một bối cảnh nghiệp vụ, Đầu vào/Đầu ra kèm ví dụ, Mức AI. Cơ bản và Nâng cao có khung chữ ký và kiểm tra tự chạy; Phân tích là đọc mã, đo, so sánh hoặc phản biện mã AI (ít nhất 1 bài AI-2 trong ngân hàng); Sáng tạo để sinh viên tự thiết kế, tự viết test, chấm bằng tiêu chí và bộ kiểm tra ẩn. Phạm vi: buổi đó và các buổi trước. Thư mục `Session NN/homework/`. Chi tiết: `exercise_generator` mục 8.
6. **Buổi thực hành có thêm hai bài tổng hợp (chốt 2026-11-06)**, tổng hợp kiến thức các buổi trước đến buổi hiện tại, trong một tình huống nghiệp vụ:
   - **Bài tổng hợp tại lớp, 30 phút** (`session_inclass_exercise_generator`): Đầu vào/Đầu ra rõ, chỉ cho tên hàm và chữ ký để chấm tự động, không gợi ý cách làm; mức AI-0. Thư mục `in_class_exercise/`.
   - **Bài thực hành về nhà tổng hợp, 60-90 phút**: một bài lớn hơn, nhiều chức năng, chấm tự động bằng test có sẵn và bộ kiểm tra ẩn; có thể có một phần AI-2 kèm nhật ký. Thư mục `home_practice/`.
5. **Bài tập luôn có bối cảnh nghiệp vụ.** Ví dụ môn thuật toán: tra cứu học viên, xếp hạng điểm, hàng đợi yêu cầu, nhật ký truy cập; không đặt đề khô kiểu "tính tổng mảng", "in tam giác sao". Mẫu lỗi cho bài phản biện AI và công cụ kiểm thử lấy theo mục 6, 7 của hồ sơ nhóm môn.

### 3.4. Mini project
- Làm cá nhân. Phần thư viện hoặc cài đặt cốt lõi ở mức AI-0; phần ứng dụng được dùng AI mức AI-2 kèm nhật ký phản biện.
- Là ứng dụng nhỏ có lựa chọn cấu trúc hoặc kỹ thuật và giải thích lựa chọn; không gom lại code của các buổi thực hành.

### 3.5. Hackathon và thi cuối môn
- Dùng skill **`hackathon_exam_generator`** của gói (Phần A là nguyên văn chuẩn IT108 `rikkei-hackathon-exam`; Phần B là phần riêng theo hồ sơ nhóm môn): đề cá nhân, mức AI-0, gồm trắc nghiệm và thực hành, đề phân tầng để sinh viên yếu–trung bình đạt từ 50/100. Môn lập trình: starter-kit, bộ chấm tự động khoảng 60% điểm, ngân hàng khoảng 200 câu trắc nghiệm theo template LMS. Làm đề mẫu, người dùng duyệt, rồi mới sinh bộ 12 đề. `exam_generator` của gói không dùng cho KS26.

### 3.6. Project cuối môn
- Chưa có skill. Tạm thời giữ yêu cầu chung trong cột Note của sheet môn.

## 4. Bộ tài nguyên mặc định theo loại buổi (môn lập trình KS26)

Bảng này là bộ tài nguyên đích. Pipeline hiện chưa sinh đủ: phần đợt 2, 3 giữ cách làm cũ.

| Loại buổi | Cấp lesson | Cấp buổi |
|---|---|---|
| Lý thuyết | Bài đọc (`reading.md` + `reading.html`), câu hỏi bài đọc (3 câu), quiz lesson (5 câu), video (`video/`: `narration_script.md`, `scenes.tsx`, `video.mp4` theo `video_generator`), câu hỏi popup trong video (`video/popup.md`, đúng 2 câu) | Slide bài giảng trên lớp (`slide_html`, hệ thiết kế KS26), quiz đầu giờ và cuối giờ, bài tập về nhà (ngân hàng 16 bài, mục 3.3.4) |
| Thực hành | Không có | Hướng dẫn lab nhiều chặng (tầng Bắt buộc khoảng 90 phút) có phân tầng + bài phản biện mã AI; bài tổng hợp tại lớp 30 phút; bài thực hành về nhà tổng hợp (mục 3.3.6) |
| Mini project | Không có | Đề, khung code, test chấm tự động, tiêu chí chấm, tài liệu giảng viên |
| Hackathon / Thi cuối môn | Không có | Theo `hackathon_exam_generator`: đề mẫu (docx, pdf, starter-kit, đáp án, bộ chấm tự động), ngân hàng trắc nghiệm, sau khi duyệt là bộ 12 đề |
| Project | Không có | Chưa có skill |

## 5. Nơi chạy các bước kiểm chứng

Các script kiểm tra trong gói (`check_reading.py`, `check_deck.py`, `check_slides_html.py`, `python -m core.harness verify`, `scripts/check_exercise_scope.py`) cần kho mã Learning-Material. Chạy chúng trên máy có kho mã. Khi sản xuất ngoài kho mã (ví dụ trong một phiên agent độc lập), agent phải tự làm các bước tương đương và ghi rõ trong báo cáo bước nào chưa chạy được bằng công cụ chính thức:
- chạy thật mọi đoạn mã và đối chiếu kết quả;
- đếm từ bài đọc;
- quét từ cấm, emoji, nhãn ngoặc vuông, chữ in hoa toàn bộ, `href="#"`, lớp `dark:`;
- mở trang HTML bằng trình duyệt, bấm mọi nút, xem lỗi console và kiểm tra bề rộng 390 px.

## 6. Khoảng trống tài nguyên đã biết (ghi 2026-11-04, chờ quyết định)

Đã bổ sung ngày 2026-11-06: bài tập về nhà buổi lý thuyết, câu hỏi popup trong video, bài tổng hợp tại lớp và bài thực hành về nhà ở buổi thực hành (mục 3.2, 3.3, 4). So với gói gốc, bộ tài nguyên KS26 hiện còn chưa có: tài liệu giảng viên cho buổi lý thuyết (ghi chú giảng từng slide, đáp án câu hỏi chốt), slide PowerPoint (`slide_deck`), trang tổng hợp bài đọc cả buổi (`reading_all.html`); Mini project đã có skill `mini_project_generator` của dự án (không thuộc gói KS26; ràng buộc mức AI từng phần khớp mục 3.4); chưa có skill cho Project. Hackathon đã có skill trong gói (`hackathon_exam_generator`, bổ sung 2026-11-06). Khi chốt, cập nhật bảng mục 4 và đặc tả môn.

## 7. Yêu cầu chất lượng chốt 2026-12-23

Dòng về bài đọc, quiz lesson và quiz buổi áp cho mọi môn. Dòng (hoặc phần của dòng) về video, popup, giọng đọc, bài tập, slide, lab, mini project và đề thi áp như trước, cho môn có đặc tả ghi KS26, cho tới khi xong đợt 2 và 3. Trong phạm vi đó, khi một mục phía trên hoặc một skill nói khác, mục này thắng.

| Học liệu | Yêu cầu |
|---|---|
| Video | Không quá 10 phút; trọng tâm, chi tiết, đủ mọi ý của lesson. |
| Popup | Đúng 2 câu mỗi video. |
| Quiz lesson, quiz buổi, popup | Câu có mã phải là HTML trong ô Excel (`<pre><code>`, `<code>`); xuất bằng `core/quiz_excel.py`. |
| Quiz buổi | Đầu giờ và cuối giờ phân loại rõ bằng cột `category`, `difficulty`; đúng template, 45 câu, không vượt phạm vi đã dạy. |
| Bài tập | Trọng tâm, ngắn, dễ hiểu, sát nghiệp vụ, gắn nội dung bài học, không vượt bài học, trình bày thống nhất, có test case sinh viên tự chạy cho từng bài. |
| Tiêu đề bài tập, video | Chuyên nghiệp; không chứa mã môn, số buổi, số bài. |
| Giọng đọc | Từ tiếng Anh đọc rõ, thuận tai theo cách người Việt nói; không đọc lơ lớ. |
| Bài đọc | Khoa học, chi tiết, đủ ý, bám đúng nội dung lesson. |

## 8. Đặt tên bằng tiếng Anh (chốt 2026-12-23)

Mọi biến, hàm, lớp, khóa JSON, tên tệp và tên thư mục đều là **tiếng Anh có nghĩa**; không dùng tiếng Việt, kể cả tiếng Việt không dấu. Chữ hiển thị cho sinh viên (tiêu đề, đề bài, chú thích mã, thông báo in ra) vẫn là tiếng Việt có dấu. Bảng này thay mọi tên thư mục và tệp tiếng Việt nêu ở mục khác hoặc ở skill. Pipeline hiện dùng tên mới cho phần đợt 1 (`reading/`, `reading_questions/`, `lesson_quiz/`, `entrance_quiz/`, `exit_quiz/`); môn còn tên cũ của các phần này phải chuyển bằng `python scripts/migrate_course_to_ks26.py "<thư mục môn>"` (`--apply` để thực hiện, `--undo` để trả lại). Thư mục của đợt 2, 3 tạm giữ tên cũ.

| Thay cho | Tên dùng |
|---|---|
| `Session NN - <tên>`, `Lesson NN - <tên>` | `Session NN - <English title>`, `Lesson NN - <English title>` |
| `Bai doc/` | `reading/` |
| `Cau hoi bai doc/` | `reading_questions/` |
| `Quiz lesson/` | `lesson_quiz/` (`quiz.md`, `quiz.json`, `lesson_quiz_sNN_lNN.xlsx`) |
| `Video/`, `KICH_BAN_THU_AM.md` | `video/`, `narration_script.md` (tệp giọng tự sinh `scene01.wav`) |
| `Quiz dau gio/`, `Quiz cuoi gio/` | `entrance_quiz/` (`entrance_quiz.md`, `.xlsx`), `exit_quiz/` (`exit_quiz.md`, `.xlsx`) |
| `Bai tap ve nha/` | `homework/<N>_<level>_<k>_<slug>/` (N từ 1 đến 16, đứng đầu tên để cổng `exercise` nhận ra) |
| `de_bai.md`, `tieu_chi_cham...md` | `exercise_brief.md`, `grading_criteria.md` |
| `Tai lieu giang vien/`, `loi_giai/`, `kiem_tra_an/` | `teacher_materials/`, `reference_solutions/`, `hidden_tests/` |
| `Slide bai giang/` | `slides/` |
| Buổi thực hành | `lab_guide/`, `in_class_exercise/`, `home_practice/` |
| Mini project | `mini_project/` (`mini_project_brief.md`) |
