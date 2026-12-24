# Project Rules - Rikkei Education Learning Material Standards

Đây là bản chuẩn DUY NHẤT của AGENTS.md (`goi_ky_nang_hoc_lieu/chuan/AGENTS.md` là bản chép y hệt, sửa cả hai cùng lúc). Tệp chỉ dành cho agent vận hành (Claude Code, Antigravity): pipeline KHÔNG nạp nó vào prompt. Quy tắc cho model nằm trong khối `PIPELINE-RULES` của từng `goi_ky_nang_hoc_lieu/skills/*/SKILL.md`; từ cấm, emoji, thẻ ngoặc vuông ở `core/harness/text_rules.py`; định danh, fence, thụt lề ở `core/code_style.py`. Khi tệp này lệch với skill hoặc mã thì skill và mã thắng, và tệp này phải được sửa theo.

## Bắt đầu mỗi cuộc trò chuyện

1. Đọc `docs/PROJECT_STATE.md` trước tiên để nắm hiện trạng. Không phân tích lại toàn bộ dự án.
2. Chỉ làm việc người dùng yêu cầu trong cuộc trò chuyện này. Mục "Việc tiếp theo" trong tệp trạng thái chỉ để THAM KHẢO: nếu người dùng chưa nói việc gì, tóm tắt hiện trạng rồi HỎI muốn làm gì, không tự bắt đầu.
3. Chỉ cập nhật `docs/PROJECT_STATE.md` khi người dùng gọi `/handoff` hoặc yêu cầu. Workflow: `/resume`, `/handoff`, `/course`.
4. Chi tiết (kích thước, lớp CSS, danh sách cấm đầy đủ): `docs/quy_chuan_chi_tiet.md`, chỉ mở khi cần.

## Ranh giới sửa đổi (quan trọng)

- Khi nhiệm vụ là TẠO hoặc SỬA học liệu (bài đọc, bài tập, slide, quiz, kịch bản, tài liệu giảng viên), chỉ được ghi vào thư mục môn trong `output/` (và `storage/`, `scratch/` nếu cần tạm). Cấm sửa, tạo, xóa tệp trong: `agents/`, `core/`, `cli/`, `config/`, `goi_ky_nang_hoc_lieu/`, `templates/`, `scripts/`, `tests/`, `.agents/`, `.github/`, `main.py`, `requirements.txt`, `Dockerfile`, `.env.example`.
- Gặp lỗi do mã nguồn của pipeline (hoặc validator, template, skill) khi đang tạo học liệu: KHÔNG tự sửa để vượt qua. Dừng, báo lỗi cụ thể (tệp, dòng, cách tái hiện) và đề xuất cách sửa, rồi chờ người dùng đồng ý. Có thể làm tay phần học liệu đó để không chặn công việc, ghi rõ đã làm tay.
- Chỉ sửa mã nguồn khi người dùng yêu cầu rõ việc đó, trên nhánh/worktree riêng, mỗi mục đích một commit, và không đụng thay đổi chưa commit của người khác.
- Trước khi giao việc dài cho tác tử: `python scripts/source_guard.py snapshot`. Sau khi xong: `python scripts/source_guard.py verify` (mã thoát 1 nghĩa là mã nguồn đã bị đổi). Lệnh `python main.py ...` tự chạy kiểm tra này ở cuối lượt.

## Phạm vi và ngôn ngữ

- Repo phục vụ nhiều môn (web/HTML/CSS, JavaScript, Python, C, Git, Agile, thiết kế...). KHÔNG mặc định Python. Chọn công cụ theo bản chất môn: môn lập trình chạy được dùng sandbox chạy mã trong trình duyệt (JS, Pyodide cho Python, SQL...); môn khái niệm/công cụ/quy trình (Git, CLI, Agile, kiến trúc, UML) dùng khối lệnh tĩnh, sơ đồ, bảng so sánh, KHÔNG dùng sandbox giả.
- Chỉ dẫn agent và system prompt viết bằng tiếng Anh. Mọi sản phẩm đầu ra (bài đọc, bài tập, slide, câu hỏi, kịch bản, comment mã, nhãn giao diện, rubric) 100% tiếng Việt có dấu.

## Chuẩn KS26 và phạm vi đã áp dụng

- KS26 (`docs/ks26/KS26_AI_FIRST.md`) là chuẩn của mọi môn, không còn điều kiện theo chương trình.
- Đợt 1 đã xong: bài đọc, câu hỏi bài đọc, quiz lesson, quiz đầu giờ và cuối giờ, tên thư mục của các phần này và công cụ chuyển đổi môn cũ.
- Phần của đợt 2 và 3 (slide, lab, bài tập, mini project, video, đề thi) chưa đổi: mục 2, 3, 5, 6 bên dưới và các skill tương ứng giữ nguyên, kể cả điều kiện riêng ghi trong skill.
- Cho tới khi xong đợt 2 và 3, không chạy pipeline hay chuyển đổi trên môn thật khi chưa có bản sao: slide, lab và bài tập về nhà chưa được bảo vệ khỏi bị ghi đè.

## Cây thư mục và chuyển đổi môn cũ

```text
<môn>/Session NN - <English title>/
  Lesson NN - <English title>/
    reading/             reading.html, reading.md
    reading_questions/   reading_questions.md
    lesson_quiz/         quiz.md, quiz.json, lesson_quiz_sNN_lNN.xlsx
  entrance_quiz/         entrance_quiz.md, entrance_quiz.xlsx
  exit_quiz/             exit_quiz.md, exit_quiz.xlsx
```

- Bảng tên duy nhất: `core/course_layout.py`. Thư mục của đợt 2, 3 còn giữ tên cũ (`Video/`, `Slide bài giảng/`, `Bài giảng trên lớp/`, `Bài tập/`, `Bài thực hành/`, `Mini project/`).
- Buổi và lesson được nhận theo số; thư mục đang có được giữ nguyên tên.
- Môn còn thư mục tên cũ (`Bài đọc/`, `Câu hỏi bài đọc/`, `Quizz lesson/`, `Quizz session/`) thì lệnh sinh học liệu của pipeline, `--scaffold` và harness đều dừng, in cách chuyển đổi. Chuyển đổi: `python scripts/migrate_course_to_ks26.py "<thư mục môn>"` chỉ in việc sẽ làm; thêm `--apply` để thực hiện, `--undo` để trả lại theo nhật ký `.ks26_migration.json`. Gặp xung đột thì không đổi gì. Tệp trong `Quizz session/` không rõ đầu giờ hay cuối giờ được chuyển vào `legacy/Quizz session/` và in ra.
- Học liệu đợt 1 đã có nội dung trên đĩa được giữ nguyên, trừ khi dùng `--force`. Lesson còn điểm lưu đang dở hoặc bản nháp thì được chạy tiếp.

## Tạo học liệu từ PM (đường chính)

- Người dùng đưa PM hoặc bảo làm tiếp một môn: làm theo `goi_ky_nang_hoc_lieu/skills/course_from_pm/SKILL.md` (Antigravity: `/course`). Agent tự viết học liệu, không cần khóa API.
- `main.py` là đường phụ, chỉ dùng khi người dùng yêu cầu rõ.
- Môn có đặc tả tạo từ PM: một việc chỉ xong khi cổng đạt VÀ một người soát khác người viết đã ghi `review ... --result pass`.

## Loại buổi

- Loại buổi ghi trong PM quyết định luồng sinh. Tên buổi chỉ được xét khi PM không ghi loại hoặc ghi giá trị không nhận ra.
- Hai loại đã ghi vẫn để tên buổi chọn luồng: "Kiểm tra" và loại ghép (lý thuyết + thực hành). Cả hai không có quiz đầu giờ, cuối giờ.

## 0. Nguyên tắc bắt buộc

1. **Bài đọc 5 mục cố định** (`section-1` đến `section-5`):
   - Mục 1, Bài toán thực tế: tiêu đề do LLM sinh theo bài, nêu vấn đề cụ thể. Cấm tiêu đề chung như "Giới thiệu" hoặc chép nguyên tên bài. Tiêu đề tổng quát.
   - Mục 2, Cú pháp và cơ chế: tiêu đề nêu kiến thức kỹ thuật cụ thể. Bài lập trình/cú pháp: mỗi mục con (2.1, 2.2...) có khối mã tĩnh minh họa cú pháp ngay bên dưới, không có khung chạy (bài dựng tay được đặt 1 trong 3 khung chạy ở Mục 2). Bài khái niệm/công cụ/quy trình: không sandbox rỗng; dùng sơ đồ SVG/Mermaid, bảng so sánh, khối lệnh.
   - Mục 3, Ví dụ tăng dần: ba ví dụ 3.1 (đơn giản), 3.2 (thêm một lớp), 3.3 (đầy đủ), mỗi ví dụ có `<h3>` đánh số, câu "Áp dụng mục 2.x", khung "Yêu cầu bài toán" và mã đầy đủ (môn không viết mã: khối lệnh, bảng hoặc sơ đồ).
   - Mục 4, Lỗi thường gặp và cách tránh: 4.1 kiến thức trọng tâm, 4.2 bảng quyết định, rồi 1 hoặc 2 lỗi, mỗi lỗi một tiêu đề bắt đầu bằng "Lỗi" và đủ bốn phần: Tình huống, (mã sai nếu môn có mã), Chạy thử, Vì sao, Cách sửa.
   - Mục 5, Tham khảo và tự kiểm tra: liên kết chính thức có thật, khối "Học cùng AI" (tối đa 80 từ, đúng 2 ý), đúng 2 câu tự kiểm tra trắc nghiệm, một nút kiểm tra.
   - Lesson đầu môn có thêm khối "Định hướng môn học" đặt trước Mục 1.
2. **15-Minute Micro-Learning**: tối đa 15 phút đọc (lesson đầu môn 16). Văn bản không tính mã 1.000–1.300 từ, trần 1.400 (lesson đầu môn 1.700); dưới 1.000 từ là cảnh báo, dưới 600 từ là lỗi; không nới 20%. Tối đa 3 khung chạy và 1 mô phỏng. Phút đọc = từ / 150 + dòng mã / 20 + 0,5 × khung chạy + 2 nếu có mô phỏng (`core/reading_budget.py`). Một vấn đề chính; gọn, dễ quét; cấm tường chữ.
3. **Problem-First**: cấm mở đầu bằng định nghĩa trừu tượng. Trình tự: tình huống thực tế, nỗi đau nghiệp vụ, hạn chế cách cũ, rồi mới khái niệm mới.
4. **Giàu hình ảnh**: bắt buộc có sơ đồ Mermaid, ảnh 16:9, visualizer khi phù hợp; không chỉ có chữ.
   - Mermaid dùng đúng 5 hình: Bắt đầu/Kết thúc `([...])`; Vào/Ra `[/.../]`; Quyết định `{"..."}`; Xử lý `["..."]`; Mũi tên `-->` hoặc `-->|Đúng|`/`-->|Sai|`. Cấm dùng hình bình hành cho hành động/tính toán.
   - Ảnh: vector phẳng 2D, tối giản, bảng màu doanh nghiệp (navy `#0f172a`, xám slate, xanh lục nhạt). Không chèn banner tiêu đề trong ảnh (tiêu đề thuộc `<h2>` và chú thích "Hình 1.1"). Nhãn trong ảnh 100% tiếng Việt có dấu, thuật ngữ kỹ thuật chuẩn (`API`, `SQL`) và biểu thức mã giữ nguyên tiếng Anh, còn lại tiếng Việt. Bố cục 3 lớp (ngữ cảnh, biến đổi dữ liệu, kết quả); cấm 3D, neon, cyberpunk.
5. **Câu hỏi theo tình huống**: không hỏi học thuộc; 100% câu hỏi nhắm vào tình huống nghiệp vụ, ứng dụng thực tế.
6. **Câu hỏi bài đọc chống tìm tắt** (`reading_questions.md`, self_test): kiểm tra người học thật sự đã đọc. Cấm câu hỏi giáo khoa chung ("Git là gì?"). Mỗi câu gắn với dữ liệu, mã, con số, trình tự, lỗi hoặc tham số tình huống riêng của chính bài đó, để tìm kiếm hay AI chung không trả lời được. Đúng 3 câu.
7. **Tự kiểm tra nhúng 1 trang** cuối bài đọc: đúng 2 câu, một nút kiểm tra.
8. **Video**: AI tạo kịch bản theo khung 3 phần (Mở đầu, Nội dung chính, Kết luận; mỗi phân cảnh có thời lượng, hình ảnh/hành động, lời thoại), mã, sơ đồ 2D, tài nguyên demo; giảng viên thật quay hình, live coding, giải thích. Chuẩn đầy đủ ở mục 6.
9. **Chất lượng như người viết**: rõ, đủ, trực quan, thực tế, có chuẩn đầu ra đo lường được (động từ Bloom đo lường được, không "hiểu", "ghi nhớ").
    - Từ cấm và cụm sáo rỗng: danh sách duy nhất ở `core/harness/text_rules.py` (validator, cổng, script và khối quy tắc của skill cùng đọc từ đó); không chép tay danh sách vào tệp khác. Dùng "Lỗi thường gặp", "Sai sót phổ biến", "Ngoại lệ cần lưu ý".
    - Tránh so sánh nhất khoa trương ("bậc nhất", "vô cùng", "triệt để").
10. **Trang nền sáng**: nền trang, khung chứa, thẻ, callout, sidebar dùng nền sáng, tương phản cao (`bg-white`, `bg-slate-50`, `border-slate-200`, `text-slate-900`/`700`). Chỉ khung mã và console được dùng nền tối (hệ thiết kế KS26: `#171719`). Nền pastel dùng chữ tối, không `text-white`. Không dùng lớp `dark:`.
11. **Ranh giới kiến thức**: chỉ dùng kiến thức đã dạy đến bài hiện tại (bài đọc, mã, bài tập, quiz). Cấm nhắc khái niệm/lệnh chưa học, kể cả trong tên biến và comment. Bài mở đầu/tổng quan/khái niệm: cấm chuỗi lệnh thực thi thuộc bài sau (`git init`, `docker run`, `try-except`, `class`...); tập trung lý do, bài toán tổng quát, infographic, sơ đồ, bảng so sánh. Reviewer phải từ chối nội dung vi phạm.
12. **Tiêu đề bài sạch**: `<h1>` chỉ là tên chủ đề, cấm tiền tố `Lesson 01 -`, `Bài 01 -`.
13. **Thứ tự cú pháp**: khi giới thiệu cú pháp, đặt thẻ Cú pháp (Syntax Card) trước, ngay sau là danh sách giải thích từng thành phần; từ khóa/placeholder đặt trong `<code>` in đậm.
14. **Hình theo bản chất bài**: bài khái niệm/tổng quan/kiến trúc (không có mã hay lệnh chạy được): ẨN hẳn Step-Tracker, dùng minh họa 2D, sơ đồ, thẻ so sánh. Bài thực thi/thuật toán: nhúng visualizer chạy từng bước (Play/Pause/Step, tô sáng dòng). Mục 3: môn lập trình dùng Live Code Sandbox (nút Chạy, console); môn công cụ/CLI/quy trình dùng khối lệnh tĩnh `<pre><code class="language-bash">`, thẻ so sánh luồng lệnh hoặc thẻ cấu hình.
15. **Một kịch bản thực tế duy nhất**: mỗi bài thiết lập đúng MỘT kịch bản nghiệp vụ ở Mục 1, theo chế độ `--domain` của pipeline (mã miền ép sẵn, tự chọn theo buổi, hoặc `none` khi không gắn miền); không hardcode tên miền hay tên môn; 100% mã, sandbox, thẻ cú pháp và visualizer ở Mục 2 và 3 mở rộng đúng kịch bản đó, giữ tên biến và logic nhất quán. Cấm đổi sang đề tài rời rạc giữa các ví dụ.

## 1. Bài đọc (`reading.html`) - nguồn sự thật của khóa học

- Không đoạn văn dài: dùng gạch đầu dòng và gạch con, mỗi ý 1-2 câu, in đậm thuật ngữ.
- Mục 1 có đúng 1 ảnh bối cảnh 16:9: tối đa 800px, căn giữa, `border-radius: 12px`, `box-shadow: 0 4px 20px rgba(0,0,0,0.08)`, viền `1px solid var(--border-color)`, chú thích in nghiêng ngay dưới.
- Lỗi thường gặp viết theo dạng bốn phần ở nguyên tắc 1; mỗi nhãn mở một đoạn riêng, không đặt trong bảng.
- Tự kiểm tra: `.selftest-question` có `justify-content: flex-start !important; gap: 8px !important; text-align: left !important;` (cấm `space-between`); `.selftest-answer` và phần tử con `text-align: left !important;`.
- Bài do pipeline sinh: mã Mục 2 là tĩnh, khung chạy (tối đa 3) dành cho Mục 3. Mỗi mục con 2.1–2.3 và mỗi ví dụ Mục 3 có khung "Yêu cầu bài toán" (sky) `p-4 rounded-xl border border-sky-200 bg-sky-50/60 text-slate-800 my-4` đặt trước mã.
- Đánh số `<h3>` theo mục cha (2.1, 2.2; 3.1, 3.2, 3.3; 4.1, 4.2), cấm đánh số độc lập 1., 2., 3.
- Visualizer từng bước (theo nguyên tắc 14) rộng 100%: `w-full my-8 rounded-2xl overflow-hidden shadow-xl`; có Play/Pause, Bước trước, Bước sau, Reset; chọn tốc độ (1.5s, 1.0s, 0.5s); tô sáng dòng đang chạy; vùng trạng thái biến/bộ nhớ; vùng console đầu ra (nền theo nguyên tắc 10). Mỗi trang tối đa 1 mô phỏng.
- Phong cách: câu, gạch đầu dòng, câu hỏi, giải thích và tiêu đề con kết thúc bằng dấu chấm. Chữ nghiêng chỉ cho chú thích dưới ảnh/sơ đồ. Cấm viết HOA toàn bộ trên tiêu đề, nút, nhãn (dùng Sentence Case hoặc Title Case). Cấm emoji dạng chữ; dùng biểu tượng SVG/Phosphor hoặc nhãn chữ `Lưu ý:`, `Mẹo:`, `Cảnh báo:`. Cấm thẻ ngoặc vuông viết hoa kiểu `[NOTE]`, `[TIP]`, `[WARNING]` (`core/harness/text_rules.py`).
- Mã: đúng cú pháp; định danh (biến, hàm, lớp) bằng tiếng Anh theo quy ước ngôn ngữ; thụt lề theo `core/code_style.py` (JavaScript, TypeScript, HTML, CSS: 2 khoảng trắng; Python, C, Java, SQL: 4); nhãn khối mã đúng (`python`, `javascript`, `html`, `css`, `bash`, `sql`...).

## 2. Bài tập (bộ chuẩn 15 bài, thêm 1 bài tổng hợp)

- Bộ chuẩn của pipeline và skill `exercise_generator`: 15 bài phân tầng Bloom, thêm Bài 16 (demo giảng viên trên lớp). Chi tiết từng nhóm: `goi_ky_nang_hoc_lieu/skills/exercise_generator/SKILL.md` mục 2 và `README.md` mục 3.2.
- Dựa trên vai trò doanh nghiệp thật (LMS, giỏ hàng...), không dùng bài thuật toán khô (kim tự tháp sao, giai thừa).
- Bloom: Bài 1-6 cơ bản: mã cũ có lỗi logic, người học đọc mã, lập bảng test, sửa lỗi. Bài 7-9 nâng cao: vai trò dev nhận việc, quy tắc nghiệp vụ và ca biên (có dữ liệu vào/ra mẫu). Bài 10-12 phân tích: tối ưu quy trình, ít nhất 2 phương án, bảng đánh đổi, lưu đồ trước khi viết mã. Bài 13-15 sáng tạo: mô-đun hoàn chỉnh, tự chủ tối đa, cấm cho sẵn mẫu vào/ra hay JSON schema; người học tự thiết kế schema, liệt kê ca lỗi biên, vẽ DFD, cài đặt theo thiết kế của mình.
- Bộ rút gọn 6 bài (bài 1-2 cơ bản, 3-4 nâng cao, 5 phân tích, 6 sáng tạo) chỉ dùng khi yêu cầu của khóa nêu rõ, như hai môn JavaScript ôn tập và nâng cao đã tạo. Không tự đổi từ bộ 15 sang 6 bài.
- Đề Markdown, đúng 5 mục H3: `1. Mục tiêu`, `2. Bối cảnh và vấn đề` (kèm lưu đồ Mermaid), `3. Quy tắc nghiệp vụ` (hoặc `3. Mã cũ`), `4. Yêu cầu`, `5. Quy định nộp bài`; cấm nhúng rubric vào đề.
- Rubric tách riêng (`rubric_XX.md`): bảng 100 điểm, 5 nhóm tiêu chí.
- Bài tập lập trình chạy được (xem PROJECT_STATE): có `starter/` kèm `tests.html` và `harness.js` để tự chấm.

## 3. Lab và Mini Project

Ba phần: Mục tiêu (2-3 kỹ năng, sản phẩm bàn giao); Mô tả và quy trình (tài nguyên đầu vào, bước đánh số); Checklist định lượng dạng `[ ]` để tự kiểm.

## 4. Quiz (9 nguyên tắc)

- Quiz lesson: 5 câu, 30 giây mỗi câu.
- Quiz đầu giờ và cuối giờ: 45 câu mỗi bộ, chỉ cho buổi lý thuyết. Buổi lý thuyết đầu tiên của môn (tính trên toàn bộ PM) chỉ có bộ cuối giờ.
- Mẫu import LMS giữ nguyên.

1. Mỗi câu đo đúng 1 khái niệm/kỹ năng cốt lõi của bài.
2. Không hỏi kiến thức chung tra Google được.
3. Dựa trên tình huống kỹ thuật cụ thể đã dạy.
4. Trình bày khách quan, độc lập: cấm cụm viện dẫn nguồn trong câu hỏi, đáp án, giải thích ("ở/trong slide", "trong/theo bài giảng", "theo/trong video", "theo lời giảng viên", "Theo Phần ...", "trong bài đọc", "dựa vào đoạn văn trên", "trong kịch bản doanh nghiệp").
5. Đáp án nhiễu dựa trên hiểu lầm có thật; cấm "Tất cả đều đúng", "Tất cả đều sai".
6. Bốn lựa chọn A-D dài và cấu trúc câu tương đương.
7. Không để lộ manh mối giữa câu hỏi và đáp án đúng.
8. Vị trí đáp án đúng phân bố ngẫu nhiên.
9. Chỉ hỏi kiến thức đã dạy đến buổi hiện tại.

## 5. Slide HTML (hỗ trợ bài giảng 1,5 giờ, không phải giáo trình nén)

- 15-20 slide mỗi buổi. Bìa: thẻ đỏ mã buổi (`Session 01`), tiêu đề đậm tối (`#0f172a`), tên môn chính thức. Mục lục: danh sách `1.`, `2.`..., tiêu đề `Nội dung bài học`.
- Tổng kết bài học: ngay trước slide kết thúc/Q&A, 3-6 ý cốt lõi, danh sách số phẳng, chữ lớn, cùng màu và bố cục với Mục lục.
- Chữ: nội dung tối thiểu 18px, gạch con tối thiểu 16px; quy tắc 3-30-300: tối đa 3 ý chính mỗi slide, tối đa 30 từ mỗi ý. Không emoji (dùng Phosphor SVG hoặc badge CSS).

## 6. Kịch bản video

- Chỉ sản xuất kịch bản (`Video/SCRIPT.md`), không dựng hay render video. Chuẩn đầy đủ: khối `PIPELINE-RULES` của `goi_ky_nang_hoc_lieu/skills/video_script_generator/SKILL.md` (3 phần Mở đầu, Nội dung chính, Kết luận; câu mở và câu kết nguyên văn; mỗi phân cảnh có thời lượng, hình ảnh/hành động, lời thoại; lý tưởng 3-7 phút, tối đa 10 phút). Bộ kiểm: `core/validators/video_script_validator.py`, chạy trong `core/graph.py`; không đạt sau 3 lần sinh thì trạng thái là chờ duyệt tay.
- Lời thoại là câu nói tự nhiên đầy đủ (ngữ cảnh, khái niệm, ví dụ, tóm tắt); phần hình ảnh chỉ mô tả ngắn gọn từ khóa, thẻ mã, sơ đồ.
- Cấm nói số slide ("Nhìn vào slide 3"); tránh so sánh nhất khoa trương ("nhất", "vô cùng", "triệt để").

## 7. Quy tắc dùng chung

- Mã dùng màu tương phản cao (`#79c0ff` biến, `#7ee787` chuỗi/số, `#ff7b72` từ khóa, `#ffa657` hàm). Console đầu ra: panel terminal font `JetBrains Mono`, chữ `#4ade80` (nền theo nguyên tắc 10).
- Sandbox chạy mã Python dùng Pyodide (`https://cdn.jsdelivr.net/pyodide/v0.25.0/full/pyodide.js`) với nút Chạy; môn JS chạy mã JS thật trong trình duyệt (ô sửa mã, nút Chạy, console giả lập, chống lặp vô hạn). Môn không chạy mã: không nhúng runtime.

## 8. Lỗi thường gặp và cách tránh

Kho kinh nghiệm theo nhóm: `goi_ky_nang_hoc_lieu/skills/lessons_learned/SKILL.md` (mỗi `<img>` có chú thích dưới; `<table>` bọc `div.overflow-x-auto`; đóng đủ thẻ; không placeholder chưa render; nhãn ngôn ngữ khớp công nghệ).

- Bài tập/lab môn lập trình: viết bài đọc trước, bài tập sau; trước khi giao chạy `python scripts/check_exercise_scope.py <thư mục môn> --forbid <cấu trúc chưa dạy>` và sửa tới 0 vấn đề (quy trình ở mục 8 của `goi_ky_nang_hoc_lieu/skills/exercise_generator/SKILL.md`).

## 9. Cổng kiểm chứng

- Một tài nguyên (bài đọc, slide, quiz, bài tập, lab) chỉ được báo là xong khi `python -m core.harness verify <đường dẫn>` trả mã thoát 0. Đường dẫn là tệp, thư mục bài hoặc cả thư mục môn; thêm `--kind` khi tên thư mục không đủ để nhận diện.
- Mã 1 là có lỗi: sửa học liệu rồi chạy lại. Mã 2 là không có lỗi nhưng một cổng bị bỏ qua vì máy thiếu công cụ: phải nêu rõ công cụ thiếu trong báo cáo, không được coi là đạt.
- Bài tập lập trình và slide HTML cần thêm `--runtime` (chạy test thật, đo vừa khung bằng trình duyệt). Slide `.pptx` thêm `--render` khi có PowerPoint trên Windows.
- Báo cáo nằm ở `storage/harness_reports/`. Cách dùng, bảng loại tài nguyên và công cụ tùy chọn: `docs/harness.md`.
- Môn có `course_spec.yaml` ở gốc thư mục môn (môn mới: `python -m core.harness init --pm <PM.xlsx>`; môn đã có mà không có PM thì dựng nháp bằng `python -m core.harness init <thư mục môn>`, rồi đọc lại và bổ sung `allowed`/`forbidden`, `tech_stack`).
- Trước khi giao hoặc nhận việc: `python -m core.harness next <course_spec.yaml>` tính lại trạng thái (chế độ tĩnh; kiểm runtime dùng `status --runtime`) rồi liệt kê nhiệm vụ sẵn sàng kèm đích, skill phải đọc và lệnh kiểm; làm đúng skill và lệnh kiểm đó. `--cached` chỉ dùng khi chắc đĩa không đổi.
- Tiến độ môn: `python -m core.harness status <course_spec.yaml>`; chỉ coi môn là xong khi mã thoát 0 (3 là còn thiếu hoặc chờ soát, 1 là có lỗi, 2 là thiếu công cụ, 4 là còn buổi chưa hỗ trợ). Không đánh dấu xong bằng tay.
