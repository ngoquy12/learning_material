# Kế hoạch thống nhất skill và agent (nguồn chuẩn duy nhất)

Căn cứ: 5 báo cáo kiểm toán (bài đọc 62 quy tắc, quiz 48, bài tập/lab 48, slide/bài giảng 62, quy tắc xuyên suốt 72) đo trên mã và kết quả thật ngày 2026-10-28. Báo cáo đầy đủ nằm ngoài repo (thư mục tạm của phiên làm việc); tài liệu này giữ kết luận.

## 1. Chẩn đoán

Khoảng cách không đến từ việc model khác nhau mà từ cấu trúc: skill và pipeline là hai bản chuẩn viết riêng.

| Triệu chứng đo được | Ví dụ |
|---|---|
| Prompt của pipeline không mang giới hạn của skill | Ghi chú giảng slide: pipeline 106-270 ký tự, skill/Claude 280-970; quiz session: skill `quizz_session` được nạp rồi bỏ biến (`quiz_engine.py:71`) |
| Validator tồn tại nhưng không ai gọi hoặc kết quả bị bỏ | `quiz_validator` (kết quả bị bỏ ở `quiz_excel.py:15`), `deck_lint.py`, cổng `slide_html`/`slide_pptx` không được pipeline gọi, `practice_validator` |
| Bộ chấm của pipeline chấm cao khi tài nguyên sai | `slide_deck_reviewer` chấm 100/100 cho bộ slide có ảnh lỗi |
| Một quy tắc có nhiều bản khác nhau | Từ cấm: 6 bản trở lên, không bản nào bằng danh sách R14 của skill; "nhé" có trong 32/32 video script của pipeline |
| Prompt dẫn model làm điều skill cấm | `instant_feedback` trỏ "Mục 2.x trong bài đọc": 20/20 câu CTDL, 0/100 câu Claude |
| Mẫu trong prompt bị model sao chép | Đáp án quiz lesson theo đúng mẫu 0,1,2,3,0 trong prompt ở cả 4 bài CTDL |
| Chuẩn tự mâu thuẫn | Khung slide `.lab` viết HOA trong khi quy tắc cấm; dải 350-700 từ của đề bài không bài mẫu Claude nào đạt (737-1276 từ); rubric thực tế 45/20/15/10/10 so với dải skill 30-40 |

## 2. Cơ chế thống nhất

1. **Khối quy tắc của pipeline nằm ngay trong SKILL.md.** Mỗi skill có một khối đánh dấu (`<!-- PIPELINE-RULES:BEGIN -->` ... `END`) chứa các quy tắc dạng lệnh cho model (giới hạn, cấu trúc, từ cấm). Pipeline nạp đúng khối này vào prompt; phần còn lại của skill (quy trình vận hành, kiểm bằng ảnh chụp) chỉ dành cho người. Một tệp, hai đối tượng đọc.
2. **Quy tắc dạng từ vựng dùng một nguồn mã.** `core/harness/text_rules.py` (từ cấm, emoji, thẻ ngoặc vuông, chữ HOA) và `core/code_style.py` (định danh, fence, thụt lề) là nguồn duy nhất. Prompt, validator, cổng và script của skill cùng import từ đó.
3. **Cổng harness là thẩm quyền nghiệm thu duy nhất.** Pipeline gọi đúng cổng đó trong vòng sinh (sinh, kiểm, trả lỗi cụ thể, thử lại tối đa 3 lần, hết lượt thì đánh dấu cần duyệt tay). Xóa các validator và bộ chấm trùng lặp.
4. **Test chống lệch.** Một test đối chiếu hằng số quan trọng của skill (ngân sách từ, số slide, danh sách từ cấm, tên tệp) với mã, và kiểm khối `PIPELINE-RULES` có mặt trong prompt đã render. Sửa một bên mà quên bên kia thì test đỏ.

## 3. Các giai đoạn

### G1. Nền chung và các chỗ lệch có hại nhất (cỡ S, rủi ro thấp)
- Hợp nhất từ cấm về `text_rules.py` theo danh sách R14 của skill; quét bài cũ trước để biết cổng sẽ đỏ ở đâu.
- Quiz: bỏ "Mục N/bài đọc" khỏi `instant_feedback` (prompt và ví dụ), thêm quét cụm viện dẫn và phương án cấm vào cổng quiz; bỏ mẫu đáp án cố định, xáo đáp án có ràng buộc; quiz session nạp chuẩn skill thật vào prompt cùng `code_style_prompt_block`, và hết 3 lần thì không chấp nhận bản vi phạm.
- Slide: đưa giới hạn skill vào `slide_deck_stage1/2.j2`; sau stage 2 gọi `deck_lint` và sinh lại kèm phản hồi; sau khi dựng slides.html gọi cổng `slide_html`; bỏ đường lùi "dashboard làm slide"; thay `slide_deck_reviewer` bằng cổng.
- Bài đọc: cập nhật `skills/reading_generator/SKILL.md` theo chuẩn CTDL (phân bổ 240/720/520/280/240, cấu trúc Mục 4, cho phép cặp code), thêm `code_style_prompt_block` và danh sách từ cấm vào prompt bài đọc, bỏ yêu cầu 2.4 cho môn không code.
- Video: đưa loại lesson vào prompt, đặt trần độ dài, bỏ từ "nhé" khỏi mẫu.

### G2. Bài tập, bài thực hành, cổng còn thiếu (cỡ M)
- Truyền `allowed_scope` thật vào bộ sinh bài tập và chạy quét phạm vi (`code_scope_linter`) trong vòng nghiệm thu; mã nền chung giữa các bài và kiểm lệch chữ ký.
- `homework_reviewer`: giữ `HOP_DONG_CHUNG.md`, `tieu_chi_danh_gia.md` thành tùy chọn, bộ bài ít hơn 15 không bị coi là lỗi; chọn dải số từ và dải rubric theo số đo; hợp nhất tiền tố thư mục.
- Cổng mới cho câu hỏi bài đọc và cho video; thống nhất tên thư mục `Bài đọc` / `Câu hỏi bài đọc` giữa planner và bộ ghi tệp.
- Bài thực hành: theo quyết định ở mục 4.

### G3. Dọn dẹp (cỡ S)
Xóa hoặc nối lại mã chết (`practice_validator`, `StudentClassifier`, `extract_15_*`, `deck_renderer`, `compile_outline_to_html`, các mẫu prompt không được gọi, `visualizer_generator`, `compile_session_html`, chuỗi `technova`). Đánh dấu skill chỉ dành cho người vận hành: `effective_biz_generator`, `obsidian_graph_view`, `lecture_ui_reviewer`; tách `lessons_learned` theo `tech_stack` trước khi nạp. Hợp nhất hai bản `AGENTS.md` (`.agents/` và `goi_ky_nang_hoc_lieu/chuan/`).

### G4. Việc lớn, làm khi có nhu cầu (cỡ L)
Bộ dựng mô phỏng cho slide; gói bài tập cho JS/Node/React; cổng chạy thật mã trong bài đọc và quiz; cổng và chất lượng cho đề thi (hiện không có mẫu để đo).

## 4. Quyết định của người duyệt (2026-10-28)
1. Mô phỏng trong slide: NỚI SKILL. Mô phỏng chỉ bắt buộc khi bài có mã chạy được; bài khái niệm (ví dụ Big-O) dùng bảng chạy từng bước. Không viết bộ dựng mô phỏng trong G1-G3.
2. Bài thực hành: THEO CLAUDE, một `lab_guide.md` cho cả buổi (cổng `lab` hiện có), thay `practical_lab.md` từng lesson. Thuộc G2, cỡ L.
3. Khung `slides_frame.html`: ĐƯỢC SỬA, chỉ bỏ `text-transform: uppercase` của `.lab` (và sửa chú thích còn nhắc môn cũ); không đổi bố cục.
4. Tên thư mục: CÓ DẤU (`Bài đọc`, `Câu hỏi bài đọc`). Sửa planner/spec_init; đọc được cả tên cũ không dấu.

## 5. Ghi chú
- Một số mẫu "Claude" (git_ai_driven, js_ai_driven) có trước skill hiện tại, nên độ lệch đo trên chúng có thể phản ánh bản skill cũ; bằng chứng đáng tin hơn là nodejs, reactjs, js_advanced.
- Chưa chạy học liệu mới cho đến khi G1 xong.
