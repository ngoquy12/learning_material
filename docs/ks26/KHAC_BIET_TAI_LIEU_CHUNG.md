# Khác biệt giữa tài liệu chuẩn chung của gói KS26 và của dự án

Phạm vi: so `AGENTS.md`, `quy_chuan_chi_tiet.md`, `TIEU_CHUAN_BAI_DOC.md`, `HUONG_DAN_SU_DUNG.md` trong gói KS26 với `.agents/AGENTS.md`, `docs/quy_chuan_chi_tiet.md`, `docs/TIEU_CHUAN_BAI_DOC.md`, `docs/HUONG_DAN_SU_DUNG.md`. Chỉ đọc, không sửa các tệp của dự án. Người dùng tự duyệt vì `AGENTS.md` và `quy_chuan_chi_tiet.md` điều khiển mọi agent và có `tests/test_operator_docs_consistency.py`.

Ba loại: **Chung** (chuẩn hóa chung nên áp dụng), **KS26** (riêng KS26, nên thành mục điều kiện), **Dự án mới hơn** (dự án đã sửa sau gói, giữ bản dự án).

Kết luận chung: gói là bản cũ hơn dự án ở hầu hết các tệp. Chỉ có hai nhóm nên lấy từ gói là mục KS26 (loại KS26) và một vài chỗ sửa mâu thuẫn nhỏ.

## 1. AGENTS.md so với .agents/AGENTS.md

| Khác biệt | Loại | Đề xuất |
|---|---|---|
| Gói có mục "Chương trình KS26 (AI-first)": môn ghi `program: KS26` đọc thêm chuẩn KS26, tệp đó thắng khi khác | KS26 | Thêm mục ngắn vào `.agents/AGENTS.md`, trỏ tới `docs/ks26/KS26_AI_FIRST.md` |
| Gói có một dòng ở mục Bài tập: môn KS26 mặc định 6 bài, có phân tầng Bắt buộc / Nâng cao | KS26 | Thêm dòng tương ứng, trỏ `docs/ks26/KS26_AI_FIRST.md` mục 3.3 |
| Dự án thêm đoạn mở đầu: đây là bản chuẩn duy nhất, pipeline không nạp tệp này, skill và mã thắng khi lệch | Dự án mới hơn | Giữ bản dự án |
| Dự án đổi quy tắc từ cấm: một danh sách duy nhất ở `core/harness/text_rules.py`; gói còn chép tay danh sách trong văn bản | Dự án mới hơn | Giữ bản dự án |
| Dự án thêm quy tắc định danh và thụt lề theo `core/code_style.py`, quy tắc `--domain` cho kịch bản duy nhất, không hardcode tên miền | Dự án mới hơn | Giữ bản dự án |
| Dự án thêm mục 9 "Cổng kiểm chứng" (`python -m core.harness verify/next/status`) | Dự án mới hơn | Giữ bản dự án |
| Dự án đánh số lại nguyên tắc (15 nguyên tắc), gói đánh số 16 vì còn một nguyên tắc về luồng tài nguyên đã gỡ | Dự án mới hơn | Giữ bản dự án; không áp dụng nguyên tắc đã gỡ |
| Gói ghi bộ bài tập "thêm 2 bài tổng hợp (Bài 16 và Bài 17)"; dự án ghi thêm 1 bài (Bài 16), không có Bài 17 | Dự án mới hơn | Giữ bản dự án; Bài 17 đã bị gỡ theo yêu cầu người dùng |
| Gói ghi quy tắc nhãn ảnh "không trộn thuật ngữ Anh"; dự án cho phép thuật ngữ chuẩn (`API`, `SQL`) và biểu thức mã giữ tiếng Anh | Dự án mới hơn | Giữ bản dự án |
| Gói đã sửa "1,5 giờ" thành "cỡ học liệu e-learning cấp buổi, không phải thời lượng lớp học 2 giờ" ở mục Slide; dự án còn ghi "hỗ trợ bài giảng 1,5 giờ" | Chung | Nên áp dụng cách diễn đạt của gói để tránh hiểu nhầm với buổi lớp 2 giờ của KS26 |
| Gói bỏ chi tiết khung video (3 phần, câu mở và câu kết, bộ kiểm `video_script_validator`); dự án có đủ | Dự án mới hơn | Giữ bản dự án |
| Gói đổi `[NOTE]` sang `Lưu ý:`, `Mẹo:`, `Cảnh báo:` và cấm thẻ ngoặc vuông | Chung (dự án đã có) | Không cần làm gì; dự án còn chi tiết hơn (`[NOTE]`, `[TIP]`, `[WARNING]`) |

## 2. quy_chuan_chi_tiet.md

| Khác biệt | Loại | Đề xuất |
|---|---|---|
| Gói ghi số bài tập mặc định 15 cho môn cũ và 6 cho môn KS26, và viết mục 2 theo bộ 6 bài | KS26 | Giữ mục 2 của dự án (15 bài); thêm một dòng "Môn KS26: xem `docs/ks26/KS26_AI_FIRST.md` mục 3.3" |
| Gói ghi lưu ý "1.5-hour là cỡ bộ slide e-learning, không phải thời lượng lớp học" | Chung | Nên thêm câu này vào mục 5 của dự án |
| Gói dùng cách đánh số nguyên tắc cũ (10 nguyên tắc ở tiêu đề mục 0, nhưng liệt kê tới 16); dự án đã sửa thành 15 và khớp danh sách | Dự án mới hơn | Giữ bản dự án |
| Gói đã bỏ ký hiệu emoji "cấm" ở đầu năm dòng chỉ thị (nguyên tắc ảnh, nguyên tắc từ cấm); dự án còn giữ ký hiệu đó, trái quy tắc không emoji | Chung | Nên áp dụng: bỏ ký hiệu emoji ở các dòng đó trong `docs/quy_chuan_chi_tiet.md` (đã nằm trong đề xuất 2) |
| Dự án thay mục 3 bằng "Lab standard" một tệp `lab_guide.md` mỗi buổi (3-6 Lab, Kết quả mong đợi, Rubric 10 điểm); gói còn mô tả Lab và Mini Project ba phần | Dự án mới hơn | Giữ bản dự án |
| Dự án thêm quy ước tên thư mục bài tập `N_<level>_K_<slug>` và Bài 16 không có starter hay lời giải | Dự án mới hơn | Giữ bản dự án |
| Gói còn nhắc luồng tài nguyên đã gỡ ở danh sách loại học liệu và một nguyên tắc riêng | Dự án mới hơn | Không áp dụng (đã gỡ khỏi dự án) |

## 3. TIEU_CHUAN_BAI_DOC.md

| Khác biệt | Loại | Đề xuất |
|---|---|---|
| Gói ghi Mục 5 có thêm khối "Học cùng AI" cho môn KS26 | KS26 | Thêm một câu điều kiện vào dự án, trỏ `docs/ks26/KS26_AI_FIRST.md` mục 1; không đổi cấu trúc mặc định |
| Gói thống nhất vị trí bộ mô phỏng: mặc định mục 2.4, cuối Mục 3 chỉ khi đặc tả ghi rõ | Chung (dự án đã có đoạn tương đương ở mục 2.4) | Không cần làm gì |
| Cấu trúc Mục 4 và Mục 5: gói đã sửa Mục 4 thành "2 mục con" và Mục 5 "tự kiểm tra"; dự án lại là Mục 4 có 3 mục con (kiến thức trọng tâm, bảng quyết định, lỗi thường gặp) và Mục 5 là tài liệu tham khảo kèm câu hỏi ôn tập | Dự án mới hơn | Giữ bản dự án (khớp `reading_generator`) |
| Dự án thêm giới hạn từ từng mục (240/720/520/280/240) và 1.500-2.000 từ; gói ghi cách đo khác (ước lượng thời gian ≤ 15 phút) | Dự án mới hơn / mâu thuẫn | Mâu thuẫn cần người dùng quyết: gói đo bằng thời gian ước lượng (`dem_thoi_luong.py`), dự án đo bằng số từ. Giữ bản dự án cho đến khi người dùng chốt |
| Dự án ghi tiêu đề Section 1 là tiêu đề tổng quát, tối đa 4 đoạn văn ngắn; ảnh Section 1 là ảnh 2D tạo bởi `image_prompt_standard` | Dự án mới hơn | Giữ bản dự án |
| Dự án ghi đúng 3 câu tự kiểm tra, đúng 3 ví dụ; gói ghi 3-4 câu và 2-3 ví dụ | Dự án mới hơn | Giữ bản dự án |
| Dự án ghi danh sách từ cấm ở `core/harness/text_rules.py`, thẻ ngoặc vuông cấm, URL tham khảo phải thật | Dự án mới hơn | Giữ bản dự án |
| Dự án thêm ghi chú nguồn chuẩn cho model là khối `PIPELINE-RULES` của `reading_generator` | Dự án mới hơn | Giữ bản dự án |

## 4. HUONG_DAN_SU_DUNG.md

| Khác biệt | Loại | Đề xuất |
|---|---|---|
| Hai tệp chỉ khác ở các chỗ liệt kê loại tài nguyên: gói còn nhắc luồng tài nguyên đã gỡ ở ba dòng (bảng việc, danh sách loại tài nguyên cấp buổi, mục kiểm tra khớp) | Dự án mới hơn | Giữ bản dự án; không áp dụng |

Không có khác biệt đáng kể nào khác ở tệp này.

## Đề xuất tổng hợp

1. Áp dụng vào `.agents/AGENTS.md` (người dùng duyệt): mục điều kiện KS26 (hai dòng, loại KS26) và cách diễn đạt "1,5 giờ là cỡ học liệu e-learning cấp buổi, không phải thời lượng lớp học" (loại Chung). Nếu sửa, chạy `tests/test_operator_docs_consistency.py`.
2. Áp dụng vào `docs/quy_chuan_chi_tiet.md`: bỏ ký hiệu emoji ở các dòng chỉ thị, cùng câu "1,5 giờ" ở mục 5 và một dòng trỏ KS26 ở mục 2.
3. Áp dụng vào `docs/TIEU_CHUAN_BAI_DOC.md`: một câu điều kiện về khối "Học cùng AI" cho môn KS26.
4. Không đụng `docs/HUONG_DAN_SU_DUNG.md`.
5. Mâu thuẫn cần quyết: cách đo độ dài bài đọc (thời gian ước lượng so với số từ từng mục).
