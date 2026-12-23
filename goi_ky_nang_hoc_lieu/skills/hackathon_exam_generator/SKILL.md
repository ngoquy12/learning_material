---
name: hackathon_exam_generator
description: Ra đề Hackathon và thi cuối môn (tự luận thực hành + trắc nghiệm) theo chuẩn Rikkei đã chốt ở IT108, kèm phần điều chỉnh cho môn KS26 theo hồ sơ nhóm môn (đề lập trình có starter-kit, bộ chấm tự động, ngân hàng trắc nghiệm xuất template LMS). Dùng thay `exam_generator` cho mọi môn KS26.
---

# Ra đề Hackathon và thi cuối môn – bản trong gói KS26

Skill gồm hai phần. **Phần A** là nguyên văn skill `rikkei-hackathon-exam` (chuẩn đã chốt ở IT108 Hackathon 01-02 và AG202): quy trình làm việc với người dùng, độ khó, template docx, thang điểm, bộ đề tương đương, checklist, trắc nghiệm. **Phần B** bổ sung những gì phụ thuộc nhóm môn KS26, rút ra khi làm IT-301 Session 12 (2026-11-06). Khi hai phần khác nhau, Phần B thắng trong phạm vi môn KS26 nhưng không bỏ yêu cầu bắt buộc nào của Phần A.

Công cụ đi kèm (chạy bằng Python 3.10 trở lên, cần `openpyxl`; xuất PDF cần LibreOffice `soffice`, xem trang cần `pdftoppm` và Pillow):

| Tệp | Việc |
|---|---|
| `scripts/tao_de_docx.py` | Dựng đề và đáp án .docx theo khuôn Rikkei (header logo, A4, Times New Roman, khung mã Consolas nền F2F2F2, bảng tiêu đề nền 8EAADB) từ một tệp nguồn văn bản đơn giản; `--pdf` xuất PDF đúng nét chữ |
| `assets/mau_trong.docx` | Khuôn trống lấy từ đề IT108 Hackathon 02 đã chốt (giữ header logo, khổ giấy, lề, font nhúng) |
| `scripts/kiem_trac_nghiem.py` | Ghép JSON câu hỏi, xếp vị trí đáp án (chia đều, không quá 2 câu liền cùng vị trí), kiểm các luật của Phần A mục 8, xuất xlsx sheet "Trắc nghiệm" và bản .md để duyệt; `check` kiểm một file có sẵn (kể cả ô công thức, ô lỗi) |
| `scripts/xem_trang.py` | Ghép các trang PDF thành một ảnh để xem nhanh bố cục |
| `reference/IT301_De01/` | Ví dụ đã làm cho môn lập trình Python: nguồn đề, nguồn đáp án, khung bai_lam.md, bộ chấm tự động, brief soạn trắc nghiệm cho người soạn song song |

## Phần A. Chuẩn chung (nguyên văn skill `rikkei-hackathon-exam`, chuẩn IT108 và AG202)

Chuẩn rút ra từ **Nhập môn CNTT IT108-K26** (Hackathon 01, thực hành máy) và **Agile Scrum AG202** (thi cuối môn, tự luận viết trên phiếu). Áp dụng cho môn mới: giữ nguyên nguyên tắc chung, thay phần kiến thức theo chương trình của môn đó.

### 0. Quy trình làm việc với người dùng

1. Đọc bài đọc các session trên LMS và **đối chiếu chương trình môn** (danh sách Session/Lesson người dùng gửi) trước khi ra hoặc đánh giá đề. Bài đọc là HTML trên S3 (`https://rikkeiedu-storage.s3.ap-southeast-2.amazonaws.com/reading-html/...`); MCP LMS chỉ trả placeholder nên đọc bằng browser. Chỉ **đọc** trên LMS, không sửa/lưu. Người dùng tự đăng nhập; không nhập mật khẩu, không dùng lại token bị lộ trong chat.
2. Ra **đề mẫu** trước → người dùng duyệt nhiều vòng → chốt → mới sinh bộ đề.
3. Đánh giá đề theo góc nhìn sinh viên yếu: đọc đủ đề + phiếu/bai_lam + đáp án (thiếu file nào thì nói rõ và xin file). Nêu: lỗi phải sửa, nên sửa, độ khó/thời lượng, phủ kiến thức. Nhận feedback sinh viên, đưa giải pháp rồi chốt từng phần (hỏi lựa chọn khi có nhiều hướng). Sửa xong thì đánh giá lại toàn bộ.
4. Bộ đề: sinh **từng đề một**, kiểm tra đủ checklist (mục 7) rồi mới sang đề tiếp theo.
5. File giao lên máy người dùng trong thư mục môn trên Desktop (VD `/Users/cuongtran/Desktop/ĐỀ MẪU_IT101/`) khi thư mục đó được kết nối, đặt tên rõ ràng; file đáp án chấm ghi “(KHÔNG phát cho SV)”.
6. Khi người dùng đã xoá file nào thì không tự tạo lại.

### 1. Đối tượng sinh viên và độ khó

- Hệ xét tuyển (không thi đầu vào) → đầu vào yếu. IT108 là môn đầu tiên của khoá học.
- Mục tiêu: sinh viên yếu–trung bình **đạt ≥ 50/100**, kể cả khi bỏ dở 1–2 mục cuối vì hết giờ (ước lượng điểm sinh viên yếu từng mục để kiểm chứng); có **câu phân hoá** cho khá–giỏi (tổng hợp, lập luận, không cho sẵn lời giải); khá–giỏi khoảng 80–95.
- **Thời lượng:** ước lượng số phút từng mục (cả đọc đề và nộp bài) để vừa thời gian thi, còn dư ~10%. Quá tải thì giảm số lượng (VD 4 story → 3, 2 dấu hiệu → 1, bỏ cột phụ) và cân lại thang điểm, không cắt mất mảng kiến thức. **Không ghi gợi ý thời gian trong đề** — sinh viên tự phân bổ.
- **Chỉ ra đề trong phạm vi đã học.** Không dùng kiến thức chưa dạy. Ở IT108 đã loại: biến (`$log`, `$report`), ký tự đại diện `*`, các bước không có sản phẩm nghiệm thu (bật hiển thị đuôi file/file ẩn → ghi “hỗ trợ, không tính điểm”).
- Môn có CLI: hỗ trợ **cả Windows và macOS** cho mọi yêu cầu (PowerShell + Terminal song song).
- Không đưa sẵn toàn bộ lệnh/lời giải: lệnh dễ để sinh viên tự nhớ; phụ lục chỉ là bảng cú pháp minh hoạ. `[ ]` trong bảng cú pháp = tuỳ chọn.
- Câu chữ ngắn, một ý một dòng, **mỗi yêu cầu chỉ có một cách hiểu** (VD “3 Task thuộc 3 nhóm khác nhau” thay vì “mỗi Task thuộc một nhóm”). Tránh thuật ngữ lạ/gây khựng (VD “âm tính” → “kịch bản lỗi (ngoại lệ)”). Mục cần tự suy nghĩ thì nêu **mục đích + tên file**, không đưa lời giải.
- Không dùng chữ “giữa môn”, “nâng cao” trong đề và bai_lam.md. Tiêu đề Hackathon: “HACKATHON 0x”.

### 2. Nội dung và logic

- Một **bối cảnh xuyên suốt** (công ty/dự án giả định). Dữ liệu giữa các mục phải khớp (VD velocity Sprint 2 = cam kết trong Burndown Sprint 2; story B3 ở 3.7 = US-06 ở 3.4 = story phân rã ở 3.8; lộ trình Release/Sprint khớp các tình huống).
- **Quy tắc nghiệp vụ không mâu thuẫn đáp án** (VD “chỉ xem phiếu hợp lệ” vs kịch bản mở phiếu đã huỷ → sửa quy tắc).
- Đáp án **không giả định ngoài dữ liệu đề** (VD không nói “story 13 SP” khi đề chỉ cho 13 SP còn lại).
- Đúng bản chất lý thuyết chuẩn (VD Scrum Guide: Sprint Review ở cuối Sprint nên không có “Sprint đang chạy”; DoD là chuẩn chất lượng chung, không lẫn với AC).
- Tính lại mọi phép tính và đối chiếu biểu đồ với bảng số.
- **Đối chiếu chương trình:** lập bảng Session/Lesson → mục đề. Mục tiêu phủ các kỹ năng thực hành; kiến thức thuần lý thuyết (lịch sử, nguyên tắc, quy trình, công cụ) chuyển sang trắc nghiệm. Có thể lồng ghép nhẹ vào tình huống (VD hỏi giá trị Agile Manifesto trong tình huống Review; Daily Scrum trong hành động khắc phục Burndown).

### 3. Template đề (.docx)

Dùng file đề đã chốt làm mẫu (sửa XML, không dựng lại từ đầu).
- Khổ A4 (11909×16834 twip), lề 2,54 cm bốn phía.
- Font **Times New Roman**, chữ đen `000000`. Nội dung 13pt; tiêu đề lớn 18pt; tiêu đề mục 14pt; bảng/ghi chú 11pt. Code/lệnh: **Consolas**, nền xám `F2F2F2`. Hàng tiêu đề bảng nền xanh `8EAADB`. Logo Rikkei ở header.
- Đầu đề: ĐÁNH GIÁ CHẤT LƯỢNG KỸ NĂNG / TÊN MÔN / HACKATHON 0x (hoặc KIỂM TRA KẾT THÚC MÔN <mã>) / [Đề bài số N] / THỜI GIAN: 90 phút / dãy `*`.
- Yêu cầu chung: làm cá nhân, hệ điều hành/công cụ dùng được, được dùng Phụ lục 1 (nếu có), không AI/không sao chép; repo GitHub cá nhân `[Tên Lớp]_<Mon>_<KyThi>` kèm ví dụ; cách nộp (đẩy lên repo, nộp link Portal); quy định file bí mật (.env) không mở, không upload (nếu có).
- Bố cục IT108: 1. Bối cảnh – 2. Mục tiêu – 3. Tài liệu (cây starter-kit, mô tả dữ liệu, khung script có chỗ `HOAN_THIEN`) – 4. Yêu cầu nghiệp vụ (4.1…4.n) – 5. Thang điểm chi tiết – Lưu ý AI/sao chép – PHỤ LỤC.
- Bố cục AG202 (không có tài nguyên): 1. Bối cảnh (+ quy tắc nghiệp vụ, lộ trình) – 2. Mục tiêu – 3. Yêu cầu nghiệp vụ 3.1…3.n – 4. Thang điểm – Lưu ý.
- Phụ lục 1: bảng lệnh Công dụng | Windows | macOS (ví dụ chỉ minh hoạ cú pháp). Phụ lục 2: xử lý lỗi môi trường viết **từng bước** (Bước 1, Bước 2, cảnh báo không gõ chung một dòng).
- Phần khó/khác mạch (IT108: Excel) đặt **cuối cùng**.
- **Mã đề thống nhất một định dạng** ở đề, phiếu/bai_lam, đáp án (VD `01`).
- Kỹ thuật sửa docx: regex `<w:t(?: [^>]*)?>` (tránh khớp `<w:top`); thay chuỗi qua nhiều run giữ định dạng; chuỗi thay thế dùng lambda (tránh `\a`→BEL); xoá hàng bảng theo `<w:tr>`; xoá cột thì bỏ `<w:tc>` cuối mỗi hàng, gộp `gridCol` và `tcW` vào cột liền trước; validate với `--original`; render PDF bằng soffice rồi xem ảnh từng trang (LibreOffice có thể hiển thị nghiêng/ngắt trang khác Word do thay font — không kết luận ngắt trang từ bản render).

### 4. Thang điểm và đáp án

- Tổng 100; bảng STT | Nghiệp vụ | Mô tả chi tiết | Điểm. Chia điểm nhỏ theo từng ý kiểm chứng được; ghi rõ trường hợp chấp nhận (VD đuôi `.PNG`/`.png` đều đúng). **Cộng kiểm từng dòng** (tổng ý = điểm dòng) và tổng 100 bằng script.
- Nguyên tắc chấm ghi trong đề: ý ≥ 1 điểm chấm 3 mức (đạt đủ / 50% / không đạt); ý 0,5 điểm đạt hoặc không; chấm theo lời giải của sinh viên (sai đầu vào nhưng làm đúng tiếp vẫn được điểm phần sau); lỗi đã trừ không trừ lặp.
- Đáp án riêng “ĐÁP ÁN THAM KHẢO VÀ HƯỚNG DẪN CHẤM” (dành cho giảng viên, không phát cho sinh viên): câu mẫu + “trừ điểm khi…” + phương án thay thế chấp nhận. **Đáp án phải khớp thang điểm** để hai giảng viên ra cùng điểm (VD chọn sai ưu tiên nhưng không vượt cam kết → 2/3, không phải 1,5). Ý dễ tranh cãi thì ghi “trừ khi có lý do thuyết phục” và ví dụ khi nào vẫn đạt.
- Mỗi ý phải chấm được từ sản phẩm nộp (repo, bai_lam.md, phiếu, file).

### 5. Tài nguyên đi kèm

**Môn thực hành máy (IT108):**
- `starter-kit.zip` → `starter-kit/bai_lam.md` + thư mục dự án tên lộn xộn (có dấu cách, chữ hoa, FINAL) chứa đủ file đề cần; file ẩn `.env` dữ liệu giả. Tên file/dữ liệu/log viết **không dấu**.
- `bai_lam.md`: tiêu đề `# BÀI LÀM – HACKATHON 0x`; dòng `- **Mã đề:** NN`, Họ tên, Lớp, Link repository, Hệ điều hành; mỗi mục **đánh số trùng mục đề** (`## 4.x.`) với khối ```shell cho lệnh và ```text cho kết quả; mục chấm trực tiếp trên file thì ghi chú, không bắt dán. Kiểm tra code block mở/đóng đúng (lỗi từng gặp).
- Log: 20 dòng `YYYY-MM-DD HH:MM:SS [LEVEL] nội dung`, 5–7 ERROR, 3–4 WARNING, 2 dòng đầu INFO; nội dung không chứa chữ error/warning để **đếm phân biệt hoa thường = không phân biệt** (Select-String mặc định không phân biệt, grep có).
- Excel: sheet danh mục 7 dòng, sheet giao dịch 15 dòng; cột kết quả để trống; không khoảng trắng thừa, mã hợp lệ; ngưỡng lọc `>=` cho 7–9 dòng và **đúng 1 dòng bằng ngưỡng**; tính thử VLOOKUP bằng LibreOffice.

**Môn tự luận viết (AG202):**
- Phiếu trả lời `.docx` (VD `final_agile.docx`): đầu phiếu như đề (PHIẾU TRẢ LỜI), bảng Họ tên/Mã SV/Lớp/Mã đề, mỗi mục là bảng đánh số **khớp mục đề**, số hàng đúng số lượng yêu cầu (giảm yêu cầu thì xoá hàng/cột tương ứng). Nộp qua repo cá nhân nên giữ tên file cố định được.

**Bộ phát hành (zip):**
```
<MaMon>_De0N/
├── 1. Phat cho sinh vien/   (đề .docx + starter-kit.zip)
└── 2. Giang vien - KHONG phat cho SV/   (đáp án)
```
Tên file/thư mục không dấu. Kiểm tra file trong zip giống hệt bản đã chốt.

### 6. Bộ nhiều đề tương đương

- IT108: 12 đề (10 chính thức + 2 dự phòng, mã 01–12), mỗi đề **một chủ đề kinh doanh khác nhau** nhưng **cùng thao tác, cùng thang điểm, cùng số mục**. Chỉ đổi: tên thư mục/file, dữ liệu, tên sheet/cột, ngưỡng, thông điệp log, màu logo.
- Sinh tự động từ file chủ đề (themes) + generator thay chuỗi trên đề mẫu.
- Kèm file Excel **đáp án chấm** cho cả bộ (cây thư mục kỳ vọng, số dòng ERROR, 2 dòng lỗi đầu, nội dung tong_hop, số dòng lọc, tổng tiền…).

### 7. Checklist kiểm tra mỗi đề (chạy xong mới sang đề sau)

1. docx hợp lệ; số lần thay chuỗi khớp đề mẫu; không còn tên của đề mẫu/đề khác.
2. Cây thư mục trong đề == nội dung zip; tên snake_case không trùng thư mục bắt buộc (môn thực hành). Bảng phiếu == mục đề (môn viết).
3. Dữ liệu đạt các ràng buộc ở mục 5; số liệu giữa các mục khớp nhau (mục 2).
4. **Mô phỏng toàn bộ lời giải** (lệnh macOS trên bản giải nén / tính lại bằng script) → kết quả đúng đáp án.
5. Thang điểm cộng từng dòng và tổng 100; đáp án khớp thang điểm.
6. Render PDF, xem trang: mục trong đề trùng mục trong bai_lam.md/phiếu, chữ không tràn (logo tự co cỡ chữ).
7. Mã đề đúng và thống nhất.

### 8. Trắc nghiệm

File theo template import của LMS, sheet **“Trắc nghiệm”**, cột: `STT | Content | Image Url | Audio Url | Tag | Explanation | Difficulty | Option 1..5 | Correct Answer`.
- Difficulty: `EASY` / `MEDIUM` / `HARD`. Correct Answer: số thứ tự Option đúng (đếm từ 1), lưu dạng chuỗi. Tag: một giá trị chung cho cả môn (IT108: `IT108-NhapMon`).
- Quy mô: ~200 câu, phủ mọi chủ đề của các session, mỗi chủ đề 10–20 câu, chủ đề nào cũng đủ 3 mức. Đặc biệt phủ phần lý thuyết không đưa được vào đề tự luận.
- **Nội dung:** hỏi kiến thức/kỹ năng **xoay quanh chủ đề** của bài đọc, gắn với việc sinh viên làm trong phần tự luận; **không** hỏi chi tiết riêng của bài đọc. Cấm cụm: “theo bài”, “bài đọc”, “trong bài”, “được nêu”, “nhắc tới/đến”, “đề cập”, “case study” (cả trong giải thích).
- Chính xác kỹ thuật (phím tắt ghi rõ “trên Windows”; chỉ đúng một đáp án — VD `-Confirm` vẫn xoá nếu bấm Yes ⇒ không làm nhiễu), dễ đọc, câu hỏi kết thúc bằng `?` hoặc `:`.
- 4 phương án; đáp án đúng **không dài nhất** và không dài hơn 1,6× trung bình nhiễu; không lộ nguyên văn trong câu hỏi; không trùng phương án; **không** có “tất cả đều đúng/sai”, “cả A và B”, “không đáp án nào”.
- Vị trí đáp án chia đều, **không quá 2 câu liên tiếp cùng vị trí**.
- Kiểm tra từng câu ngay khi sinh; sau khi ghi file thì đọc lại đối chiếu Correct Answer; cho **một agent độc lập** rà soát toàn bộ rồi sửa.
- Ghi chú các cặp câu gần trùng để không xếp chung một đề.
- **Lỗi import đã gặp:** ô bắt đầu bằng `=`, `#`, `-`, `@` bị openpyxl đổi thành công thức/ô lỗi khi load-save ⇒ LMS báo “At least one Option is required”/“missing Option 2”. Luôn đặt `cell.data_type='s'` cho mọi ô văn bản sau mỗi lần lưu, rồi kiểm tra XML không còn `<f>` hay `t="e"`. Dặn người dùng import thẳng file, không mở Excel rồi Lưu lại.

### 9. Tham chiếu đề đã chốt

**IT108 (Hackathon 01, thực hành máy, 90'):** bối cảnh dự án website quán cà phê lộn xộn.
4.1 GUI tổ chức thư mục (15) · 4.2 CLI cơ bản: pwd, ls có file ẩn, mv, cp, rm .tmp, cd tương đối (20) · 4.3 Lọc log ERROR → daily_report.txt (10) · 4.4 README.md: H1, đậm/nghiêng, bảng, code block, task list, blockquote (15) · 4.5 Hoàn thiện script `auto_report.ps1/.sh` có khung `HOAN_THIEN` (10) · 4.6 Đếm lỗi bằng pipeline (5) · 4.7 Báo cáo tổng hợp `>`/`>>` – câu phân hoá (5) · 4.8 Excel VLOOKUP FALSE + `$`, thành tiền, AutoFilter `>=` (15) · Nộp bài GitHub, không upload .env (5).
Chủ đề kiến thức 12 session: tổng quan CNTT, DIKW, phần cứng, đơn vị lưu trữ, hệ điều hành, đường dẫn, đặt tên file, đuôi file/file ẩn, lệnh terminal, lỗi/quyền, đọc–lọc–pipe, chuyển hướng & script, Markdown, Word/PowerPoint, Excel.

**AG202 (thi cuối môn Agile Scrum, tự luận viết, 90'):** bối cảnh FastMove (logistics), phiếu `final_agile.docx`.
3.1 Product Backlog 3 story, Epic→Feature→US (12) · 3.2 INVEST 2 tiêu chí + tách 2 story (10) · 3.3 MoSCoW (4) · 3.4 Gherkin: thành công + 1 kịch bản lỗi chọn 1 (10) · 3.5 AC vs DoD (6) · 3.6 Story Point Fibonacci (6) · 3.7 Velocity, capacity, chọn story, Sprint Goal (10) · 3.8 Task Breakdown 3 task/3 nhóm (7) · 3.9 Burndown: ngày 4, 1 dấu hiệu, hành động Daily Scrum/Planning (10) · 3.10 Sprint Review 4 vai trò + PO xử lý đề nghị + giá trị Agile Manifesto (10) · 3.11 Retro 4Ls/SSC + hành động đo được (10) · Nộp bài (5).
Lý thuyết để dành cho trắc nghiệm: Waterfall, 12 nguyên tắc, quan hệ Agile–Scrum, Backlog Refinement, Planning Poker, quy trình Retro, Trello.

## Phần B. Điều chỉnh cho môn KS26

### B1. Chọn dạng đề theo hồ sơ nhóm môn

Đọc dòng `ho_so:` trong đặc tả môn (`docs/ks26/ho_so_mon/`), rồi chọn dạng đề:

| Hồ sơ | Dạng đề thực hành | Sản phẩm sinh viên nộp | Chấm |
|---|---|---|---|
| `thuat_toan_python` | Lập trình trên starter-kit Python (mục B2-B5) | repo gồm `bai_lam.md` + thư mục mã | Bộ chấm tự động cho phần mã + chấm tay phần phân tích |
| `ha_tang_devops` | Thực hành máy như IT108 (thư mục, lệnh, script, file cấu hình) | repo + `bai_lam.md` | Chấm tay theo đáp án, kiểm bằng mô phỏng lời giải |
| `toan_du_lieu`, `ung_dung_ai_llm` | Bản nháp: chọn dạng gần nhất (lập trình có starter-kit hoặc tự luận viết như AG202), làm đề mẫu, người duyệt chốt rồi ghi luật vào hồ sơ | | |

Môn KS26 Hackathon ở mức **AI-0**: không dùng AI khi làm bài. Kỹ năng phản biện mã AI vẫn được kiểm tra, nhưng bằng cách đọc một đoạn "mã do AI sinh" có sẵn trong starter-kit, không phải gọi AI.

### B2. Bố cục đề thực hành lập trình (hồ sơ `thuat_toan_python`)

Giữ đầu đề và phần Yêu cầu chung của Phần A mục 3; tiêu đề môn viết đầy đủ (VD "CẤU TRÚC DỮ LIỆU VÀ GIẢI THUẬT"), repo `[Tên Lớp]_<MaMonVietTat>_Hackathon0x` (VD `HN-KS26-CNTT1_CTDL-GT_Hackathon01`). Không có file `.env`.

1. Bối cảnh: một doanh nghiệp giả định, mỗi đề một doanh nghiệp khác (đề 01 IT-301: nhà sách trực tuyến BookNest). Không dùng bối cảnh e-learning của môn (Rikkei Learn) để đề không trùng bài đã học.
2. Mục tiêu: liệt kê các khối kiến thức Session 01 đến buổi trước Hackathon.
3. Tài liệu: 3.1 cây starter-kit (mỗi file ghi mục dùng nó); 3.2 quy ước chung (chỉ viết tại `# HOAN_THIEN` và trong hàm cần sửa lỗi có đánh dấu `# SUA_LOI`, được thêm hàm phụ, không đổi tên file/lớp/hàm/thuộc tính, mô tả dạng dữ liệu, cách chạy `tu_kiem_tra.py`, không dùng thư viện ngoài). Quy ước này phải khớp mọi mục yêu cầu sửa mã.
4. Yêu cầu nghiệp vụ 4.1 … 4.n, mục cuối là Nộp bài. Câu trả lời chữ ghi vào `bai_lam.md`; phần mã chấm trực tiếp trên file.
5. Thang điểm chi tiết (bảng 4 cột như Phần A), sau đó là câu nguyên tắc chấm và lưu ý không dùng AI.
6. Phụ lục 1: bảng lệnh chạy Python, pytest, `-k`, Python tương tác cho Windows và macOS, kèm ví dụ chạy thử một hàm và cách đọc kết quả pytest. Phụ lục 2: lỗi môi trường từng bước ("python is not recognized" → `py`; "No module named pytest" → `python -m pip install pytest`; "No module named <module>" → `cd` vào đúng thư mục).

Không đưa vào phụ lục bảng độ phức tạp của thao tác list hay cú pháp đáp án: phụ lục chỉ là lệnh chạy.

### B3. Phân bổ mục đề (mẫu đã chốt cho môn thuật toán, 90 phút)

| Loại mục | Ví dụ IT-301 đề 01 | Điểm | Cách chấm |
|---|---|---|---|
| Phân tích độ phức tạp 3 hàm cho sẵn (Big-O + một câu lý do) | `tim_don` O(n), hai vòng lồng O(n²), vòng `pop(0)` O(n²) | 15 | Tay |
| Hoàn thiện một cấu trúc đúng API đã học | `LinkedQueue` (enqueue, dequeue, size, biên rỗng, `tail = None`) | 22 | Tự động |
| Ứng dụng cấu trúc vào nghiệp vụ, có một phương thức cho sẵn làm mẫu | Giỏ hàng có Hoàn tác bằng `ArrayStack` | 13 | Tự động |
| Đệ quy: viết một hàm + tìm và sửa một hàm lỗi trường hợp cơ sở | `tong_tien`, `la_doi_xung` lỗi với độ dài chẵn | 15 | Tự động + tay (mã gây lỗi, tên lỗi, nguyên nhân) |
| Viết test biên bằng pytest cho cấu trúc ở mục 2 | 3 test, mỗi test phải bắt một bản cài lỗi | 12 | Bản đột biến + tay (dán kết quả) |
| Phản biện mã "do AI sinh" (câu phân hoá, đặt cuối) | Xoá phần tử khi đang duyệt: tìm đầu vào làm sai, giải thích, viết bản O(n), so độ phức tạp | 18 | Tự động (bản sửa) + tay |
| Nộp bài | repo, đủ file, không `__pycache__`, `bai_lam.md` đủ mục | 5 | Tay |

- Tỉ lệ chấm tự động khoảng 60%: hai giảng viên ra cùng điểm, chấm nhanh cho cả lớp.
- Mỗi yêu cầu nêu hành vi kiểm chứng được (giá trị trả về, ngoại lệ và thông báo, trạng thái thuộc tính), dùng đúng API và thông báo lỗi của đặc tả môn.
- Chỉ dùng kỹ năng đã luyện ở buổi thực hành. Kiểm phạm vi cấm của đặc tả: IT-301 không cho đệ quy trên cấu trúc lồng nhau, `pytest.raises` (test ngoại lệ viết bằng try/except), dict/set làm công cụ tra cứu nhanh.
- Ước lượng thời gian từng mục cho cả sinh viên khá và sinh viên yếu (gồm đọc đề). Sinh viên khá xong trong khoảng 70% thời gian; sinh viên yếu được phép không kịp mục cuối nhưng vẫn đạt từ 50 điểm với các mục trước. Phần dễ của mục cuối (VD viết bản sửa) cho phép làm trước. Kiểm chứng bằng một bài làm mô phỏng sinh viên yếu chạy qua bộ chấm (B5), ghi bảng ước lượng vào cuối đáp án.
- Yêu cầu nêu đủ mọi trường hợp bộ chấm kiểm (VD "kể cả chuỗi rỗng", "trường hợp xấu nhất", "giữ cách làm đệ quy"), liệt kê đủ thao tác bị cấm khi đòi O(n) (`remove`, `insert`, `index`, `pop(i)`, `del`, nối list bằng `+`, `in` trên list). Gợi ý hướng thử khi tìm lỗi phải đủ cụ thể để sinh viên yếu tìm ra (VD "mã đối xứng có độ dài chẵn").

### B4. Starter-kit cho đề lập trình

```
starter-kit/
├── bai_lam.md          tiêu đề "# BÀI LÀM – HACKATHON 0x", mã đề, họ tên, lớp, link repo, hệ điều hành, phiên bản Python
└── <ten_du_an>/        snake_case không dấu
    ├── <file theo từng mục>.py   khung có "# HOAN_THIEN" + "pass", docstring nêu yêu cầu và ví dụ
    ├── test_<...>.py             khung 3 hàm test có tên cho sẵn
    ├── ai_<...>.py               mã "do AI sinh" (không sửa) + hàm bản sửa để trống
    └── tu_kiem_tra.py            tự kiểm tra bằng assert, không cần pytest
```

- `tu_kiem_tra.py` chỉ kiểm trường hợp cơ bản của mỗi mục, in ĐẠT/CHƯA ĐẠT, ghi rõ "đạt hết chưa chắc đủ điểm". Không kiểm các trường hợp biên đang được chấm (nếu không, sinh viên chép vào mục viết test) và không làm lộ lỗi của hàm cần tìm lỗi.
- Hàm lỗi cần tìm phải chạy đúng với ví dụ hiển nhiên (VD `la_doi_xung("BOB")`) và lỗi với một nhóm đầu vào mà đề gợi hướng thử (độ dài chẵn).
- `bai_lam.md` chỉ chứa phần chấm tay: bảng phân tích, khối ```text cho kết quả chạy, khối ```python cho đầu vào thử; mục chấm trên file thì ghi chú "Chấm trực tiếp trên file …" kèm checklist tự đánh dấu. Đánh số trùng mục đề; đếm số dấu ``` chẵn.
- Không đóng `__pycache__`, `.pytest_cache` vào zip.

### B5. Bộ chấm tự động (giao trong thư mục giảng viên)

- Một file `cham_tu_dong.py`, chạy `python cham_tu_dong.py <thu_muc_ma_cua_sinh_vien>`; in từng ý: mục, điểm đạt/điểm tối đa, OK/HALF/FAIL, lý do; cuối cùng là tổng phần tự động và danh sách ý chấm tay.
- Mỗi kiểm tra chạy trong tiến trình riêng (`python -I`), giới hạn 10 giây: mã lặp vô hạn hay lỗi không làm hỏng các ý khác.
- Ba mức theo nguyên tắc chấm: OK = đủ điểm, HALF = 50% (VD đúng loại ngoại lệ nhưng sai thông báo), FAIL = 0.
- Chạy tiến trình con bằng `python -X utf8 -B` và đọc kết quả với `errors="replace"`: trên Windows pipe dùng bảng mã ANSI, traceback có tiếng Việt làm cả bộ chấm dừng nếu đọc UTF-8 chặt; `-B` để không ghi `__pycache__` vào bài sinh viên. So thông báo lỗi tiếng Việt sau `unicodedata.normalize('NFC', ...)` (bộ gõ Unicode tổ hợp).
- Mỗi ý kiểm riêng một hành vi, không dựa vào ý khác đã đúng (VD kiểm "lịch sử rỗng trả None" không gọi hoàn tác thêm trước đó) để không trừ lặp. Dữ liệu kiểm có trường hợp trùng giá trị (giỏ có hai mã giống nhau) để bắt cách làm đúng tình cờ.
- Yêu cầu O(1)/O(n) kiểm thêm bằng AST: thấy vòng lặp trong thao tác đòi O(1) thì hạ ý đó về HALF; thao tác chậm trong vòng lặp (`remove`, `insert`, `index`, `pop(i)` khác `pop()`/`pop(-1)`, `del`, `x = x + [..]`, `in` trên list) thì không đạt ý O(n). Cách làm hợp lệ về kết quả nhưng trái yêu cầu (try/except che lỗi, viết lại không đệ quy) in dòng "CẦN XEM TAY".
- Kiểm tra tránh chấm lọt: khung trống (`pass`) phải được 0 điểm mọi ý; ý kiểm tra "trả None khi rỗng" phải đi kèm một thao tác thật trước đó; ý chấm bằng đọc cây cú pháp (AST: "không vòng lặp", "O(1)", "không gọi remove") chỉ cho điểm khi ý tính đúng tương ứng đã đạt.
- Mục viết test: chạy từng hàm test của sinh viên theo node id (`test_x.py::ten_test`, không dùng `-k` vì khớp chuỗi con) trên bản cài đúng và trên một bản đột biến riêng cho test đó. Xanh trên bản đúng và đỏ trên bản lỗi = OK; xanh cả hai = HALF; đỏ trên bản đúng hoặc không có `assert` = FAIL. Kiểm `importlib.util.find_spec("pytest")` trước, thiếu thì báo và bỏ qua mục này.
- Cổng kiểm chứng trước khi giao: lời giải mẫu = điểm tối đa phần tự động; khung = 0; bài mô phỏng sinh viên yếu cho điểm hợp lý; chạy lời giải trên Python 3.10 (máy phòng lab) và bản mới nhất; người thẩm định độc lập viết 15-20 bài biến thể (cách cài đúng khác, lỗi hay gặp, lỗi O(n) ẩn) để tìm chỗ chấm oan, chấm lọt. Khi thiếu pytest, tổng in rõ phần chưa chấm.

### B6. Ngân hàng trắc nghiệm

- Theo Phần A mục 8: khoảng 200 câu, ~20 chủ đề × 10 câu (4 EASY, 4 MEDIUM, 2 HARD), Tag một giá trị cho cả môn (VD `IT301-CTDLGT`).
- Nguồn soạn là JSON (`topic`, `difficulty`, `content`, `correct`, `wrong`[3], `explanation`); người soạn không xếp vị trí đáp án, `kiem_trac_nghiem.py build` xếp và xuất. Sau mỗi lần sửa chạy lại `build` rồi `check`.
- Hồ sơ `thuat_toan_python`: không hỏi số phụ thuộc phiên bản hoặc máy (`sys.getsizeof`, độ sâu chính xác khi RecursionError, số mili giây `timeit`, nguyên văn thông báo lỗi); mọi câu "in ra gì" chạy thật trước khi ghi.
- Hai người soạn song song theo một brief chung (quy tắc, API, phạm vi cấm, danh sách chủ đề), một người thẩm định độc lập rà toàn bộ và lập danh sách cặp câu gần trùng (ghi vào `ghi_chu_cau_gan_trung.md`).

### B7. Dựng file và thư mục giao

1. Viết nguồn đề và đáp án theo cú pháp ở đầu `scripts/tao_de_docx.py` (ví dụ đầy đủ: `reference/IT301_De01/de_thi_01.txt`, `dap_an_01.txt`).
2. `python scripts/tao_de_docx.py de_thi_01.txt De_thi_01_<Ma>_Hackathon0x.docx --pdf` (mặc định dùng `assets/mau_trong.docx`).
3. `python scripts/xem_trang.py <file>.pdf xem.png` rồi xem ảnh: chữ không tràn, bảng thang điểm đủ, mục đề trùng mục `bai_lam.md`.
4. Thư mục trong học liệu:

```
Session NN - Hackathon 0x/
├── <Ma>_Hackathon0x_De01_MAU/
│   ├── 1. Phat cho sinh vien/            De_thi_01_<Ma>_Hackathon0x.docx, .pdf, starter-kit.zip
│   └── 2. Giang vien - KHONG phat cho SV/ Dap_an_De01_... (KHONG phat cho SV).docx, .pdf, cham_tu_dong/, loi_giai/
├── <Ma>_Hackathon0x_De01_MAU.zip
├── Trac nghiem/                          Trac_nghiem_Hackathon0x_<Ma> (N cau).xlsx, .md, ghi_chu_cau_gan_trung.md
└── Nguon de/                             de_thi_01.txt, dap_an_01.txt (để sinh bộ đề và sửa lại)
```

5. Đề mẫu được duyệt rồi mới sinh bộ 12 đề (Phần A mục 6): giữ nguyên thao tác, API, số mục và thang điểm; mỗi đề đổi doanh nghiệp, tên dự án, tên hàm nghiệp vụ, dữ liệu ví dụ, mã gây lỗi trong hàm cần sửa, đoạn "mã do AI sinh" (cùng loại lỗi, khác ngữ cảnh). Bộ chấm dùng chung, tham số hoá tên module, tên hàm theo từng đề; mỗi đề chạy lại đủ cổng B5.

### B8. Kinh nghiệm kỹ thuật

- LibreOffice hiển thị toàn bộ chữ nghiêng khi docx có font nhúng: xuất PDF từ bản sao đã bỏ font nhúng (`--pdf` làm việc này). Bản docx giao giữ nguyên font nhúng.
- Bảng trong nguồn có ô trống: tách ô theo `|`, không theo `" | "`; ký tự `|` trong ô viết `\|`.
- Mã dùng chung với máy Python 3.10: không đặt dấu `\` trong biểu thức của f-string (chỉ hợp lệ từ 3.12).
- Đường dẫn tạm trong lệnh dọn dẹp: không dùng `rm` với biến hoặc đường dẫn tương đối; tạo thư mục tạm mới thay cho việc xoá.

## Đặt tên bằng tiếng Anh (chốt 2026-12-23)

Biến, hàm, lớp, khóa JSON, tên tệp và tên thư mục đều là tiếng Anh có nghĩa, không dùng tiếng Việt kể cả không dấu (`totalPrice`, `exercise_brief.md`, `reading/`). Chữ hiển thị cho sinh viên vẫn là tiếng Việt có dấu. Bảng tên thư mục và tệp: `docs/ks26/KS26_AI_FIRST.md` mục 8; khi mục khác của skill này nêu tên tiếng Việt thì dùng tên trong bảng.
