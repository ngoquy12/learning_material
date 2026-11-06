# Review học liệu IT103 — UI UX Design (05/11/2026)

Phạm vi: toàn bộ 10 buổi trong `output/pms/PM_IT103_UI_UX_Design_Standard/`, đối chiếu với `documents/PM_IT103_UI_UX_Design_Standard.md`.

Cách làm:
1. Chạy cổng tự động `python -m core.harness verify`: 6 đạt, 131 lỗi, 107 mục không có cổng kiểm.
2. Bốn reviewer đọc nội dung song song: S01–02, S04+S06, S03/05/07/08, S09–10 kèm đối chiếu PM.
3. Các lỗi mức cao được kiểm lại trực tiếp trên file. Ký hiệu ✔ đánh dấu những lỗi đã kiểm.

Lưu ý: phần lớn nội dung buổi 01–08 **đã được đưa lên LMS**. Sửa ở nguồn xong cần đẩy lại lên LMS.

---

## 1. Nguyên nhân gốc (sửa ở bước sinh và ở cổng, không vá từng file)

| # | Nguyên nhân | Biểu hiện |
|---|---|---|
| G1 | Bộ sinh bài tập dùng khung của môn BA/Phân tích hệ thống | Có ở hàng chục đề và tiêu chí: "User Story chuẩn Figma Design System", "Figma Interactive Prototype (Default/Hover/Active/Disabled)", Given/When/Then được gọi là "quy chuẩn Figma", INVEST, DoR/DoD, UML, ACID, Use Case. Tiêu chí bài 16 dùng chung khung "Actor, Input/Output, Mermaid/UML" và không chấm phần thiết kế. |
| G2 | Không chặn kiến thức chưa học theo thứ tự buổi | S01, S02, S04 đòi Auto Layout, Component Variants, Prototype, Design System. Các nội dung này đến S04/S06 mới học. Riêng S05 đòi Variant, mà Variant thuộc S06. |
| G3 | Đề trong một buổi gần như trùng nhau, độ khó không tăng | S01 bài 1–6 đều là checkout ShopeeFood với cùng số liệu. S02 bài 1–6 đều là GrabRide 5 km mưa 30.600đ. S04 bài 1, 4, 5, 6 là cùng một đề. Bài "sáng tạo" chỉ nộp Markdown, nhẹ hơn bài "nâng cao" làm trên Figma. |
| G4 | Cổng tự động viết cho môn lập trình | Bài đọc bị bắt có khối mã và mục "Step-by-Step Visualizer". Bài tập bị bắt có `starter/` và `dap_an_mau/`. Kết quả là 80×3 lỗi giả với môn thiết kế, che mất lỗi thật. |
| G5 | `reading.html` không đồng bộ với `reading.md` | S01 L01: bản html dài 3.612 từ, bản md đã rút gọn (bản md là bản đã lên LMS). Cổng câu hỏi so với html nên 6 bộ câu hỏi bị đánh trượt, dù câu hỏi khớp bản md. |
| G6 | Không có bước tính lại tỷ lệ tương phản WCAG | Bài dạy WCAG, nhưng chính số liệu và bảng màu trong bài lại sai hoặc trượt 4.5:1 (xem §2). |

## 2. Lỗi mức cao (ảnh hưởng trực tiếp tới sinh viên hoặc điểm)

### Bài đọc (đã lên LMS)
- ✔ **S02 L01 `reading.md:46`**: "cuốc 2km, 12.000đ … mưa x1.2, tổng 30.600đ". Đúng phải là 14.400đ; con số 30.600đ là của chuyến 5 km. Câu hỏi bài đọc L03 lại tính ra 14.400đ.
- ✔ **S02 L01 `reading.md:51–67`**: nút CTA chữ trắng trên #10B981 chỉ đạt 2,54:1, trượt cả ngưỡng 3:1. Bài lại nói màu này "chìm trên nền tối", trong khi thực tế nó đạt 7,04:1 trên nền tối. Chữ trắng trên #0F172A là 17,85:1, bài ghi 11,5.
- **S01 L01**: ngưỡng giảm ship lúc ghi "từ 100k trở lên", lúc ghi "trên 100k". Hai câu nhắc "mua thêm" chỉ đúng khi luật là ≥. Lỗi lặp ở đề và tiêu chí bài 1, 2, 3, 4, 8 của S01.
- **S04 L01**: "Group không hỗ trợ Constraints". Sai: Group vẫn đặt được Constraints, chỉ là không làm khung tham chiếu cho phần tử con. Đáp án câu hỏi 3 sai theo.
- **S06 L01**: Variant được mô tả là "tự áp dụng Disabled khi thẻ hết hạn" (sai cơ chế). Ví dụ "đổi một Primitive là đổi màu thương hiệu" bỏ quên Dark Mode. Thứ tự ưu tiên Variant tự mâu thuẫn trong cùng bài.

### Bài tập về nhà (đã lên LMS)
- ✔ **G2, kiến thức chưa học**: S01 bài 7–9 (Auto Layout, Component Variants, Prototype, chấm 25–30đ), S02 bài 7–9, S04 bài 7–9 (Variants, Prototype, Sticky).
- ✔ **S02 bài 3** (và S04 bài 5): mục tiêu và tiêu chí chấm theo "INVEST, DoD, ACID, Chuẩn hóa dữ liệu", trong khi đề là bài màu, chữ và lưới 8pt.
- ✔ **S06 bài 6, tiêu chí dòng 5**: tiêu chí 50đ nhưng các điểm con cộng lại 30 + 30 + 20 = 80.
- **S04 bài 16** (demo giảng viên, đóng vai đáp án mẫu): phần tử con trong Auto Layout lại có Constraints, Rectangle lại có "Clip content", Auto Width đặt ở chiều dọc. Cả ba sai so với Figma hiện hành.
- **Tiêu chí bài 16 ở S01, S02, S04, S06**: khung 40/30/30 "Actor, Input/Output, Mermaid/UML" không chấm phần thiết kế mà đề yêu cầu.

### Bài thực hành (đã lên LMS, nộp bằng LINK)
- ✔ **Đòi nộp file, repo hoặc `.fig`**: LMS chỉ nhận một link. Có ở S03 bài 1, 4; S05 bài 1, 3, 4, 5; S07 bài 2, 4; S08 bài 2. Rubric còn chấm cấu trúc thư mục (S03 bài 4, S05 bài 1 và 5).
- **S05 bài 1 và 4 đòi Component Variant**. Bài 4 tự mâu thuẫn: dòng 188 cấm dùng Component.
- ✔ **Số WCAG sai trong đề mẫu**: S05 bài 3 ghi chữ trắng trên #16A34A "4.58:1 đạt AA", thực tế 3.30:1. #991B1B/#FEE2E2 bị ghi là "AAA", thực tế 6.80:1, chưa tới mức 7:1 của AAA.
- **S07 bài 5**: Prototyping là trọng tâm của buổi nhưng chỉ được tính điểm cộng. Sinh viên bỏ hẳn phần prototype vẫn đạt 100 điểm.

### Buổi 09–10
- **Mini project**: đề viết cho sinh viên tự thao tác mượn sách, còn SRS viết cho thủ thư thao tác hộ. Hai tài liệu cũng lệch nhau về token, variant, lưới và cỡ chữ body.
- ✔ **Bảng màu SRS trượt WCAG mà chính SRS và rubric yêu cầu**: chữ trắng trên #059669 chỉ đạt 3,77:1; cảnh báo #D97706 trên #FEF3C7 đạt 2,86:1.
- ✔ **Đề trắc nghiệm cuối môn**: 27/30 câu có đáp án đúng là phương án dài nhất. Phân bố đáp án A11 / B8 / C6 / D5. Một số phương án nhiễu vô lý, ví dụ "Font Serif bị Android/iOS chặn".

## 3. Lệch so với PM

| Buổi | PM yêu cầu | Thực tế |
|---|---|---|
| S03 | Wireframe bằng Figma Plugins AI; User Flow mua hàng; 4 màn TMĐT | Vẽ giấy/FigJam về rạp phim, không dùng plugin. User Flow chỉ được chấm ở bài 4. |
| S05 | "AI Assets": Unsplash, Content Reel, Midjourney/DALL-E; landing page TMĐT | Không có công cụ AI asset nào; bối cảnh y tế. |
| S07 | Home, Catalog có Filter, Detail chọn size/màu, Checkout | Đặt cổng sạc VinFast; không có giỏ hàng, không có checkout. |
| S08 | Dashboard có biểu đồ, bảng đơn Pending/Delivered/Cancelled, Sidebar prototype | Quản trị khách sạn; không có biểu đồ, không có tương tác Sidebar. |
| S09 | Tối thiểu 6 màn High-Fi; dùng AI phối màu và ghép font; xuất assets | 3 màn cộng modal; không chấm phần AI; không yêu cầu xuất assets. |
| S10 | Có tiêu chí "chuẩn mực cấu trúc Layer" | Rubric không có tiêu chí này; không ghi trọng số giữa trắc nghiệm, vấn đáp và thực hành; không ghi thời lượng. |

Các phần khớp PM: tên lesson S01/02/04/06, hình thức từng buổi, và các công cụ Huemint, Khroma, Fontjoy, Attention Insight có mặt đúng bài đọc tương ứng.

## 4. Lỗi mức trung bình và thấp (tóm tắt)
- **Ngưỡng Clarity Score không thống nhất**: bài đọc S06 L03 dùng 70% (80% cho checkout), AOI 18%. Đề S06 bài 8, 13, 16 dùng 75%, AOI 20%. Đề và SRS S09 dùng 70%, 80%; đề thi S10 dùng 75%.
- **Quy tắc 8pt bị chính đề vi phạm**: S05 bài 1, 2, 4, 5; S08 bài 1; đề thi S10 và quiz có Gap 12, 14, 2, 6, 10px trong khi rubric chấm "nghiêm ngặt bội số 8".
- **Lưới 12 cột bị áp cho mobile** ở S02 L03, trong khi các đề lại yêu cầu 4 cột. Lý do chọn 8pt bị giải thích sai: 375 không chia hết cho 8.
- **Vùng chạm 32px được gọi là "tối ưu"** ở S01 L01. Chuẩn là 44pt (iOS) hoặc 48dp (Android).
- **Huy hiệu phụ phí**: bài đọc S02 xếp vào vùng màu 30%, các đề S02 bài 7, 8, 12, 14 xếp vào 10%.
- **Ví dụ copywriting S01 L03 tự mâu thuẫn**: đơn 45k nhưng CTA ghi 115k; câu mẫu dài 58 ký tự, vượt giới hạn 32 ký tự do chính prompt đặt ra.
- **Diễn đạt quy tắc phạt ở S09**: "quá hạn 14 ngày" (14 ngày là thời hạn mượn, không phải mốc phạt). Đơn vị lúc "/quyển/ngày", lúc "/ngày".
- **S03 bài 1**: kịch bản "18+" nhưng phim dùng nhãn T13. Nhãn "C18" là phân loại cũ, nay là T18.
- **S04**: tiêu chí bài 4 ghi đảo hai vế giá Size M; bài 3 và bài 2 dùng hai quy ước ghi tiền "k" ngược nhau. S06 bài 14 đòi Use Case vẽ bằng Mermaid, trong khi Mermaid không có sẵn loại sơ đồ này.
- **Lỗi định dạng do cổng bắt**: từ cấm ("làm chủ", "hành trình", "nhé", "thực chiến"), cụm VIẾT HOA, 62 tiêu chí thiếu mục Bonus. Slide thiếu thời lượng trong ghi chú; quiz sai sheet; quiz session thiếu file md.

## 5. Đề xuất thứ tự xử lý
1. **Sửa nguồn sinh (G1, G2, G3)** trong `skills/exercise_generator` và `skills/practice_session_generator`, và thêm cổng chặn kiến thức chưa học theo thứ tự buổi. Sau đó sinh lại bài tập S01, S02, S04, S06 và bài thực hành S05. Nếu chỉ vá từng file, lỗi sẽ quay lại ở lần sinh sau.
2. **Sửa đúng chỗ trong bài đọc đã lên LMS** (các mục ở §2 phần Bài đọc), rồi đẩy lại bài đọc.
3. **Sửa đề thực hành** về nộp link và về số WCAG; cập nhật các block thực hành trên LMS.
4. **Quyết định với PM**: sửa PM theo thực tế, hoặc bổ sung học liệu cho S03, S05, S07, S08, S09.
5. **S09–S10**: chốt một người dùng duy nhất cho mini project, sửa bảng màu SRS, viết lại phương án nhiễu cho đề trắc nghiệm.
6. **Cổng (G4, G5, G6)**: tách luật theo loại môn (lập trình hay thiết kế), đồng bộ `reading.html` với `reading.md`, thêm bước tự tính tỷ lệ tương phản WCAG.
