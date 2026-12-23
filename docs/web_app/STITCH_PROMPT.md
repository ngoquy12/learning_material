# Prompt thiết kế web "Rikkei Learning Studio" cho Google Stitch

Cách dùng: dán PROMPT 0 (bối cảnh chung) trước, chọn chế độ Web. Sau đó dán lần lượt từng PROMPT màn hình (1 đến 7) trong cùng dự án để Stitch giữ cùng phong cách. Mô tả thiết kế viết bằng tiếng Anh (Stitch hiểu tốt nhất), nhãn giao diện giữ tiếng Việt có dấu.

---

## PROMPT 0 - Bối cảnh chung và hệ thiết kế

```
Design a desktop web app (1440px wide, responsive down to 1280px) called "Rikkei Learning Studio" for Rikkei Education, a Vietnamese IT training company. It is an internal tool for curriculum designers and lecturers. The user only enters the key academic information of a course (PLO, CLO and the course plan "PM" with sessions and lessons), then presses one button and an AI pipeline generates the full set of learning materials for every session and lesson. The AI skills and generation rules are configured on the backend; the web UI must NOT expose prompt editing. The web only shows which resources will be generated, the progress, quality-gate results, previews and exports.

All UI copy is in Vietnamese with full diacritics. Use sentence case for every heading, button and label (never ALL CAPS, except small monospace eyebrow labels). No emoji anywhere; use simple line icons (Phosphor-style, 1.5px stroke).

Generated resource types (use these exact Vietnamese names and show them as typed chips with a small line icon):
- Bài đọc (reading.html, 15 phút)
- Câu hỏi bài đọc (3 câu tình huống)
- Quiz bài học (5 câu)
- Quiz đầu buổi / cuối buổi (ngân hàng 45 câu, xuất template LMS)
- Slide bài giảng HTML (slides.html)
- Slide PowerPoint (slide.pptx)
- Bảng giảng trên lớp (Visualizer dashboard)
- Bài tập (bộ 15 bài + bài 16 tổng hợp)
- Bài tập thực hành (5 bài cấp độ 1-5)
- Lab hướng dẫn (lab_guide.md)
- Mini project
- Kịch bản video (SCRIPT.md)
- Video bài học (video.mp4)
- Đề thi / Hackathon (giữa kỳ, cuối kỳ)
- Ảnh minh họa (prompt ảnh 16:9)

Visual design system (strict, light mode only):
- Brand red #be111c for primary buttons, active nav item, progress bars, key accents. Light red #fbe9e8 for selected/highlighted backgrounds, red border #f3c9c6.
- Page background #fffdfc, panels #f7f4f3, cards white #ffffff, hairline borders #e7dfde.
- Text #202024 body, #171719 headings, secondary text #706b70.
- Success green #19704a (passed gate), amber #b45309 (waiting / needs review), error uses brand red with a light red background, neutral grey #706b70 (skipped / not started).
- Typography: Space Grotesk 600-700 for headings with slightly tight letter-spacing; Inter 400-600 for body; JetBrains Mono for codes (course code, CLO-1, file names), small uppercase eyebrow labels, table column headers and counters.
- Cards: 12px radius, 1px border #e7dfde, soft shadow 0 18px 50px rgba(35,21,20,.08). Tables: no vertical lines, only horizontal rules, column headers in small grey monospace.
- A thin 3px brand-red progress line at the very top of the page.
- Forbidden: dark mode panels, glassmorphism/blur, decorative gradients, neon, 3D, pulsing or blinking animation, emoji, stock illustrations of people.
- Overall feel: calm, precise, editorial, like a well-made internal academic tool; generous white space, dense but readable data.
- No wrapping on controls: buttons, tabs, chips, breadcrumbs, stepper labels, table headers and page titles always stay on one line (white-space: nowrap). If a label is too long, shorten it or give the control more width; breadcrumbs show at most 3 levels using the course code.
- Text in tabs, buttons, inputs and icon+label navigation items that sit on one row must always fit on one line; wrapping to a second line is forbidden.
- When a page has a lot of information, split it into tabs (or a sub-page) instead of cramming it together. Long content (tables, previews, lists) uses the full page width; side panels become a summary bar above the content or a right drawer.
- Use Inter for all text; JetBrains Mono only for codes (IT108, CLO1, file names). Never use uppercase letter-spaced labels for Vietnamese text. Body 14px, nothing under 12px.

Global layout:
- Left sidebar (240px, white, border-right): Rikkei Education logo at top (red mark + "Rikkei Learning Studio"), nav items: "Tổng quan", "Môn học", "Hàng đợi duyệt", "Lịch sử tạo", "Thư viện skill" (read-only), "Cài đặt". User avatar and name at the bottom with role "Chuyên viên học liệu".
- Top bar: breadcrumb, global search "Tìm môn, buổi, bài học...", notification bell, primary button "Tạo môn mới".
```

---

## PROMPT 1 - Tổng quan (dashboard)

```
Screen: "Tổng quan" (home dashboard).
- Row of 4 stat cards: "Môn đang xây dựng" 6, "Tài nguyên đã tạo" 1.248, "Đạt cổng kiểm" 94%, "Chờ duyệt tay" 17. Numbers in Space Grotesk 32px, label in small mono eyebrow.
- Section "Môn học gần đây": table with columns Mã môn (mono, e.g. IT108, KS26-NODE), Tên môn, Chương trình (chip KS26 or Chuẩn), Số buổi, Tiến độ (thin red progress bar with percent), Trạng thái (chip: Đang tạo / Hoàn tất / Có lỗi / Nháp), Cập nhật. Row hover uses panel color #f7f4f3.
- Right column card "Đang chạy": a live generation job for "IT108 - Lập trình JavaScript", current step "Session 03 · Lesson 02 · Quiz bài học", overall progress 62%, small list of the last 4 finished items with green check icons, link "Xem chi tiết".
- Card "Cần xử lý": list of items waiting for manual review with reason (e.g. "Kịch bản video không đạt sau 3 lần sinh", "Slide tràn khung ở 1366x768").
```

---

## PROMPT 2 - Tạo môn mới, bước 1: Thông tin chung

```
Screen: "Tạo môn mới" wizard, step 1 of 5. Show a horizontal stepper at the top: 1 Thông tin chung, 2 Chuẩn đầu ra (PLO), 3 Chuẩn đầu ra môn (CLO), 4 Kế hoạch môn (PM), 5 Chọn tài nguyên và tạo. Current step in brand red, completed steps with a check.
Form in a white card, two columns:
- Mã môn (mono input, e.g. IT108), Tên môn chính thức.
- Chương trình: segmented control "KS26" / "Chuẩn Rikkei".
- Hồ sơ nhóm môn (select, only when KS26): Thuật toán Python, Toán dữ liệu, Hạ tầng DevOps, Ứng dụng AI LLM.
- Bản chất môn (radio cards with icon and one-line description): "Lập trình chạy được" (dùng sandbox chạy mã), "Công cụ / CLI / quy trình" (khối lệnh tĩnh, sơ đồ), "Khái niệm / kinh doanh" (sơ đồ, bảng so sánh).
- Công nghệ và phiên bản: tag input (e.g. JavaScript ES2020, Node.js 20, MySQL 8).
- Người học đầu vào: textarea "Kiến thức đã có, môn tiên quyết".
- Bối cảnh nghiệp vụ xuyên suốt: select "Tự chọn theo buổi" / "Ép một miền" / "Không gắn miền", plus input "Miền nghiệp vụ" (e.g. Thương mại điện tử Rikkei Shop).
Footer bar sticky at bottom: "Lưu nháp" (secondary), "Tiếp tục" (primary red).
```

---

## PROMPT 3 - Bước 2 và 3: PLO và CLO

```
Screen: wizard step 3 "Chuẩn đầu ra môn (CLO)", with step 2 PLO already completed.
Layout: left 60% editor, right 40% helper panel.
Editor:
- Collapsed summary card of PLOs from step 2 (PLO1..PLO6, short text each, chip "Đã nhập 6 PLO", link "Sửa").
- CLO list: each CLO is a row card with mono code (CLO1), a Bloom level select (Nhớ, Hiểu, Vận dụng, Phân tích, Đánh giá, Sáng tạo), a statement input starting with a measurable action verb (e.g. "Xây dựng API REST CRUD với Express và MySQL theo kiến trúc tách tầng"), multi-select chips linking to PLOs, and a weight % field. Drag handle on the left, delete icon on the right. Button "+ Thêm CLO".
- Inline validation message in amber when a statement uses a non-measurable verb like "hiểu" or "biết": "Dùng động từ đo lường được theo Bloom".
Below: a CLO x PLO mapping matrix table (rows CLO1..CLO5, columns PLO1..PLO6) with cells showing level I / R / M (Giới thiệu / Củng cố / Thành thạo) as small chips; clicking a cell cycles the level.
Helper panel (panel color #f7f4f3): "Gợi ý động từ Bloom" grouped by level, and a button "Nhập CLO từ tệp đề cương (.docx, .xlsx)".
Also design the step 2 PLO screen as a simpler variant: list of PLO rows (mono code, statement, category chip Kiến thức / Kỹ năng / Thái độ), "+ Thêm PLO", and an option "Dùng bộ PLO của chương trình KS26".
```

---

## PROMPT 4 - Bước 4: Kế hoạch môn (PM)

```
Screen: wizard step 4 "Kế hoạch môn (PM)".
Top: an upload dropzone "Kéo thả tệp PM (PM_Template_Standard.xlsx) hoặc chọn tệp", with a link "Tải mẫu PM". After upload, show a success strip: "Đã đọc 16 buổi, 54 bài học từ sheet IT108".
Main: an editable tree-table of the course plan:
- Session rows (bold, panel background): mono code "Session 01", title, session type chip (Lý thuyết, Thực hành, Mini project, Hackathon, Thi), duration, linked CLOs chips.
- Lesson rows nested under each session: "Lesson 01" mono, lesson title, "Phạm vi bài học" (short text, expandable), "Phạm vi cấm" (chips of forbidden concepts, e.g. class, async/await), linked CLO chips.
- Row actions: add lesson, duplicate, delete, reorder by drag.
Right side panel "Kiểm tra kế hoạch": coverage check list - every CLO covered by at least one lesson (green check or amber warning "CLO4 chưa có bài học nào"), sessions without lessons, lessons missing scope.
Footer: "Quay lại", "Lưu nháp", "Tiếp tục".
```

---

## PROMPT 5 - Bước 5: Chọn tài nguyên và tạo

```
Screen: wizard step 5 "Chọn tài nguyên và tạo".
Left: a matrix table. Rows = sessions (expandable to lessons). Columns = resource types grouped in three headers: "Theo bài học" (Bài đọc, Câu hỏi bài đọc, Quiz bài học, Kịch bản video, Video), "Theo buổi" (Slide HTML, Slide PPTX, Bảng giảng trên lớp, Quiz đầu/cuối buổi, Bài tập, Bài thực hành, Lab, Mini project), "Theo môn" (Đề thi, Hackathon). Cells are checkboxes, pre-filled by default rules based on session type (e.g. Thực hành sessions get Bài thực hành and Lab, Lý thuyết sessions get Bài đọc and Bài tập); non-applicable cells are disabled with a dash. Column header checkbox to toggle a whole column.
Note under the table in secondary text: "Thứ tự tạo cố định: bài đọc trước, các tài nguyên khác dựng từ bài đọc đã đạt cổng kiểm."
Right summary card (sticky):
- "Tóm tắt": 16 buổi, 54 bài học, 412 tài nguyên sẽ được tạo.
- Estimated time "Khoảng 3 giờ 20 phút" and estimated AI cost.
- Toggle "Chạy kiểm runtime (test thật, đo vừa khung slide)".
- Toggle "Dừng chờ duyệt sau khi tạo bài đọc".
- Big primary red button full width: "Tạo toàn bộ tài nguyên", with a small line below "Có thể tạm dừng hoặc tạo lại từng mục sau".
```

---

## PROMPT 6 - Theo dõi tiến trình tạo

```
Screen: "Tiến trình tạo" for course IT108 - Lập trình JavaScript.
Header: course name, job id in mono, overall progress bar (brand red, 62%), elapsed and remaining time, buttons "Tạm dừng" (secondary) and "Hủy" (text button).
Main area: a pipeline board. Each session is a horizontal row; each lesson inside is a compact card; each card contains small status pills for its resources (Bài đọc, Câu hỏi, Quiz, Kịch bản). Pill states: Chưa bắt đầu (grey outline), Đang tạo (red outline with a small static spinner icon, no pulsing), Đang kiểm (amber), Đạt (green check), Lỗi (red), Chờ duyệt tay (amber with person icon). Show attempt counter in mono "Lần 2/3" when a resource is being regenerated.
Right drawer (opened for the selected resource "Session 03 · Lesson 02 · Bài đọc"): steps timeline (Sinh nội dung, Kiểm cổng chất lượng, Sửa tự động, Đạt), a gate result table with columns Cổng, Kết quả, Ghi chú (e.g. "Số từ 1.840 / 1.500-2.000 - Đạt", "Từ cấm - Đạt", "Phạm vi kiến thức: dùng 'class' chưa học - Lỗi"), and a log panel in light background with JetBrains Mono text (no dark terminal).
```

---

## PROMPT 7 - Chi tiết môn và xem trước tài nguyên

```
Screen: course detail "IT108 - Lập trình JavaScript", tab bar: "Tài nguyên", "PLO và CLO", "Kế hoạch môn", "Báo cáo kiểm", "Xuất bản".
Tab "Tài nguyên" layout in three panes:
- Left (280px): file tree Session > Lesson > resource folders using Vietnamese folder names (Bài đọc, Bài tập, Quiz, Slide, Video, Bài thực hành), each node with a tiny status dot (green/amber/red).
- Center: preview of the selected resource. Show a reading page preview inside a framed white canvas: H1 lesson title, section headings "1. Bài toán thực tế", "2. Cú pháp và cơ chế", a 16:9 flat illustration placeholder with italic caption "Hình 1.1", a light code card. Above the preview: toolbar with "Mở toàn màn hình", "Tải về", "Tạo lại mục này", "Sửa yêu cầu cho lần tạo lại" (opens a small text box for reviewer notes, not a prompt editor).
- Right (320px): metadata card (skill used shown read-only as a mono chip "reading_generator", generated time, version v3, word count, reading time 14 phút), CLO coverage chips, gate result summary "9/9 cổng đạt", and a version history list with "Khôi phục".
Also show the "Xuất bản" tab as a variant: export options cards "Tải toàn bộ (.zip)", "Xuất quiz theo template LMS (.xlsx)", "Đẩy lên LMS Rikkei" (with course mapping select), each with a primary or secondary button.
```

---

## Gợi ý khi dùng Stitch

- Nếu Stitch đổi màu khác: nhắc lại một câu "Keep brand red #be111c, background #fffdfc, light mode only, no gradients".
- Muốn màn hình trống ban đầu: thêm "Also design the empty state with a simple line illustration and button 'Tạo môn mới'".
- Muốn trạng thái lỗi: "Show a variant where the generation job failed at Session 05 with a clear error banner and button 'Chạy lại từ mục lỗi'".
