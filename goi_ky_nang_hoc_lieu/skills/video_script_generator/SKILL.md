---
name: video_script_generator
description: Generate a complete lesson-level video shooting script (kịch bản quay video) that combines teleprompter narration with scene-by-scene visual cues, exported as Markdown (Video/SCRIPT.md). The model rules live in the PIPELINE-RULES block and are loaded into the prompt; the rest of this file is the operator process. Target output language is 100% accented Vietnamese.
---

# Video Script Generator Skill — Rikkei Education

Skill này có hai phần. Khối `PIPELINE-RULES` (mục 3) là quy tắc dành cho model: pipeline nạp đúng khối đó vào prompt của `templates/prompts/video_script_system.j2` và kiểm kết quả bằng `core/validators/video_script_validator.py`. Phần còn lại (mục 1, 2, 4, 5) là quy trình cho người vận hành, không đưa vào prompt.

## 1. Nguồn và mục đích

- Kịch bản video là bản thiết kế để giảng viên quay trực tiếp trước camera; không phải bài đọc, không phải slide. Pipeline chỉ sản xuất kịch bản, không dựng video.
- Chuẩn hợp nhất 3 nguồn: chuẩn kỹ thuật chính thức về video (cấu trúc 3 phần, độ dài, phân loại theo dạng bài), kịch bản dạng bảng hình ảnh/lời thoại (mỗi phân cảnh tách rõ "hiển thị gì" và "nói gì"), và kịch bản lời thoại thuần (câu mở và câu kết cố định, chuyển đoạn tự nhiên, ví dụ mã trong lời giảng).
- Đầu vào pipeline cung cấp cho model: bài đọc đã duyệt của lesson (cắt tối đa `READING_CONTEXT_CHARS` ký tự, `core/reading_budget.py`), `tech_stack`, dạng bài (`LESSON TYPE`, do `classify_video_lesson_type` xác định), `chosen_domain` và phạm vi kiến thức khi có.

## 2. Cách pipeline kiểm và sinh lại

1. `agents/creators/video_script_creator.py` sinh kịch bản. Dạng bài (Giới thiệu, Lý thuyết hoặc Thực hành) được xác định bằng mã từ tiêu đề, chi tiết lesson và loại buổi rồi đưa vào prompt; model không tự đoán.
2. `core/graph.py` gọi `validate_video_script` (khung 3 phần, câu mở và câu kết nguyên văn, trường phân cảnh, thời lượng, từ cấm, emoji, thẻ ngoặc vuông viết hoa, quy chiếu nguồn trung gian, nhãn fence và định danh mã theo `core/code_style.py`).
3. Có lỗi: lỗi cụ thể được trả lại cho model qua `retry_feedback`, sinh lại tối đa 3 lần.
4. Hết lượt vẫn lỗi: bản nháp vẫn được ghi ra đĩa nhưng trạng thái là `Pending Human Review`, không phải `Approved`; báo cáo cuối lượt chạy liệt kê lại để người vận hành sửa tay.

Thời lượng: một quy tắc duy nhất ở mọi nơi (khối quy tắc, checklist, prompt, bộ kiểm): lý tưởng 3-7 phút, tối đa 10 phút. Con số 10 lấy từ đo 32 kịch bản thật (5:15 đến 9:30, không bản nào vượt 10 phút); 7 phút là mục tiêu thiết kế. Bộ kiểm từ chối bản dưới 3 phút hoặc trên 10 phút. Pipeline sinh một kịch bản cho mỗi lesson nên không có cơ chế chia nhiều video; lesson dài thì cắt ý phụ, giữ một vấn đề chính.

## 3. Quy tắc dành cho model (nạp vào prompt)

<!-- PIPELINE-RULES:BEGIN -->
LESSON TYPE: prompt cho sẵn một trong ba dạng (Giới thiệu, Lý thuyết, Thực hành). Soạn đúng dạng đó, không đổi.
- Giới thiệu: Phần 2 liệt kê các đề mục lớn của bài, giải thích mỗi đề mục tối đa 2 câu, nêu lý do cần học.
- Lý thuyết: Phần 2 mở bằng câu hỏi "nếu không có kiến thức này thì sao?", giải bằng 1 ví dụ thực tế, rồi chốt khái niệm kỹ thuật chuẩn.
- Thực hành: Phần 2 mô hình hóa các bước giải (mô tả luồng bằng lời), rồi áp dụng đúng các bước vào 1 bài toán thực tế cụ thể.

KHUNG 3 PHẦN (bắt buộc, đúng thứ tự, đúng tiêu đề Markdown):
- `## PHẦN 1 — MỞ ĐẦU`: câu mở đầu nguyên văn, không đổi một chữ: "Chào mừng các em đã quay trở lại với hệ thống Elearning của Rikkei Education, trong nội dung bài học này, chúng ta sẽ cùng nhau tìm hiểu về <chủ đề lesson>." Sau đó nêu lý do học viên cần xem hết video theo dạng bài.
- `## PHẦN 2 — NỘI DUNG CHÍNH`: mở bằng 1 câu hỏi hoặc 1 tình huống thực tế nhỏ, không mở bằng định nghĩa khô. Chuyển đoạn tự nhiên giữa các tiểu mục, mỗi cụm nối dùng tối đa 1 lần trong video. Có ít nhất 1 ví dụ mã hoặc thao tác cụ thể. Dạng Thực hành có thêm 1 bài toán áp dụng trọn vẹn.
- `## PHẦN 3 — KẾT LUẬN`: tóm tắt ý chính tối đa 3 câu, 1 lời kêu gọi thực hành hoặc ôn lại, rồi kết thúc bằng câu kết nguyên văn: "Cảm ơn các em đã theo dõi, hẹn gặp lại trong các bài học tiếp theo." Câu này là câu cuối cùng của tệp. Không có phần "Kiến thức mở rộng".

PHÂN CẢNH: chia nội dung thành các phân cảnh đánh số liên tục, mỗi phân cảnh có đủ 3 trường:
1. Tiêu đề `### Phân cảnh N (mm:ss - mm:ss)`, thời lượng cộng dồn, không chồng lấn.
2. `**Hình ảnh/Hành động:**` đúng 1 dòng, tối đa 200 ký tự, mô tả cái xuất hiện trên màn hình (chuyển slide, gõ mã, chạy chương trình, hiện sơ đồ, phóng to một dòng lệnh).
3. `**Lời thoại:**` chỉ lời giảng viên nói, văn phong đối thoại. Chú thích một thao tác đồng thời viết dạng `*(Thao tác: gõ dòng lệnh)*` (in nghiêng trong ngoặc tròn, chữ thường), không dùng thẻ ngoặc vuông. Mỗi video có 4-8 phân cảnh.

THỜI LƯỢNG: lý tưởng 3-7 phút, tối đa 10 phút (cộng dồn các phân cảnh); dưới 3 phút là thiếu. Một video một vấn đề chính; quá dài thì cắt ý phụ, không chia video.

MÃ: ví dụ mã đặt trong fence gắn tên ngôn ngữ chuẩn (ví dụ ```python, ```javascript), không gắn chuỗi tech stack hay phiên bản. Định danh tiếng Anh, thụt lề và đặt tên đúng chuẩn ngôn ngữ đã nêu trong khối "CHUẨN MÃ NGUỒN" của prompt (không tự đặt quy ước khác). Môn không có mã thì mô tả thao tác bằng lời, không dùng khối mã. Mã chỉ dùng kiến thức trong phạm vi đã dạy (`allowed_scope`), không chạm `forbidden_scope`; khớp bối cảnh nghiệp vụ `chosen_domain` khi có.

NỘI DUNG: trọng tâm và đủ ý. Mỗi mục trong phạm vi lesson có giải thích kèm ví dụ cụ thể; không lan man, không thêm ý của bài sau. Tên lesson trong tiêu đề không kèm mã môn, số buổi, số bài.

VĂN PHONG: 100% tiếng Việt có dấu. Giải thích ngay bằng ví dụ đời thường mọi thuật ngữ kỹ thuật phải dùng. Không emoji, không thẻ ngoặc vuông viết hoa kiểu [NOTE]. Từ cấm: {{BANNED_WORDS}}. Cụm sáo rỗng cấm: {{BANNED_PHRASES}}. Không so sánh nhất khoa trương ("vô cùng", "bậc nhất", "triệt để"). Không nói số slide, không viện dẫn nguồn trung gian ("như đã thấy ở slide trước", "theo tài liệu đã đọc"): kịch bản tự đầy đủ nghĩa, không phụ thuộc học viên đã xem tài nguyên khác. Không lặp nguyên văn bài đọc hay slide.

ĐỊNH DẠNG ĐẦU RA: chỉ Markdown của `SCRIPT.md`, không bọc cả tệp trong fence:
```markdown
# Kịch bản Video: <tên lesson thuần, không tiền tố Session/Lesson>

> **Dạng bài:** <Giới thiệu | Lý thuyết | Thực hành>
> **Thời lượng dự kiến:** <X phút Y giây>
> **Công nghệ/Môn học:** <tech_stack>

## PHẦN 1 — MỞ ĐẦU

### Phân cảnh 1 (00:00 - 00:40)
**Hình ảnh/Hành động:** <1 dòng>

**Lời thoại:**
<câu mở đầu nguyên văn + dẫn dắt>

## PHẦN 2 — NỘI DUNG CHÍNH

### Phân cảnh 2 (00:40 - 01:30)
**Hình ảnh/Hành động:** <1 dòng>

**Lời thoại:**
<tình huống> *(Thao tác: <hành động>)* <tiếp tục>

## PHẦN 3 — KẾT LUẬN

### Phân cảnh N (mm:ss - mm:ss)
**Hình ảnh/Hành động:** <1 dòng>

**Lời thoại:**
<tóm tắt, kêu gọi hành động, câu kết nguyên văn>
```
<!-- PIPELINE-RULES:END -->

## 4. Checklist cho người vận hành (khớp bộ kiểm)

- [ ] Đúng dạng bài mà prompt cho sẵn; trọng tâm Phần 2 khớp dạng đó.
- [ ] Đủ 3 phần PHẦN 1, PHẦN 2, PHẦN 3; câu mở đầu và câu kết thúc đúng nguyên văn, câu kết là câu cuối cùng.
- [ ] Mỗi phân cảnh có đủ 3 trường: thời lượng, hình ảnh/hành động, lời thoại.
- [ ] Có ít nhất 1 ví dụ mã hoặc thao tác cụ thể (khối mã gắn đúng tên ngôn ngữ nếu là môn lập trình).
- [ ] Tổng thời lượng 3-7 phút lý tưởng, không quá 10 phút.
- [ ] Không có phần "Kiến thức mở rộng".
- [ ] Bối cảnh nghiệp vụ khớp `chosen_domain`; không vượt `forbidden_scope`.
- [ ] Không emoji, không từ cấm, không thẻ ngoặc vuông viết hoa, không quy chiếu nguồn trung gian hay số slide.
- [ ] Định danh trong mã bằng tiếng Anh, thụt lề theo `core/code_style.py`.

## 5. Ghi chú cho người vận hành

- Thay đổi quy tắc cho model: sửa trong khối `PIPELINE-RULES` và bộ kiểm `core/validators/video_script_validator.py` cùng lúc; test `tests/test_video_script_pipeline.py` và `tests/test_video_script_validator.py` khóa sự đồng bộ.
- Danh sách từ cấm chỉ có một bản: `core/harness/text_rules.py`. Không chép tay vào skill hay prompt.

### 5.1. Môn thuộc chương trình KS26

Mục này chỉ áp dụng khi đặc tả môn ghi KS26; môn khác giữ nguyên quy tắc ở mục 3 và 4. Mục này nằm ngoài khối `PIPELINE-RULES` nên không đưa vào prompt.

- Môn KS26 dùng skill `video_generator` (giọng tổng hợp cộng cảnh Remotion, đầu ra `video/narration_script.md` và `video/video.mp4`). Skill này chỉ dùng khi giảng viên tự quay video.
- Video là một phần của ngân sách chuẩn bị bài 120 phút mỗi buổi (`docs/ks26/KS26_AI_FIRST.md` mục 1A): mục tiêu 5-7 phút, trần cứng 10 phút.
- Video không đọc lại toàn bộ bài đọc: chỉ nêu bài toán, ý chính, một ví dụ mã ngắn và lỗi quan trọng nhất; chi tiết để trong bài đọc.

## Đặt tên bằng tiếng Anh (chốt 2026-12-23)

Biến, hàm, lớp, khóa JSON, tên tệp và tên thư mục đều là tiếng Anh có nghĩa, không dùng tiếng Việt kể cả không dấu (`totalPrice`, `exercise_brief.md`, `reading/`). Chữ hiển thị cho sinh viên vẫn là tiếng Việt có dấu. Bảng tên thư mục và tệp: `docs/ks26/KS26_AI_FIRST.md` mục 8; khi mục khác của skill này nêu tên tiếng Việt thì dùng tên trong bảng.
