# Harness kiểm chứng học liệu

Harness (`core/harness/`) kiểm tra học liệu đã sinh theo chuẩn của dự án trước khi báo xong. Thiết kế: `docs/superpowers/specs/2026-10-27-harness-design.md`.

## Cách dùng

```bash
python -m core.harness verify <đường dẫn> [--kind K] [--runtime] [--render] [--json] [--report-dir DIR]
```

- `<đường dẫn>`: một tệp, một thư mục bài (bài tập, quiz) hoặc cả thư mục môn. Với thư mục môn, harness tự duyệt và chạy cổng phù hợp cho từng tài nguyên.
- `--kind K`: với một tệp hoặc một thư mục chứa một tài nguyên (thư mục bài tập, thư mục quiz): ép loại khi không nhận diện được từ tên. Với thư mục môn có nhiều tài nguyên: chỉ chạy các tài nguyên thuộc loại `K` (không có tài nguyên nào loại `K` thì báo lỗi).
- `--runtime`: chạy thật (Vitest, MySQL tạm, trình duyệt).
- `--render`: đo chữ tràn bằng PowerPoint (chỉ slide `.pptx`, chỉ Windows).
- `--json`: in báo cáo JSON ra màn hình thay cho bản tóm tắt.
- `--report-dir DIR`: ghi báo cáo vào `DIR` thay cho thư mục mặc định. `DIR` không được nằm trong thư mục đang kiểm chứng (lệnh từ chối, mã 1).

## Loại tài nguyên (`--kind`)

| Kind | Nhận diện | Kiểm tra |
| --- | --- | --- |
| `reading` | `reading/*.html` | Cấu trúc 5 mục, từ cấm, emoji, ngân sách từ và thời lượng |
| `slide_pptx` | `Slide bài giảng/*.pptx` | Kiểm tĩnh bộ slide; `--render` đo chữ tràn bằng PowerPoint |
| `slide_html` | `Bài giảng trên lớp/slides.html` | Kiểm tĩnh; `--runtime` đo vừa khung và lỗi console. Deck khung KS26 (`<main id="deck">` + `<section class="slide" data-chapter>`) dùng kiểm cấu trúc và đo 3 cỡ màn hình của `check_slides_ks26.py` thay cho đo cỡ chữ và `go(i)` của khung mặc định |
| `quiz_lesson` | `lesson_quiz/` (`quiz.md`, `.xlsx`) | Định dạng và quy tắc câu hỏi quiz bài |
| `quiz_session` | `entrance_quiz/`, `exit_quiz/` (`.md`, `.xlsx`) | Định dạng và quy tắc câu hỏi quiz buổi |
| `exercise` | `Bài tập/<số>_<tên>/` | Kiểm tĩnh đề, rubric, starter; `--runtime` chạy test của đáp án mẫu và starter |
| `lab` | `Bài thực hành/lab_guide.md` | Có mục `## Lab N - ... (K phút)` với số Lab tăng dần, không trùng; mỗi Lab có "Kết quả mong đợi" ngoài khối mã; có mục `Tổng kết` và `Rubric` |

Nhận diện theo tên thư mục cha, không phân biệt hoa thường và dấu tiếng Việt. Môn còn thư mục tên cũ của bài đọc, câu hỏi bài đọc hoặc quiz thì harness báo lỗi và yêu cầu chuyển đổi bằng `python scripts/migrate_course_to_ks26.py "<thư mục môn>"` (`--apply` để thực hiện, `--undo` để trả lại).

Tệp không nhận diện được trong một cây có tài nguyên chỉ được liệt kê ở mức `info` (trạng thái `unknown`, đếm riêng, không tính là đạt). Một tệp lẻ không nhận diện được (không có `--kind`), hoặc một thư mục không có tài nguyên nào được nhận diện, là lỗi (mã 1).

## Mã thoát

| Mã | Ý nghĩa |
| --- | --- |
| 0 | Mọi cổng đạt |
| 1 | Có ít nhất một lỗi (error); đường dẫn không tồn tại; không nhận diện được tài nguyên nào; hoặc `--report-dir` nằm trong đích |
| 2 | Không có lỗi nhưng một cổng bị bỏ qua vì thiếu công cụ. Không bao giờ được coi là đạt |

Cảnh báo (warning) không làm hỏng lần chạy.

## Báo cáo

Mỗi lần chạy ghi `storage/harness_reports/<thời điểm>_<tên>/report.json` và `report.md`. Nếu thư mục đang kiểm chứng chứa `storage/harness_reports/` (ví dụ kiểm chứng cả kho), báo cáo được ghi vào `harness_reports/` trong thư mục tạm của hệ thống. Dòng cuối của lệnh in đường dẫn thư mục báo cáo. Thư mục `storage/harness_reports/` và `storage/harness_cache/` không được commit.

Ảnh do `slide_pptx --render` xuất ra nằm ở `storage/harness_cache/render/deck_*`. Sau mỗi lần render thành công, harness chỉ giữ 5 thư mục mới nhất (`RENDER_KEEP` trong `core/harness/gates/slide_pptx.py`), tính chung mọi bộ slide; các thư mục cũ hơn bị xóa.

## Công cụ tùy chọn

Chỉ cần khi dùng `--runtime` hoặc `--render`. Thiếu công cụ thì cổng báo bỏ qua và lệnh trả mã 2.

| Công cụ | Dùng cho | Cách cài |
| --- | --- | --- |
| Playwright (Python) và Chromium hoặc Chrome cài sẵn | `slide_html --runtime`, chạy `tests.html` của bài tập | `pip install playwright` rồi `python -m playwright install chromium`; hoặc cài Google Chrome |
| Node.js và npm | Vitest cho bài tập `--runtime` | Cài Node.js LTS. Lần chạy đầu cần mạng để `npm install`; kết quả lưu ở `storage/harness_cache/node_ws` |
| `pytest` trong chính Python chạy harness | Bài tập Python `--runtime` | `pip install pytest`. Thiếu pytest thì cổng báo bỏ qua (mã 2) |
| MySQL Server 8 (`mysqld`) | Bài tập có cơ sở dữ liệu `--runtime` | Cài MySQL Server 8. Harness dựng một phiên bản tạm trên cổng trống, không bao giờ dùng cổng 3306, không tạo người dùng, xóa sau khi chạy |
| PowerPoint (Windows) | `slide_pptx --render` | Cài Microsoft PowerPoint |

## Đặc tả môn và lập lịch

Thiết kế: `docs/superpowers/specs/2026-10-27-harness-plan-design.md`. Mỗi môn có `course_spec.yaml` ở gốc thư mục môn. Từ đặc tả, harness suy ra danh sách nhiệm vụ (một nhiệm vụ = một tài nguyên cần có), phụ thuộc, đợt, và trạng thái (từ đĩa cộng kết quả `verify`). Không có lệnh đánh dấu xong: xong nghĩa là cổng đạt.

### Định dạng

```yaml
course_id: ten_thu_muc_mon          # trùng tên thư mục môn
title: Tên môn
program: KS26                       # tùy chọn, mặc định KS26; chuẩn KS26 áp cho mọi môn
tech_stack: ""                      # tùy chọn
notes: course_spec.md               # tùy chọn, tệp ghi chú tương đối từ thư mục môn
defaults:
  lesson_resources: [reading, reading_questions, quiz_lesson]
sessions:
  - folder: "Session 01 - ..."
    kind: theory                    # theory | practice
    resources: [quiz_session, exercises, slide_html, slide_pptx]
    exercises: 6                    # bắt buộc >= 1 khi có `exercises`
    lessons:
      - folder: "Lesson 01 - ..."
        title: Tên bài
        allowed: []                 # tùy chọn, phạm vi được dạy
        forbidden: []               # tùy chọn
        resources: [reading]        # tùy chọn, ghi đè defaults.lesson_resources
  - folder: "Session 02 - ..."
    kind: practice
    resources: [lab, exercises]
    exercises: 6
    depends_on_sessions: [0]        # tùy chọn; mặc định: session theory ngay trước
```

Tên thư mục so khớp không phân biệt hoa thường và dấu (`Bai tap` khớp `Bài tập`). Lỗi đặc tả in ra kèm vị trí, ví dụ `sessions[1].lessons[0].resources`.

### Tài nguyên

| Tài nguyên | Id nhiệm vụ | Đích (tương đối thư mục môn) | Cổng | Skill | Phụ thuộc |
| --- | --- | --- | --- | --- | --- |
| `reading` | `s01/l01/reading` | `<session>/<lesson>/reading/reading.html` | `reading` | `reading_generator` | không |
| `reading_questions` | `s01/l01/reading_questions` | `<session>/<lesson>/reading_questions/reading_questions.md` | `reading_questions` | `reading_questions_generator` | reading của lesson |
| `quiz_lesson` | `s01/l01/quiz_lesson` | `<session>/<lesson>/lesson_quiz/` | `quiz_lesson` | `quiz_generator` | reading của lesson |
| `quiz_session` | `s01/entrance_quiz`, `s01/exit_quiz` | `<session>/entrance_quiz/`, `<session>/exit_quiz/` | `quiz_session` | `quizz_session` | mọi reading của session |
| `exercises` | `s01/exercise_1` … `s01/exercise_N` | `<session>/Bài tập/<i>_*/` | `exercise` | `exercise_generator` | reading của session (theory) hoặc của session phụ thuộc (practice) |
| `slide_html` | `s01/slide_html` | `<session>/Bài giảng trên lớp/slides.html` | `slide_html` | `slide_html` | mọi reading của session |
| `slide_pptx` | `s01/slide_pptx` | `<session>/Slide bài giảng/*.pptx` | `slide_pptx` | `slide_deck` | mọi reading của session |
| `lab` | `s02/lab` | `<session>/Bài thực hành/lab_guide.md` | `lab` | `lab_generator` | mọi reading của session phụ thuộc |

Bài đọc, câu hỏi bài đọc, quiz lesson và quiz buổi chỉ nhận tên mới. Thư mục của đợt 2, 3 (`homework`, `slides`, `lab_guide`) nhận cả tên mới (tìm trước) và tên cũ. Quiz buổi là hai nhiệm vụ `s01/entrance_quiz` và `s01/exit_quiz`: chỉ buổi `theory` cần, và buổi `theory` đầu tiên chỉ cần `exit_quiz`; bộ đã có trên đĩa vẫn được liệt kê.

`s01`, `l01` là số thứ tự theo vị trí trong đặc tả (đặc tả tạo từ PM: số buổi, số lesson của PM). Cổng "tồn tại": đạt khi tệp đích có và không rỗng. Tệp khung rỗng tính là `missing` ở mọi loại. Đợt của nhiệm vụ = 1 + đợt lớn nhất của các phụ thuộc.

### Lệnh

```bash
python -m core.harness init <thư mục môn> [--force]
python -m core.harness plan <course_spec.yaml> [--json]
python -m core.harness status <course_spec.yaml> [--runtime] [--json]
python -m core.harness next <course_spec.yaml> [--limit N] [--json] [--cached]
```

- `init`: dựng `course_spec.yaml` nháp từ thư mục môn đã có (session, lesson, tài nguyên, số bài tập theo những gì đang có trên đĩa). Chỉ ghi đúng tệp này; đã có tệp thì từ chối (mã 1) trừ khi `--force`. Bản nháp cần người đọc lại: thêm `tech_stack`, `allowed`/`forbidden`.
- `plan`: chỉ đọc đặc tả, không chạy cổng; mỗi dòng `[đợt] id  kind  đích  ← phụ thuộc`.
- `status`: chạy cổng trên mọi đích đang có, ghi `storage/harness/<course_id>/state.json`, in số nhiệm vụ theo trạng thái (`done`, `missing`, `failed`, `blocked_tool`), rồi các nhiệm vụ chưa `done` kèm lỗi đầu tiên, thời điểm tính (`Trạng thái tính lúc ...`) và đường dẫn `state.json`. `--runtime` chỉ áp cho bài tập và slide HTML.
- `next`: in các nhiệm vụ sẵn sàng (chưa `done`, mọi phụ thuộc đã `done`), theo đợt rồi id. Mỗi khối có đích tuyệt đối, skill `goi_ky_nang_hoc_lieu/skills/<tên>/SKILL.md`, phụ thuộc, tệp ghi chú của môn, `allowed`/`forbidden`, lỗi đầu tiên và lệnh kiểm `verify`. Mặc định `next` luôn tính lại trạng thái từ đĩa (chế độ tĩnh) và ghi `state.json`; `next` mặc định tính tĩnh nên ghi đè `state.json` đang chứa kết quả runtime; muốn có lại kết quả runtime thì chạy lại `status --runtime`. Với đích là mẫu chưa có (bài tập `Bai tap/3_...`, `*.pptx`), khối có `verify_note` nhắc đổi đường dẫn lệnh kiểm sau khi tạo. `--cached` dùng lại `state.json` nếu còn mới, chỉ tính lại khi chưa có, khác `course_id` hoặc đường dẫn đặc tả, hoặc đặc tả sửa sau lần tính trước (thay đổi trên đĩa mà đặc tả không đổi thì không được phát hiện). `blocked_tool` không tính là xong cho phụ thuộc. Bản chữ in dòng `Trạng thái tính lúc <thời điểm>`; `--json` in đối tượng `{"updated_at": ..., "tasks": [...]}`. Mã thoát của `next` luôn là 0 khi chạy được, kể cả khi không có nhiệm vụ nào sẵn sàng; dùng `status` để biết môn đã xong chưa.

Lỗi đặc tả, thư mục không tồn tại, tệp đã có hoặc không ghi được `state.json`: in thông báo ra stderr, mã 1. Với `--json`, stdout chỉ chứa JSON.

### Đặc tả tạo từ PM

```bash
python -m core.harness init --pm "<PM.xlsx>" [--sheet "<tên sheet>"] [--course-dir "<thư mục môn>"] [--update]
python -m core.harness next <course_spec.yaml> [--only s02/l01]
python -m core.harness review <course_spec.yaml> <mã việc> --result pass|fail|needs-person|reopen --by "<ai soát>" --note "<lý do>"
python -m core.harness export-quiz "<...>/lesson_quiz/quiz.json" [--balance]
```

- Quy trình cho agent: `goi_ky_nang_hoc_lieu/skills/course_from_pm/SKILL.md`.
- Đặc tả có khóa `pm`; buổi và lesson dùng `id` theo số trong PM, thư mục suy từ `id` và `title_en`. `next` dừng khi còn `title_en` trống.
- Các khóa thêm: `title`, `title_en`, `details`, `expected_output`, `allowed`, `forbidden` ở buổi và lesson; `kind` nhận thêm `orientation`, `combined`, `test`, `mini_project`, `hackathon`, `exam`, `project`.
- Một việc là `done` khi cổng đạt và kết quả soát còn hiệu lực. Trạng thái thêm: `needs_review` (cổng đạt, chờ soát), `review_failed`, `needs_person` (ba lần soát không đạt, hoặc được giao cho người).
- `reopen`: người dùng cho làm lại một việc đang chờ người; đếm lại số lần không đạt.
- `init --pm --update` chỉ áp phần PM đổi so với lần trước (`.pm_snapshot.json` trong thư mục môn), giữ phần đã sửa trong đặc tả; sheet đã chọn được nhớ ở `pm_sheet`.
- Phạm vi, nội dung ghi ở dòng của buổi áp cho mọi lesson của buổi. Buổi ghép luôn được liệt kê ở "Chưa hỗ trợ" vì phần thực hành chưa giao tự động.
- Kết quả soát nằm ở `reviews/` trong thư mục môn, hết hiệu lực khi học liệu, bài đọc mà nó dựa vào hoặc thông tin PM của lesson, công nghệ của môn đổi; PM không có phạm vi thì cả khi danh sách lesson đã học trước đổi. Lệnh chỉ ghi lời khai của người soát.
- Đặc tả không có `pm` giữ cách tính cũ: cổng đạt là xong.

### Mã thoát của `status`

| Mã | Ý nghĩa |
| --- | --- |
| 0 | Mọi nhiệm vụ `done` |
| 1 | Có nhiệm vụ `failed` hoặc `review_failed`, hoặc đặc tả lỗi |
| 3 | Còn nhiệm vụ `missing`, `needs_review` hoặc `needs_person`, không có lỗi (chưa xong) |
| 2 | Chỉ còn nhiệm vụ `blocked_tool` (thiếu công cụ); không được coi là xong |
| 4 | Mọi việc được giao đã xong nhưng môn tạo từ PM còn buổi chưa hỗ trợ; không được coi là xong |

## Kết quả đã biết (2026-10-27)

Mục này là ảnh chụp tại ngày ghi ở tiêu đề, không tự cập nhật; chạy lại lệnh trên dữ liệu hiện tại trước khi dựa vào.

- Các khóa NodeJS và ReactJS đã duyệt đạt kiểm chứng tĩnh.
- Bài tập có số từ ngoài khoảng 350-700 chỉ bị cảnh báo, không làm hỏng.

## Cổng bài tập: bộ chạy và bài đặc biệt

- Bộ chạy `--runtime` chọn theo nội dung thư mục dự án, không theo tên môn, theo thứ tự: `vitest` (có `package.json` khai báo vitest), `browser` (có `tests.html` cùng `harness.js`), `pytest` (có `tests/test_*.py` hoặc `test_*.py` ở gốc).
- Bộ chạy `pytest` chép dự án sang thư mục tạm (bỏ `__pycache__`, `.pytest_cache`, `.git`, `.venv`, `node_modules`), chạy `python -m pytest` với thư mục làm việc là bản chép để mô-đun ở gốc import được bằng tên thường, đọc báo cáo JUnit rồi xóa thư mục tạm; quá 120 giây là lỗi. Tệp test không nạp được (lỗi import) tính là lỗi tệp (`suite_errors`), không tính là test. Test bị bỏ qua (skip) không tính là đạt.
- Luật đánh giá không đổi theo bộ chạy: đáp án mẫu phải đạt 100% test, starter phải còn test chưa đạt.
- Bài đặc biệt (số thứ tự lớn hơn 15: bài 16 tổng hợp trên lớp) chỉ cần `de_bai_bai_tap.md` (không rỗng) và `tieu_chi_cham_diem_ai.md`; không cần `starter/`, đáp án mẫu, hướng dẫn giảng viên. Với các bài này số tiêu đề `### ` khác 5 và số từ ngoài 350-700 chỉ là cảnh báo; từ cấm và emoji vẫn là lỗi. Bước `--runtime` bỏ qua im lặng (không có lý do bỏ qua, không có phát hiện). Bài 1 đến 15 giữ nguyên luật cũ.
- Khóa cũ dùng định dạng quiz json không đạt cổng quiz; cần đổi sang định dạng hiện hành.

## Bộ sinh gói bài tập có vòng nghiệm thu

- `agents/creators/exercise_package_creator.py` sinh bài 1-15 của môn có bộ chạy test (hiện: Python/pytest) thành một GÓI: đề, tiêu chí chấm, `starter/`, đáp án mẫu `tai_lieu_giang_vien/dap_an_mau/bai_<N>/` và `huong_dan_bai_<N>.md`. Model chỉ trả một khối JSON (prompt `templates/prompts/exercise_package.j2`); đề (đúng 5 tiêu đề `### `) và tiêu chí (tổng 100 điểm) được ghép tất định bằng `render_brief`, `render_criteria`. Môn ngôn ngữ khác hoặc môn không có mã vẫn dùng đường sinh đề + tiêu chí cũ (`UnsupportedStack`); bài 16 không đổi.
- Mỗi gói được ghi vào thư mục tạm rồi chạy chính cổng `exercise` với `--runtime` (pytest thật), cộng soát định danh tiếng Việt trong mọi tệp `.py` và chú thích lộ lỗi trong starter. Lỗi cụ thể (kể cả tên test hỏng) được trả lại cho model cùng bản JSON trước; tối đa 3 lần sinh.
- Hết lượt mà còn lỗi: giữ bản cuối và ghi `Bài tập/tai_lieu_giang_vien/can_duyet_tay.md` liệt kê các bài chưa đạt cổng (và các bài chưa kiểm runtime vì máy thiếu pytest). Không có bài nào cần duyệt thì tệp này không tồn tại. Giảng viên đọc tệp này trước khi phát bài.
- Bộ dọn của `homework_reviewer` giữ `starter/` trong thư mục bài và `tai_lieu_giang_vien/` ở gốc `Bài tập`, không coi là rác.

## Xử lý sự cố

- Mã 2: đọc dòng "Bỏ qua" trong kết quả để biết công cụ thiếu, cài theo bảng trên rồi chạy lại.
- "Không nhận diện được loại tài nguyên": thêm `--kind`, hoặc kiểm tra tên thư mục cha.
- `npm install` treo hoặc lỗi: kiểm tra mạng, xóa `storage/harness_cache/node_ws` rồi chạy lại.
- Khóa `.lock` còn sót trong `storage/harness_cache/` sau khi bị ngắt: tệp khóa ghi `<PID> <thời điểm>` của tiến trình giữ khóa. Nếu tiến trình đó không còn chạy, lần chạy sau chiếm khóa ngay; nếu không đọc được PID, khóa cũ hơn 30 phút mới bị bỏ qua. Có thể xóa tay khi chắc chắn không còn lần chạy nào.
