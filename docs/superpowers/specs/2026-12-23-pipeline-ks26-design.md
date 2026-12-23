# Pipeline chỉ dùng chuẩn KS26

Ngày: 2026-12-23. Trạng thái: chờ duyệt (đã qua một lượt rà soát đối chiếu với mã).

Người dùng đã chốt: KS26 là bộ chuẩn tạo học liệu của RE; ghép vào quy trình tạo **toàn bộ** tài nguyên; **thay hẳn chuẩn cũ**, không giữ hai bộ. Các mục ghi "(Claude chọn)" là lựa chọn của Claude, người dùng có thể đổi khi duyệt.

## 1. Vấn đề

`python main.py --pm ...` chưa áp KS26 ở bước sinh nào. KS26 chỉ có tác dụng khi agent tự đọc phần KS26 trong `SKILL.md`. Pipeline chỉ nạp khối `PIPELINE-RULES` vào prompt; khối đó, các hằng số và các bộ kiểm đều theo chuẩn cũ. Chỉ sửa prompt thì bộ kiểm sẽ từ chối bài đúng KS26.

## 2. Mục tiêu và ranh giới

**Mục tiêu**
1. Mọi môn chạy qua `main.py` ra học liệu đúng `docs/ks26/KS26_AI_FIRST.md`, không cần khai báo gì thêm.
2. Prompt, bộ kiểm lúc sinh và cổng `core.harness verify` dùng chung một nguồn số và tên.
3. Xóa quy tắc cũ khỏi mã, skill và tài liệu điều khiển agent.

**Không làm**
- Không đụng sandbox chạy mã (`core/sandbox/`), giữ yêu cầu trước đây của người dùng.
- Không tạo giọng đọc và không dựng `video.mp4` trong pipeline; việc đó cần máy đã cài VieNeu và Remotion.
- Không đổi bộ skill tiếng Trung (`chinese_*`): bộ này không chạy qua `main.py`.
- Không tự sinh lại hoặc sửa nội dung các môn đã có trong `output/`.
- Không làm skill cho Project cuối môn (KS26 cũng chưa có).

**Coi là hỏng nếu**
- Một môn bị lẫn thư mục tên cũ và tên mới.
- Bài sai chuẩn được báo "đạt", hoặc phần KS26 chưa làm được bị bỏ qua mà không báo.
- Học liệu đang có bị ghi đè hoặc mất.

## 3. Các cách đã cân nhắc

| Cách | Đánh đổi | Kết quả |
|---|---|---|
| KS26 mặc định, môn dở dang giữ chuẩn cũ | An toàn cho môn cũ, phải nuôi hai bộ quy tắc | Không chọn |
| **Thay hẳn chuẩn cũ** | Mã gọn, một chuẩn; môn cũ phải đổi tên thư mục trước khi chạy tiếp | **Người dùng chọn** |
| Chỉ bật khi khai báo | Ít rủi ro nhất, quên khai báo là ra chuẩn cũ | Không chọn |

## 4. Thiết kế chung cho cả ba đợt

### 4.1 Một nguồn cho tên thư mục và tệp

Tệp mới `core/course_layout.py` chứa toàn bộ tên theo KS26 mục 8 và hàm dựng đường dẫn. Agent, `cli/`, `core/` và `core/harness` lấy tên từ đây; không nơi nào khác ghi cứng tên thư mục. Một test quét mã để giữ điều này.

### 4.2 Tên Session và Lesson bằng tiếng Anh

PM ghi tiêu đề tiếng Việt, còn KS26 yêu cầu `Session 01 - <English title>`. Cách làm (Claude chọn):
- Nếu trên đĩa đã có thư mục bắt đầu bằng `Session 01` hoặc `Lesson 01` thì **dùng nguyên tên đó**, không tự đổi.
- Nếu chưa có, dịch tiêu đề của cả môn trong một lần gọi LLM rồi tạo thư mục. Lời gọi lỗi thì dùng tên trần `Session 01` và in cảnh báo.
- Bỏ cơ chế tự đổi tên thư mục khi tiêu đề PM thay đổi. Tiêu đề hiển thị cho sinh viên vẫn lấy nguyên từ PM.
- `get_lesson_dir` và `get_or_rename_sanitized_folder` gộp vào `course_layout`, tránh hai nơi tính ra hai tên khác nhau.

### 4.3 Môn đã có trong `output/`

- Pipeline gặp thư mục tên cũ thì **dừng trước khi gọi LLM**, liệt kê các thư mục đó và chỉ lệnh chuyển đổi. Không ghi gì.
- Script mới `scripts/migrate_course_to_ks26.py <thư mục môn>`: mặc định chỉ in kế hoạch đổi tên; thêm `--apply` mới đổi. Được gộp hai thư mục cũ vào một thư mục mới; chỉ dừng khi trùng **tên tệp**, không bao giờ ghi đè. Có tệp nhật ký để hoàn tác bằng `--undo`.
- **Bài đã chuyển không bị sinh lại** (Claude chọn). Chạy lại `main.py` thì tệp đã có nội dung được giữ nguyên và báo "giữ bản cũ, chưa theo KS26"; chỉ thêm `--force` mới sinh lại. Tài nguyên đã khóa duyệt vẫn khóa như hiện nay. Quy tắc này dựa vào tệp trên đĩa, không dựa vào điểm lưu.
- Bảng chuyển đổi (Claude chọn cho các chỗ chuẩn không nêu):

| Cũ | Mới |
|---|---|
| `Bài đọc/`, `Câu hỏi bài đọc/`, `Quizz lesson/` | `reading/`, `reading_questions/`, `lesson_quiz/` |
| `Quizz session/` | Tách theo tên tệp: đầu giờ vào `entrance_quiz/`, cuối giờ vào `exit_quiz/` |
| `Slide bài giảng/`, `Bài giảng trên lớp/` | Gộp vào `slides/` |
| `Bài thực hành/`, `Mini project/` | `lab_guide/`, `mini_project/` |
| `Video/SCRIPT.md` | `video/SCRIPT.md` |
| `Bài tập/` của buổi lý thuyết, bài 1–15 | `homework/` |
| Bài 16; `Bài tập/` của buổi thực hành; `Đề thi thực hành/`, `Đề thi trắc nghiệm/`, `Câu hỏi vấn đáp/`; `Bài kiểm tra đầu giờ/`, `Tài liệu đặc tả SRS/` | `legacy/`, giữ nguyên tên bên trong; harness bỏ qua thư mục này |

- Script chỉ đổi tên thư mục và tệp, không sửa nội dung. Bài cũ có thể không qua cổng KS26 (ví dụ quá số từ); đó là kết quả đúng, người dùng quyết định có sinh lại hay không.
- Môn đã xong và không chạy lại thì để nguyên, đúng KS26 mục 8.

### 4.4 Quy tắc trong skill

- Khối `PIPELINE-RULES` được viết lại theo KS26. Phần KS26 dạng "chỉ áp dụng khi..." được nhập vào thân skill; quy tắc cũ trái KS26 bị xóa.
- `slide_html` và `video_generator` chưa có khối này nên được thêm mới; `hackathon_exam_generator` cũng vậy ở đợt 3.
- `docs/ks26/KS26_AI_FIRST.md` vẫn là chuẩn gốc, đổi câu "Áp dụng khi đặc tả môn ghi `program: KS26`" thành áp dụng cho mọi môn.
- Cập nhật `.agents/AGENTS.md`, `docs/quy_chuan_chi_tiet.md`, `docs/TIEU_CHUAN_BAI_DOC.md`, `README.md` theo từng đợt, rồi sinh lại tệp cửa vào bằng `sync_agent_entrypoints.py`. Chạy script này ở bản clone có đường dẫn ngắn: ở đường dẫn quá dài trên Windows, nó tưởng 4 skill đã bị xóa và xóa nhầm wrapper.

### 4.5 Hồ sơ nhóm môn

`docs/ks26/ho_so_mon/` có 4 hồ sơ, mới một hồ sơ đã kiểm chứng (`thuat_toan_python`); chưa có hồ sơ cho web, JavaScript, SQL, Git, thiết kế. Cách làm (Claude chọn): hàm `resolve_profile(tech_stack, course_name)` trả hồ sơ phù hợp hoặc `None`. Có hồ sơ thì nạp phần liên quan vào prompt; không có thì dùng quy tắc chung và in rõ "chưa có hồ sơ nhóm môn". Không dùng tạm hồ sơ của nhóm khác. Viết hồ sơ mới là việc riêng, cần bài thử và người duyệt.

### 4.6 Harness

- Trường `program` trong `course_spec.yaml` vẫn đọc được để không hỏng đặc tả đã viết, nhưng mặc định là `KS26` và không còn làm đổi hành vi.
- Planner, `init` và bảng nhận diện chỉ dùng tên mới. Gặp tên cũ thì báo lỗi kèm lệnh chuyển đổi, không im lặng coi là thiếu.

## 5. Đợt 1: nền tảng, bài đọc, câu hỏi, quiz

### 5.1 Bài đọc

| Điểm | Chuẩn mới |
|---|---|
| Thời gian | ≤ 15 phút; lesson đầu môn ≤ 16 phút |
| Số từ, không tính mã | Mục tiêu 1.000–1.300; trần 1.400; lesson đầu môn trần 1.700 |
| Khung chạy và mô phỏng | Tối đa 3 khung chạy, 1 mô phỏng |
| Tự kiểm tra | Đúng 2 câu |
| "Học cùng AI" | Mục 5, trước tự kiểm tra, ≤ 80 từ, đúng 2 ý, mức AI-1 |
| Lesson đầu môn | Khối `course-orientation` trước Mục 1, đúng 3 phần |
| Mục 3 và 4 | Theo K5 và K6 của `reading_generator` |

- **Cách đo.** Chuyển công thức của `dem_thoi_luong.py` vào `core/reading_budget.py`; script cũ gọi lại hàm đó. Bộ kiểm đo trên `reading.html` bằng cùng công thức, bỏ nhãn giao diện, thanh bên, mã và khối kết quả. Test so kết quả đo HTML và Markdown của cùng một bài, lệch không quá 10%.
- **Bỏ sai số nới 20%** của bộ kiểm cũ: trần KS26 là trần thật. Dưới 1.000 từ chỉ cảnh báo, dưới 600 từ là lỗi (Claude chọn).
- **Bộ dựng trang.** Giữ `core/renderers/reading_renderer.py` vì nó hỗ trợ Python, JavaScript, SQL và môn không có mã; `md_to_reading_html.py` chỉ chạy Python. Sau khi dựng, áp lớp thiết kế KS26 bằng `apply_design.py`. Script này đang tìm thẻ phông chữ, `tailwind.config` và tiêu đề viết trên một dòng, còn `templates/html/reading_master.html.j2` viết trên nhiều dòng, nên phải sửa phần nhận diện và có test cho từng thay thế. Dạng thẻ tóm tắt mở hộp thoại (K7) thêm vào mẫu trang của dự án.
- **Lesson đầu môn** là lesson đầu tiên của buổi lý thuyết đầu tiên trong PM. Buổi có loại Định hướng khai báo rõ trong PM vẫn dùng luồng định hướng riêng.
- **Số liệu đo.** Prompt cấm bịa số đo; số chưa có lần chạy thật thì không được nêu.

### 5.2 Câu hỏi bài đọc, quiz lesson, quiz buổi

- Câu hỏi bài đọc: vẫn 3 câu, trả lời được trong 1–2 câu ngắn, gợi ý 2–3 gạch đầu dòng, mức AI-0. Ghi ở `reading_questions/`.
- Quiz lesson: vẫn 5 câu, 30 giây mỗi câu. Ghi ở `lesson_quiz/`: `quiz.md`, `quiz.json`, `lesson_quiz_s01_l01.xlsx`.
- Quiz buổi: `entrance_quiz/entrance_quiz.md|.xlsx` và `exit_quiz/exit_quiz.md|.xlsx`, mỗi bộ 45 câu. Buổi lý thuyết đầu tiên chỉ có `exit_quiz`. Ma trận câu hỏi và mẫu import giữ nguyên.
- Quiz buổi chỉ sinh cho buổi lý thuyết, theo bảng mục 4 của chuẩn. Hiện buổi Định hướng cũng có quiz buổi; phần này bị bỏ (Claude chọn).

### 5.3 Các nơi đọc bài đọc và quiz

`core/lesson_summary.py`, `quiz_creator`, `reading_questions_creator`, `lab_guide_creator`, `slide_deck_creator`, `scorm_exporter`, `obsidian_*`, `quiz_repair`, trang rà soát, khóa duyệt và các script trong `scripts/` có ghi tên thư mục đều chuyển sang `course_layout`.

## 6. Đợt 2: bài tập và thực hành

- **Bài tập về nhà:** 16 bài, 4 mức × 4 bài, ở `homework/<N>_<level>_<k>_<slug>/`. Đề 100–150 từ, có mức AI, có ít nhất một bài phản biện mã AI. Danh sách 6 bài giao mặc định (2 cơ bản, 2 nâng cao, 1 phân tích, 1 sáng tạo) ghi trong tài liệu giảng viên. Bài 16 "tổng hợp tại lớp" của buổi lý thuyết bị bỏ.
- **Buổi thực hành:** thay bộ 5 gói bài bằng `lab_guide/` (tầng Bắt buộc khoảng 90 phút, một chặng phản biện mã AI, tầng Nâng cao), `in_class_exercise/` (30 phút) và `home_practice/` (60–90 phút).
- Buổi lý thuyết không còn sinh lab.
- Lab lấy kiến thức từ bài đọc của các buổi lý thuyết trước, vì buổi thực hành không có lesson.
- Cổng `exercise` nhận thêm `in_class_exercise/` và `home_practice/`. Mẫu tên tệp cũ trong cổng (`de_bai_bai_tap.md`, `tieu_chi_cham_diem_ai.md`) được bỏ.
- **Test sinh viên tự chạy theo ngôn ngữ** (Claude chọn). Hiện gói bài chạy được chỉ có cho Python.

| Môn | Đợt 2 làm |
|---|---|
| Python | Giữ gói pytest hiện có, đổi theo cấu trúc mới |
| JavaScript | Làm mới gói có `starter/` và test; cổng đã có sẵn bộ chạy vitest và trình duyệt |
| SQL, Java, C và ngôn ngữ khác | Bảng đầu vào và kết quả mong đợi; cổng trả cảnh báo "chưa có test tự chạy", không coi là đã kiểm bằng test |
| Môn không có mã | Bảng tình huống và kết quả mong đợi, là hình thức chính thức |

  Quy tắc này áp cho cả `in_class_exercise/`, `home_practice/` và mini project ở đợt 3.
- Skill `practice_session_generator` ngừng dùng trong pipeline.

## 7. Đợt 3: slide, video, mini project, thi

- **Slide:** `slides/slides.html` dựng trên `ks26_slide_frame.html` từ các bài đọc của buổi, kiểm bằng `check_slides_ks26.py`. Bảng tài nguyên KS26 không có PowerPoint, nên `--parts all` không sinh `.pptx` nữa; vẫn sinh được khi yêu cầu riêng `--parts slide_pptx` (Claude chọn).
- **Video:** sinh `video/narration_script.md`, `video/scenes.tsx`, `video/popup.md` (đúng 2 câu); chạy phần kiểm không cần giọng. Pipeline in lệnh `make_video.py` để người dùng dựng. `SCRIPT.md` không còn được sinh.
- **Mini project:** ghi ở `mini_project/`, thêm mức AI từng phần và nhật ký phản biện.
- **Hackathon và thi cuối môn:** theo `hackathon_exam_generator`. Pipeline chỉ sinh **một đề mẫu** cùng đáp án, starter, bộ chấm và ngân hàng câu hỏi, rồi chờ duyệt; bộ 12 đề là lệnh riêng sau khi duyệt.
  - Buổi Hackathon hiện đang chạy qua bộ sinh mini project, nên phải tách luồng mới. Thi giữa môn đi cùng luồng này; `exam_generator` ngừng dùng.
  - Dạng đề: môn có hồ sơ đã kiểm chứng theo Phần B của skill. Môn khác dùng chuẩn chung ở Phần A (IT108) và luôn ở trạng thái **chờ duyệt tay** (Claude chọn).
  - Thư mục: `exam/student/`, `exam/teacher_materials/`, `exam/question_bank/`, `exam/source/`; sửa cây thư mục tiếng Việt ở mục B7 của skill cho khớp.
  - Thêm cổng `exam` mức tĩnh: đủ tệp, thang điểm cộng đúng 100, ngân hàng câu đúng mẫu import, khung trống được 0 điểm khi có bộ chấm.
- **Project cuối môn:** báo "chưa hỗ trợ", không sinh bằng luồng khác.

## 8. Xử lý lỗi

- Bài không đạt sau số lần thử hiện có: vẫn ghi bản nháp kèm dấu cần duyệt tay như hiện nay, không báo đạt.
- Thiếu công cụ kiểm: báo "bị bỏ qua", không tính là đạt.
- Điểm lưu và bộ đệm LLM của lần chạy chuẩn cũ không được dùng lại: thêm mã phiên bản chuẩn vào khóa của cả hai. Việc này không làm bài đã có trên đĩa bị ghi đè (mục 4.3).

## 9. Kiểm thử và phát hành

- Mỗi đợt: viết test trước, chạy toàn bộ test ở đường dẫn ngắn. Test khẳng định hành vi cũ được sửa theo KS26, không xóa để cho qua.
- Kiểm đầu cuối bằng LLM giả: môn mẫu ba buổi (lý thuyết, thực hành, lý thuyết) cho một môn Python, một môn JavaScript và một môn không có mã; đối chiếu cây thư mục và chạy `core.harness verify`.
- Chạy thật với Gemini cần khóa API và tốn chi phí, nên chỉ làm khi người dùng đồng ý: một lesson mỗi đợt.
- Làm trên nhánh `feat/pipeline-ks26`, mỗi mục đích một commit. **Chỉ gộp vào `main` khi xong cả ba đợt**, vì giữa chừng có tài nguyên mới và tài nguyên cũ lẫn nhau.

## 10. Để người làm tự quyết

Tên hàm và cách chia module trong `course_layout`, câu chữ prompt, thứ tự commit trong một đợt, dạng tệp nhật ký của script chuyển đổi.
