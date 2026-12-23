# Lược đồ dữ liệu của bộ skill tiếng Trung

Nguyên tắc: tác tử chỉ viết NỘI DUNG vào các tệp JSON dưới đây; script trong `scripts/` áp khung, màu, logo, nhãn, tệp LMS. Nhờ vậy Claude, Codex và Antigravity cho ra cùng một khung. Mọi chuỗi là tiếng Việt có dấu (kèm chữ Hán và pinyin có dấu thanh). Mọi tệp ghi UTF-8.

Thư mục một buổi (tên theo LMS, có số Buổi):

```
output/<MÃ MÔN>/Session NN - <tên buổi>/
  Lesson NN - <tên lesson>/
    Nguồn/            source.json, transcript.txt, lesson_analysis.json     (bước 1, skill chinese_video_analyzer)
    Bài đọc/          reading.json (spec), reading.html                       (bước 2, skill chinese_reading_builder)
    Câu hỏi bài đọc/  reading_questions.json, reading_questions.md
    Video/            popup.json (spec), popup_questions.json
    Quizz lesson/     quiz_lesson.json (spec), quiz.json, quiz.md, Quizz_SessionNN_LessonNN.xlsx   (skill chinese_quiz_homework_builder)
  Bài tập về nhà/     homework_spec.json, homework.md, homework.json
  Quizz session/      quiz_session.json (spec), Session NN._Quizz_Dau_Gio_*.xlsx, quizz_dau_gio.md, ..._Cuoi_Gio_*.xlsx, quizz_cuoi_gio.md
```

Thư mục `Nguồn/` và các tệp `*_spec.json`, `popup.json`, `reading.json`, `quiz_*.json` là bản làm việc, giữ lại để sửa tại chỗ khi cần.

## 1. `source.json` (do `fetch_video_source.py` ghi)

`{kind: "youtube"|"file", url, id, title, duration_sec, transcript_source, language, segments: [{start, end, text}], frames: [..]}`. `segments` rỗng nghĩa là CHƯA có transcript: dừng và xin transcript, không viết từ tiêu đề.

## 2. `lesson_analysis.json` (tác tử viết ở bước 1)

```json
{
  "lesson_type": "bai_khoa",
  "course": {"name": "HSK 0-3", "code": "XUEBA", "level": "HSK 1 (HSK 3.0)"},
  "position": {"buoi": 7, "lms_session": 6, "lesson": 2},
  "title_zh": "课文一", "title_vi": "Bài khóa 1: Số điện thoại của bạn là bao nhiêu?",
  "textbook_source": "Giáo trình Hán ngữ 1, bài 6 (hoặc: chỉ có transcript)",
  "known_before": ["你", "好", "..."],
  "chapters": [{"start": 0, "end": 95, "topic": "Chào hỏi và dẫn vào bài"}],
  "dialogue": [{"t": 120, "spk_zh": "王老师", "spk_py": "Wáng lǎoshī", "zh": "你好！", "py": "Nǐ hǎo!", "vi": "Chào em!"}],
  "vocab": [{"t": 200, "hanzi": "手机", "pinyin": "shǒujī", "pos": "danh từ", "meaning": "điện thoại di động", "strokes": "手 4 · 机 6"}],
  "grammar": [{"t": 300, "pattern": "Chủ ngữ + 的 + Danh từ + 是 + ...", "examples": [{"zh": "我的手机号是…", "py": "…", "vi": "…"}], "note": ""}],
  "pronunciation": [{"t": 60, "item": "不 + thanh 4 đọc bú", "explanation": "..."}],
  "teacher_warnings": [{"t": 410, "wrong": "…", "right": "…", "why": "…"}],
  "uncertain": ["Mọi chỗ transcript nghe không rõ hoặc cần đối chiếu giáo trình"]
}
```

- `lesson_type`: `ngu_am`, `bai_khoa` hoặc `ngu_phap`. Chọn theo nội dung video, không theo tên lesson.
- Mọi `t` là giây trong video lấy từ transcript; không ước lượng theo tỉ lệ khi transcript có mốc giờ. Chỗ nào chỉ ước lượng thì ghi vào `uncertain`.
- `known_before`: các chữ và từ đã học ở các lesson trước, căn cứ ranh giới kiến thức (không dùng từ chưa học trong quiz, bài tập).
- `strokes` của từ nhiều chữ ghi `老 6 · 师 6`; chỉ điền số đã tra (`check_strokes.py`), không đoán.

## 3. `reading.json` (đầu vào của `build_reading.py`)

```json
{
  "course_label": "HSK 0-3 · XUEBA-01",
  "eyebrow": "HSK 1 (HSK 3.0) · Buổi 7 · Lesson 02",
  "title_zh": "课文一", "title_vi": "Bài khóa 1: Số điện thoại của bạn là bao nhiêu?",
  "lead": "Một câu nêu phạm vi, có đối tượng cụ thể.",
  "goals": ["3 đến 5 ý, mỗi ý mở bằng động từ đo được"],
  "sections": [{"title": "Bài khóa", "sub": "课文 · Hội thoại gốc", "blocks": [ ...khối... ]}],
  "footer": "HSK 0-3 · Buổi 7 · Lesson 02",
  "listen": true
}
```

Khối (`t`): `p {text}`, `bullets {items}`, `h3 {text}` (dùng `{n}` cho số mục), `table {headers, rows, caption?}`, `formula {text}`, `callout {kind: note|err|good|tip, label, text}`, `scene {text}`, `dialogue {lines: [{spk_zh, spk_py, zh, py, vi}]}`, `vocab {rows: [{hanzi, pinyin, pos, meaning, strokes}], caption?}`, `drill {items: [{zh, py?, vi?}]}`, `tone_chart {caption?, examples?}`, `selftest {items: [{q, a}] đúng 5}`.

Chuỗi chấp nhận HTML nhẹ (`<strong>`, `<em>`, `<code>`). Không viết `<span lang>` cho chữ Hán (script tự bọc). `[[say:你好]]` chèn nút nghe. Mỗi bài có đúng một khối `selftest`; mục `Luyện tập` mở bằng `h3 "{n}.1. ..."` rồi `drill`, sau đó `selftest` (script tự đặt tiêu đề `N.2.`). Mẫu đầy đủ: `assets/examples/reading_bai_khoa.json`.

## 4. `quiz_lesson.json` (đầu vào của `build_quiz.py lesson`)

```json
{"course_code": "XUEBA", "buoi": 7, "lms_session": 6, "lesson": 2, "lesson_name": "Bài khóa 1",
 "items": [{"stem": "...", "correct": "...", "wrong": ["...", "...", "..."], "explanation": "...", "feedback": "Chưa chính xác! Hãy ôn lại ..."}]}
```

Đúng 5 câu, theo thứ tự nhãn `CONCEPT`, `PROCESS_FLOW`, `SPEC_OR_DIAGRAM_TRACE`, `COMPARISON`, `ANTI_PATTERN_DETECTION` (script gán). `lms_session` là số bài của giáo trình (KHÔNG phải vị trí Buổi); xlsx đặt tên theo `buoi`. Nhiễu phải là lỗi người học thật gặp, độ dài tương đương đáp án đúng. Mẫu: `assets/examples/quiz_lesson.json`.

## 5. `quiz_session.json` (đầu vào của `build_quiz.py session`)

```json
{"course_code": "XUEBA", "buoi": 7, "lms_session": 6, "topic_slug": "Số_điện_thoại", "seed": 20260707,
 "entrance": [{"stem": "...", "options": [["đáp án đúng", "lời giải"], ["nhiễu 1", "lời giải"], ["nhiễu 2", "lời giải"], ["nhiễu 3", "lời giải"]]}],
 "exit": []}
```

`entrance` đúng 45 câu: 30 bài cũ (12 ứng dụng nâng cao, 9 phân tích, 9 phân tích nâng cao) rồi 15 bài mới (6 hiểu cơ chế, 6 ứng dụng cơ bản, 3 phân tích cơ bản). `exit` đúng 45 câu bài mới (18 ứng dụng, 15 phân tích, 12 sáng tạo). Trong `options`, phương án ĐẦU TIÊN là đáp án đúng; script xáo vị trí. Mọi phương án có lời giải. Ma trận chi tiết: skill `quizz_session`.

## 6. `reading_questions.json` (đầu vào của `build_lms_items.py reading-questions`)

`{"lesson_name": "...", "questions": [{"question": "...", "answer": "- dòng 1.\n- dòng 2.\n- dòng 3."}]}`. Đúng 3 câu: câu 1 hỏi một đoạn thật trong bài, câu 2 đổi MỘT giá trị của chính đoạn đó, câu 3 dùng biên hoặc lỗi thường gặp. Mỗi câu gắn với dữ liệu riêng của bài (số điện thoại, tên nhân vật, từ của bài). Không in tên mức. Đáp án 2 đến 4 dòng gạch đầu dòng, mỗi dòng kết thúc bằng dấu chấm (`.` hoặc `。 ？ ！` cho câu tiếng Hán).

## 7. `popup.json` (đầu vào của `build_lms_items.py popup`)

`{"duration_sec": 553, "seed": 7, "questions": [{"stem": "...", "correct": "...", "wrong": ["...", "...", "..."], "time": 166, "rewind": 100}]}`. Đúng 3 câu, mốc `time` tăng dần, nằm trong video, đặt NGAY SAU đoạn thầy giảng kiến thức mà câu hỏi kiểm tra (tra trong `lesson_analysis.json`, không chia đều theo tỉ lệ). `rewind` là mốc đầu đoạn thầy giảng điểm đó, nhỏ hơn `time`. Đầu ra `popup_questions.json` khớp tham số của công cụ `lms_set_lesson_video` (`durationTime`, `questions`).

## 8. `homework_spec.json` (đầu vào của `build_homework.py`)

```json
{"title": "Buổi 7, Số điện thoại của bạn là bao nhiêu", "points_per_question": 10,
 "parts": [{"name": "Luyện phát âm", "lms_type": "Ghi âm", "level": "Dễ", "instruction": "Ghi âm.",
   "items": [{"prompt": "...", "answer": "đáp án mẫu (Hán + pinyin)", "criteria": [["tiêu chí", 3], ["tiêu chí", 7]]}]}],
 "notebook": {"instruction": "...", "extra": "Danh sách từ mới của buổi: ...", "criteria": [["...", 4], ["...", 6]]}}
```

Năm phần theo vị trí: 1 Luyện phát âm (Ghi âm, Dễ, 3 câu), 2 Trắc nghiệm (Trắc nghiệm, Dễ, 2 câu, có `options` 4 phương án và `answer` mở bằng chữ A đến D), 3 Sắp xếp câu (Tự luận, Khá, 2 câu), 4 Viết chữ Hán (Tự luận, Giỏi, 3 câu), 5 Ngữ pháp (Tự luận, Trung bình, 2 câu), rồi `notebook`. `lms_type` thuộc `Ghi âm | Trắc nghiệm | Tự luận | Nộp bài viết tay`; `level` thuộc `Dễ | Trung bình | Khá | Giỏi`. `criteria` là danh sách cặp (nội dung, điểm), cộng đúng bằng điểm của câu, hoặc một chuỗi cho câu đúng sai 10 hoặc 0 điểm. Mẫu: `assets/examples/homework.json`.

Trắc nghiệm: soạn đáp án đúng ở vị trí nào cũng được, `build_homework.py` tự xáo phương án (mỗi câu một vị trí đúng khác nhau, cố định theo `seed` hoặc tiêu đề). Trong `answer` và `criteria`, chữ A đến D đứng riêng là tên phương án theo thứ tự trong spec và được đổi theo; không dùng chữ A đến D đứng riêng với nghĩa khác. Đặt `"keep_option_order": true` ở đầu spec khi cần giữ nguyên thứ tự, ví dụ bài đã đăng lên LMS.
