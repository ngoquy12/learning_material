# TIÊU CHUẨN CẤU TRÚC & TRÌNH BÀY BÀI ĐỌC (READING MATERIAL STANDARD)

> **Phạm vi áp dụng:** Tài liệu này là quy chuẩn CHUNG cho toàn bộ hệ thống sinh "Bài đọc"
> (reading.html) — áp dụng cho MỌI môn học/công nghệ (Python, JavaScript, Java, SQL, Git, v.v.),
> không hard-code riêng cho bất kỳ ngôn ngữ/công nghệ nào. Mọi giá trị công nghệ-cụ thể trong tài
> liệu (tên biến, cú pháp mẫu...) chỉ mang tính MINH HỌA từ 1 bài mẫu, không phải yêu cầu bắt buộc
> về nội dung.
>
> **Nguồn tham chiếu khi biên soạn tài liệu này:**
> - Bài đọc mẫu hoàn thiện: `Session 08 - Cấu trúc Vòng lặp for, range() và Vòng lặp while /
>   Lesson 01 - Vòng lặp for và Hàm range() / Bài đọc / reading.html`
> - Template khung: `templates/html/reading_master.html.j2`
> - Tiêu chuẩn cũ: `resources/RE_Tiêu chuẩn bài đọc.pdf` (nguyên tắc "Storytelling in Tech" được
>   GIỮ LẠI về tinh thần, nhưng cấu trúc 7 phần cũ đã được **thay thế** bằng cấu trúc 5 phần mới bên
>   dưới — đây là điểm khác biệt quan trọng nhất so với bản PDF cũ).
>
> **Nguồn chuẩn cho model:** khối `PIPELINE-RULES` trong `goi_ky_nang_hoc_lieu/skills/reading_generator/SKILL.md` (được nạp vào prompt
> `reading_master_prompt.j2`). Tài liệu này mô tả chuẩn cho người biên soạn và phải khớp khối đó; con số về số từ lấy
> từ `core/reading_budget.py`, danh sách từ cấm lấy từ `core/harness/text_rules.py`. Khi sửa một bên phải sửa bên kia.
>
> Định dạng file: **Markdown** (`.md`) — tài liệu này mô tả *quy chuẩn nội dung + cách trình bày*;
> việc render ra HTML cuối cùng do template Jinja2 (`reading_master.html.j2`) đảm nhiệm, người biên
> soạn/agent sinh nội dung KHÔNG cần viết trực tiếp HTML/CSS, chỉ cần tuân thủ cấu trúc và các
> "khối nội dung chuẩn" (content blocks) mô tả trong tài liệu này.

---

## 1. Nguyên tắc cốt lõi (giữ nguyên tinh thần từ chuẩn cũ)

**"Storytelling in Tech"** — Bài đọc TUYỆT ĐỐI KHÔNG được trình bày kiểu liệt kê định nghĩa khô
khan. Phải theo mạch truyện:

```
Đặt vấn đề (tình huống thực tế) → Giải thích cơ chế (cú pháp) → Ví dụ tiến triển
→ Tổng kết & phòng lỗi → Kiểm tra hiểu bài
```

Toàn bộ vấn đề/ví dụ/bài toán trong 1 bài đọc phải cùng thuộc **MỘT kịch bản nghiệp vụ thống nhất**
(Unified Business Scenario — ví dụ bài mẫu dùng xuyên suốt "Siêu thị MartX": quầy thu ngân, hóa
đơn, điểm thưởng, mã voucher). Nghiêm cấm nhảy sang bối cảnh khác giữa các section.

---

## 2. Cấu trúc 5 Phần bắt buộc (thay thế cấu trúc 7 phần của bản PDF cũ)

| # | Section (`id`) | Tên mặc định (có thể tùy biến qua `section_titles`) | Vai trò |
|---|---|---|---|
| 1 | `section-1` | Đặt vấn đề thực tế | Nêu tình huống nghiệp vụ thực tế cần giải quyết — chưa đưa cú pháp |
| 2 | `section-2` | Cú pháp và cơ chế hoạt động | Dạy cú pháp/khái niệm kỹ thuật, gắn với bài toán con cụ thể mỗi mục |
| 3 | `section-3` | Các ví dụ ứng dụng thực tiễn | 3 ví dụ tiến triển độ khó (3.1, 3.2, 3.3), áp dụng kiến thức Section 2 để giải quyết bài toán Section 1 |
| 4 | `section-4` | Tổng kết bài học & Các lỗi thường gặp | 4.1 kiến thức trọng tâm, 4.2 bảng quyết định, 1 hoặc 2 lỗi thường gặp (Tình huống, mã sai, Chạy thử, Vì sao, Cách sửa) |
| 5 | `section-5` | Tài liệu tham khảo & Câu hỏi ôn tập | Link tham khảo chính thức (URL thật), khối "Học cùng AI", đúng 2 câu tự kiểm tra |

**Giới hạn 15 phút** (lesson đầu môn 16 phút), đo bằng `core/reading_budget.py`:

- Văn bản không tính mã 1.000–1.300 từ, trần 1.400 (lesson đầu môn 1.700, gồm khối định hướng). Dưới 1.000 từ là cảnh báo, dưới 600 từ là lỗi. Không nới 20% cho tổng số từ.
- Phút đọc = từ / 150 + dòng mã / 20 + 0,5 × khung chạy + 2 nếu có mô phỏng.
- Tối đa 3 khung chạy và 1 mô phỏng.
- Giới hạn từng mục 1/2/3/4/5 = **140/440/310/180/220 từ** (hằng `SECTION_WORD_SHARES`); cổng cảnh báo khi một mục vượt quá 20%. Mỗi câu tự kiểm tra (câu hỏi + 4 phương án + giải thích) không quá 60 từ.

**Lesson đầu môn** có thêm khối "Định hướng môn học" (`course-orientation`) đặt trước Mục 1, ba phần theo thứ tự: môn này học gì, học xong làm được gì, lợi ích cho sinh viên. Lesson khác không có khối này.

**Ánh xạ với 7 phần chuẩn cũ** (để không mất tinh thần storytelling khi biên soạn):

| Chuẩn cũ (PDF, 7 phần) | Chuẩn mới (5 phần) |
|---|---|
| 1. Đặt vấn đề | → nằm trong **Section 1** |
| 2. Phân tích | → nằm trong **Section 1** (đoạn giải thích "tại sao cách cũ không ổn") |
| 3. Giới thiệu giải pháp | → mở đầu **Section 2** |
| 4. Ví dụ minh họa | → khối mã tĩnh trong **Section 2** (mỗi cú pháp con có 1 ví dụ nhỏ đi kèm ngay) |
| 5. Giải quyết vấn đề | → **Section 3** (ví dụ tiến triển, áp dụng để giải quyết trọn vẹn bài toán) |
| 6. Tổng kết và lưu ý | → **Section 4** |
| 7. Bộ câu hỏi kiểm tra | → **Section 5** (self-test, đổi từ 3 câu tự luận → 2 câu trắc nghiệm có giải thích tức thời) |

Mỗi `<h2>` section đánh số thứ tự `N. {title}`, có `id="section-N"` và class `scroll-mt-24` (để neo
đúng vị trí khi có header cố định, tránh bị header che khuất khi click mục lục).

---

## 3. Bố cục trang tổng thể (Page Layout)

```
┌─────────────────────────────────────────────────────────────┐
│ HEADER (fixed, h-16, z-40)                                   │
│  Logo Rikkei | Tên bài học | ── thanh scroll-progress đỏ ──  │
├───────────┬─────────────────────────────────────────────────┤
│ SIDEBAR   │ ARTICLE (bg-white, rounded-2xl, border, shadow)  │
│ TOC       │  H1: Tên bài học (đã strip prefix "Session/      │
│ (sticky,  │      Lesson NN -")                                │
│ w-80,     │  Section 1..5 (như bảng trên)                     │
│ ẩn <lg)   │                                                    │
└───────────┴─────────────────────────────────────────────────┘
  max-w-[1680px] mx-auto, gap-8, px-6, pt-24 (chừa chỗ header), pb-16
```

- **Header**: `fixed top-0`, nền `bg-white/95 backdrop-blur-md`, viền dưới `border-slate-200`.
  Bên trong: logo (link cố định `https://rikkei.edu.vn/wp-content/uploads/2025/09/Logo.png`,
  `h-9`), tên bài học rút gọn (font `text-sm font-semibold text-slate-500`), và 1 thanh tiến trình
  cuộn trang (`#scroll-progress`, cao `h-1`, màu `bg-rikkei-red`, cập nhật `width` theo % scroll).
- **Sidebar TOC** (desktop `lg:block`, `w-80`, `sticky top-24`): liệt kê 5 mục (lesson đầu môn thêm mục Định hướng), active-state
  tự động theo section đang xem (dùng `IntersectionObserver`, style active:
  `border-rikkei-red text-rikkei-red font-bold`).
- **Mobile TOC**: nút tròn nổi góc dưới-phải (`fixed bottom-6 right-6`, nền đỏ, icon list) mở
  drawer trượt từ phải (`w-80 max-w-[85vw]`), có overlay mờ nền `bg-slate-900/60 backdrop-blur-sm`.
- **Article container**: nền trắng, `rounded-2xl`, `border border-slate-200`, `shadow-sm`,
  padding `p-6 sm:p-10`. Tiêu đề H1 nằm trong khối riêng có `border-b` phân cách với nội dung.

---

## 4. Bảng màu & Typography chuẩn (Style Guide)

### 4.1 Bảng màu thương hiệu (KHÔNG được đổi)

| Token | Hex | Dùng cho |
|---|---|---|
| `rikkei-red` | `#be111c` | Điểm nhấn chính: thanh progress, link, số badge TOC, border khi active, icon chính |
| `rikkei-darkred` | `#90000a` | Hover state của các nút/link màu đỏ |
| `rikkei-dark` | `#0f172a` | Màu chữ heading (H1-H6), nền badge tối |

### 4.2 Bảng màu ngữ nghĩa cho khối nội dung (semantic content blocks)

| Ngữ cảnh | Nền | Viền | Chữ tiêu đề khối |
|---|---|---|---|
| **Yêu cầu bài toán** (problem-box, đặt trước mỗi ví dụ code) | `bg-sky-50/60` | `border-sky-200` | `text-sky-900` |
| **Thông tin/khái niệm bổ sung** (info-box trung tính) | `bg-slate-50/50` | `border-slate-200` | `text-slate-800` |
| **Lỗi thường gặp / Cảnh báo** (gotcha-box, chỉ dùng ở Section 4) | `bg-rose-50/60` | `border-rose-200` | `text-rose-900` |
| **Trạng thái thành công/RAM cập nhật** (visualizer feedback) | `bg-emerald-50` / `bg-emerald-100` | `border-emerald-300` | `text-emerald-800` |
| **Badge bước đang chạy** (step visualizer) | `bg-amber-100` | `border-amber-300` | `text-amber-800` |

Mọi khối nội dung dùng `rounded-xl`, `p-4`, `shadow-sm`, `my-4` để đồng nhất khoảng cách/bo góc.

> **Quy tắc High-Contrast bắt buộc**: mọi text bên trong các khối màu nền nhạt (`bg-amber-50`,
> `bg-rose-50`, `bg-emerald-50`, `bg-sky-50`) PHẢI ép về `color: #1e293b` (đã enforce ở tầng CSS
> `!important` trong template) — không được để màu chữ nhạt hơn nền gây khó đọc.

### 4.3 Typography

| Phần tử | Font | Cỡ chữ | Trọng số |
|---|---|---|---|
| H1 (tiêu đề bài) | Montserrat | `text-3xl` (30px) | `font-bold` |
| H2 (tiêu đề section) | Montserrat | `text-2xl` (24px) | `font-bold` |
| H3 (tiêu đề mục con, vd "2.1.") | Montserrat | `text-xl` (20px) | `font-bold` |
| H4 (tiêu đề khối nội dung) | Montserrat | `text-sm`/`text-base` | `font-bold` |
| Nội dung văn bản (`p`, `li`) | Inter | `text-sm`/mặc định | `text-slate-600`, `leading-relaxed` |
| Code inline | JetBrains Mono | `text-sm` | nền `bg-slate-100`, chữ `text-rikkei-red` |
| Code block | JetBrains Mono | `text-sm` (`0.875rem`) | `line-height: 1.6`; nền sáng, hoặc nền tối `#171719` theo hệ thiết kế KS26 |

**Zero-italic policy**: toàn bộ nội dung bài đọc (heading, paragraph, list, table, strong) PHẢI
`font-style: normal`. Chỉ được phép in nghiêng ở đúng 2 chỗ: `figcaption` (chú thích hình) và
`p.italic`/`.img-caption` (ghi chú ảnh) — enforce cứng bằng CSS safety-net trong template, KHÔNG
được lách qua bằng cách chèn `<em>`/`<i>` tùy tiện trong nội dung.

---

## 5. Chi tiết nội dung từng Section

### Section 1 — Đặt vấn đề thực tế

- Tiêu đề Section 1 là tiêu đề TỔNG QUÁT (nêu mục đích bài học, không mang thuật ngữ riêng của bài). Tối đa 4 đoạn
  văn ngắn (`<p>`, khoảng 140 từ) dẫn dắt: mô tả 1 tình huống nghiệp vụ CỤ THỂ (có tên riêng thực thể — vd
  "Siêu thị MartX", không dùng chung chung "một hệ thống"), nêu hệ quả nếu làm thủ công (cồng kềnh,
  dễ sai sót khi quy mô lớn), rồi đặt câu hỏi dẫn tới nhu cầu công nghệ/cú pháp sắp học.
- Từ khóa kỹ thuật xuất hiện lần đầu phải được bọc `<code>` (class: nền `bg-slate-100`, chữ
  `text-rikkei-red`).
- **1 hình minh họa** ngay sau đoạn văn — ảnh 2D flat vector tạo bằng skill `image_prompt_standard`
  (`context_image_url`, có chú thích "Hình 1.1: ..." ngay bên dưới và xử lý `onerror` ẩn khối nếu ảnh lỗi). Khi chưa
  có ảnh, bộ dựng dùng **SVG sơ đồ luồng** tỷ lệ 16:9 do mô hình gửi làm dự phòng (xem mục 6.4). Không có cả hai thì
  trang không có hình và người duyệt bổ sung.

### Section 2 — Cú pháp và cơ chế hoạt động

Chia thành nhiều mục con `<h3>` đánh số `2.1`, `2.2`, ... — mỗi mục con là **MỘT ĐƠN VỊ HỌC ĐỘC
LẬP** theo khuôn cố định (lời nhắc sinh bài yêu cầu; bộ kiểm không bắt mục 2 và mục 4 dưới đây):

1. 1 đoạn `<p>` giải thích khái niệm cú pháp.
2. **1 khối "Yêu cầu bài toán"** (problem-box, màu sky) — đặt ra 1 bài toán nhỏ, CỤ THỂ, thuộc
   đúng kịch bản nghiệp vụ chung của bài, mà mục con này sẽ giải quyết.
3. **1 khối mã tĩnh** (bài do pipeline sinh dành khung chạy cho Mục 3; bài dựng tay được đặt 1 trong 3 khung chạy ở đây) — code
   giải bài toán vừa nêu, có comment tiếng Việt giải thích ý nghĩa nghiệp vụ từng dòng quan trọng. Định danh trong
   mã là tiếng Anh (xem `core/code_style.py`).
4. 1 danh sách `<ul>` giải nghĩa từng thành phần cú pháp vừa dùng (mỗi `<li>` bắt đầu bằng
   `<code>tên_thành_phần</code>:` in đậm, sau đó giải thích).
5. (Tùy chọn, dùng khi cú pháp có nhiều đặc tính kỹ thuật cần nhấn mạnh) 1 khối "Thông tin bổ
   sung" (info-box, màu slate) liệt kê bản chất/cơ chế (vd: lazy evaluation, tính bất biến...).

Ở mục con **cuối cùng** của Section 2 (mục 2.4), bài lập trình có **tối đa 1 Bộ mô phỏng từng bước (Step-by-Step
Execution Visualizer)** — xem mục 6.2. Bài định hướng và môn không viết mã không có bộ mô phỏng; khóa học
có thể đặt đúng một khối "Mô phỏng tương tác" ở cuối Section 3 thay cho 2.4 (chọn một vị trí cho cả khóa). Đây là điểm nhấn tương tác quan trọng nhất của bài đọc,
giúp học viên "nhìn thấy" cơ chế chạy ngầm (biến trong RAM, dòng đang thực thi).

### Section 3 — Các ví dụ ứng dụng thực tiễn

3 ví dụ (`<h3>` đánh số `3.1`, `3.2`, `3.3`; tiêu đề chỉ mang số một lần, không tiền tố "Ví dụ" hay "Cơ bản:"). Ngay dưới tiêu đề mỗi ví dụ có câu "Áp dụng mục 2.x: ..." (lần lượt 2.1, 2.2, 2.3). Khuôn:
`<p>` mô tả bối cảnh ví dụ → problem-box "Yêu cầu bài toán" → khối mã hoàn chỉnh giải quyết
trọn vẹn bài toán đó (thành sandbox khi công nghệ chạy được trong trình duyệt, còn lại là mã tĩnh; môn không viết
mã: bảng hoặc sơ đồ) → (tùy chọn) `<ul>` giải thích nếu ví dụ có điểm kỹ thuật mới chưa nói ở
Section 2.

**Nguyên tắc tiến triển độ khó (progressive complexity)**: ví dụ sau phải khó hơn hoặc kết hợp
thêm 1 khía cạnh mới so với ví dụ trước (vd bài mẫu: 3.1 lặp số nguyên đơn giản → 3.2 thêm bước
nhảy + tính toán → 3.3 chuyển sang duyệt chuỗi + rẽ nhánh điều kiện lồng bên trong).

### Section 4 — Tổng kết bài học & Các lỗi thường gặp

Gồm các mục con sau (lời nhắc sinh bài yêu cầu thứ tự 4.1, 4.2 rồi tới lỗi; bộ kiểm chỉ bắt phần lỗi):

- **`4.1. Kiến thức trọng tâm`**: `<ul>` 3-5 gạch đầu dòng, mỗi dòng một câu, không chép lại nguyên văn Mục 2. Không đặt khối mã.
- **`4.2. Bảng quyết định`**: 1 bảng (bọc `div.overflow-x-auto`) giúp chọn đúng cú pháp/cách làm theo tình huống. Không đặt khối mã.
- **`4.3. Lỗi ...`** và nếu cần **`4.4. Lỗi ...`**: 1 hoặc 2 lỗi, mỗi lỗi một tiêu đề bắt đầu bằng "Lỗi". Mỗi lỗi đủ các phần theo thứ tự, mỗi nhãn mở một đoạn riêng, không đặt trong bảng:
  - `<p><strong>Tình huống:</strong> ...</p>` (một câu);
  - khối mã sai, khi môn có mã;
  - `<p><strong>Chạy thử:</strong> ...</p>` (một đầu vào cụ thể và diễn biến từng bước tới lỗi hoặc kết quả sai; bảng dò vết được đặt sau đoạn này);
  - `<p><strong>Vì sao:</strong> ...</p>` (nguyên nhân, nối với ý của Mục 2 bị vi phạm);
  - `<p><strong>Cách sửa:</strong> ...</p>` (chỉ tới đoạn mã đúng đã có và đầu vào cần chạy lại).

### Section 5 — Tài liệu tham khảo & Câu hỏi ôn tập

1. `<ul>` link tham khảo chính thức (ưu tiên tài liệu hãng/ngôn ngữ chính thức, KHÔNG dùng blog cá
   nhân/nguồn không đáng tin), mỗi link có icon `ph-link`, mở tab mới (`target="_blank"`). URL do mô hình cung cấp
   và phải là URL thật; hệ thống không bịa URL dự phòng, thiếu liên kết thì validator bắt sinh lại.
2. **Khối "Học cùng AI"**, đặt trước bộ tự kiểm tra, tối đa 80 từ, đúng 2 ý: một câu lệnh mẫu nhờ AI giải thích hoặc ra thêm câu hỏi (nêu rõ không đưa lời giải hoàn chỉnh), và một việc kiểm chứng để phát hiện AI trả lời sai.
3. **Bộ câu hỏi ôn tập (Self-Test)** — xem mục 6.3.

---

## 6. Component Catalog (Khối nội dung chuẩn tái sử dụng)

### 6.1 Code Sandbox (thực thi được)

```
┌───────────────────────────────────────────── [↺] [▶] [⧉] ┐
│  <code contenteditable> ... code có thể sửa trực tiếp ... │
└─────────────────────────────────────────────────────────┘
  (ẩn cho tới khi bấm ▶) ──▶
┌─────────────────────────────────────────────────────────┐
│ KẾT QUẢ THỰC THI (CONSOLE OUTPUT):                        │
│  > output thật từ engine thực thi                         │
└─────────────────────────────────────────────────────────┘
```

- Container ngoài: `border border-slate-200 rounded-xl overflow-hidden shadow-sm my-5 bg-slate-50`.
- Vùng code: `contenteditable="true"`, `spellcheck="false"`, lưu bản gốc vào `data-original` (dùng
  cho nút ↺ khôi phục), highlight bằng `hljs` với `language-{ngôn ngữ tương ứng}`.
- 3 nút góc phải: **↺ Khôi phục** (`clearSandbox`), **▶ Chạy** (gọi hàm thực thi tương ứng
  `engine_type`), **⧉ Sao chép** (`copySandboxCode`).
- Vùng output: ẩn mặc định (`hidden`), hiện ra khi bấm Chạy, nền trắng, font mono, có nhãn
  kết quả thực thi kèm icon terminal (nhãn do bộ dựng `code_sandbox_renderer.py` sinh, model không viết; hiện còn
  viết hoa trong mã dựng, không phải chuẩn cho văn bản do model viết).

**Lựa chọn Engine (`engine_type`) — BẮT BUỘC chọn đúng theo bản chất công nghệ, không hard-code:**

| `engine_type` | Dùng khi | Hàm JS thực thi |
|---|---|---|
| `pyodide` | Tech stack là Python | `runPythonCode()` — nạp Pyodide Wasm, chạy Python thật trong trình duyệt |
| `js_worker` | Tech stack là JavaScript/TypeScript | `runJsCode()` — chạy bằng `new Function()`, bắt `console.log/warn/error` |
| `sql_sim` | Tech stack là SQL/Database | `runSqlCode()` — dùng AlaSQL mô phỏng truy vấn trong trình duyệt |
| *(không set)* | Java, C, C++, CLI/Terminal, Git, Bash, DevOps, cấu hình... | KHÔNG dùng sandbox thực thi — chỉ hiển thị **block code tĩnh** cho phép copy (xem mục 6.1.1) |

#### 6.1.1 Block Code tĩnh (static, không sandbox)

Áp dụng cho lệnh CLI/terminal/config/SQL DDL thuần túy không có "output" thực sự ý nghĩa khi chạy
độc lập trong sandbox trình duyệt (vd `git commit -m "..."`, nội dung file `.yaml`/`.env`). Trình
bày dạng "cửa sổ terminal giả lập": header có 3 chấm tròn (đỏ/vàng/xanh, tái tạo cảm giác cửa sổ
macOS terminal), nhãn "Cú pháp mẫu {ngôn ngữ}", nút "Sao chép" duy nhất (không có nút Chạy/Khôi
phục vì không thực thi được). **Không được lồng CLI/config vào code sandbox thực thi** — đây là
lỗi đã ghi nhận thực tế (sandbox báo lỗi/không chạy được với lệnh CLI).

### 6.2 Step-by-Step Execution Visualizer (bài lập trình, tối đa 1 mỗi trang)

Bố cục 2 cột trong 1 khung `bg-slate-50 border rounded-2xl p-5`:

```
┌─────────────────────────────┬─────────────────────────────┐
│ MÃ NGUỒN THỰC THI            │ TRẠNG THÁI BIẾN TRONG RAM    │
│  từng dòng có id viz-line-N  │  mỗi biến 1 dòng, giá trị    │
│  dòng đang chạy: highlight   │  đổi màu xanh emerald khi    │
│  amber + border trái         │  vừa cập nhật rồi fade về    │
├─────────────────────────────┴─────────────────────────────┤
│ [◀ Bước trước] [Tiếp theo ▶] [↺ Đặt lại]   [Tự động chạy]  │
├─────────────────────────────────────────────────────────┤
│ NHẬT KÝ THỰC THI (terminal, tích lũy log từng bước đã qua) │
└─────────────────────────────────────────────────────────┘
```

- Dữ liệu từng bước nạp qua biến JS `window.vizSteps` (mảng object `{line, ram: {...}, log, badge}`)
  — line trỏ đúng `id="viz-line-N"` tương ứng dòng code.
- Nút "Tự động chạy" tự động next từng bước cách nhau 1.8s, đổi label "Tạm dừng" khi đang chạy.
- Badge trạng thái góc trên-phải code (`#viz-step-badge`): "Sẵn sàng" (mặc định) → "Bước N/Tổng".

### 6.3 Self-Test Quiz (Section 5)

- Đúng 2 câu trắc nghiệm (KHÔNG phải tự luận như bản PDF cũ — trắc nghiệm cho phép chấm/giải thích
  tức thời tự động trên trình duyệt).
- Mỗi câu: số thứ tự badge tròn xám, nội dung câu hỏi neo THẲNG vào ví dụ/tình huống cụ thể đã học
  trong bài (không hỏi lý thuyết trừu tượng chung chung), 4 lựa chọn `A-D` dạng radio.
- Bấm "Nộp bài" → chấm client-side, mỗi câu hiện khối giải thích màu theo kết quả (xanh emerald =
  đúng, đỏ rose = sai kèm đáp án đúng, vàng amber = chưa chọn), cuối cùng hiện tổng điểm `N/Tổng`.
  Có nút "Làm lại" reset toàn bộ.
- 3 mức độ câu hỏi khuyến nghị (kế thừa tinh thần chuẩn cũ): (1) hiểu bản chất/dự đoán kết quả với
  input cho trước, (2) vận dụng — đổi tham số, dự đoán kết quả mới, (3) suy luận ngược/phân tích
  lỗi — cho kết quả/lỗi, hỏi nguyên nhân hoặc điều kiện đầu vào.

### 6.4 Sơ đồ SVG minh họa (Section 1, và tùy chọn ở nơi khác)

- Tự vẽ bằng SVG (KHÔNG dùng ảnh raster generic không liên quan bài học), bố cục 3 khối ngang nối
  bằng mũi tên có nhãn hành động (vd "Nạp dữ liệu", "Xuất kết quả"):
  1. **Khối trái** (nền `#f8fafc`, header đen `#0f172a`): Input/dữ liệu đầu vào của kịch bản.
  2. **Khối giữa** (nền `#f0f9ff`, header xanh dương `#0284c7`): mô phỏng đúng cú pháp/cơ chế đang
     dạy — có thể nhúng 1 đoạn code rút gọn dạng "code trong khối màu tối" để trực quan.
  3. **Khối phải** (nền `#faf5ff`, header tím `#7e22ce`): Output/kết quả xử lý.
- `class="rikkei-diagram"` (đảm bảo responsive, `max-width:100%`), có chú thích "Hình X.Y: mô tả..." ngay dưới.
- Trang do pipeline dựng đặt chú thích bằng một đoạn in nghiêng; trang dựng tay dùng
  `<figure class="my-6 text-center max-w-[900px] mx-auto">` và `<figcaption>`.

---

## 7. Thiết kế "Bài toán" (Problem Design Guidelines)

1. **Một kịch bản nghiệp vụ, nhiều bài toán con**: chọn 1 bối cảnh doanh nghiệp cụ thể cho toàn bài
   (không đổi giữa các section), rồi chia thành các bài toán con nhỏ tương ứng từng mục cú pháp/ví
   dụ — mỗi bài toán con nêu trong khối "Yêu cầu bài toán" (sky-box) ngay trước khối mã liên quan
   (Mục 2 là mã tĩnh, Mục 3 là khung chạy khi công nghệ chạy được).
2. **Số liệu cụ thể, không trừu tượng**: bài toán phải có số liệu/tên riêng thực tế (vd "5 sản
   phẩm", "mã voucher 'SUPER2024'"), không dùng biến chung chung `a, b, x, y, temp`.
3. **Domain phải khớp Domain SSOT của Session** (nếu hệ thống đã ấn định domain thống nhất cho
   session qua `core.domain_knowledge.get_domain_for_session()`, bài đọc PHẢI dùng đúng domain đó
   — không tự bịa domain khác biệt với các tài nguyên khác cùng session).
4. **Phạm vi kiến thức (Scope Boundary)**: bài toán chỉ được dùng cú pháp/khái niệm đã học tính đến
   lesson hiện tại — tuyệt đối không dùng trước cú pháp của lesson/session sau (kiểm tra qua
   `allowed_scope`/`forbidden_scope`).
5. **Tính giải quyết được trọn vẹn**: bài toán ở Section 1 (đặt vấn đề) phải được GIẢI QUYẾT THỰC
   SỰ bằng 1 trong các ví dụ ở Section 3 — không đặt vấn đề rồi bỏ lửng.

---

## 8. Văn phong & Ngôn ngữ

- 100% tiếng Việt có dấu chuẩn sản xuất, văn phong đối thoại gần gũi (không hàn lâm khô cứng), giữ
  thuật ngữ kỹ thuật bằng tiếng Anh khi là tên hàm/từ khóa (`for`, `range()`, `range`).
- Nghiêm cấm: emoji dạng text, thẻ ngoặc vuông kiểu [NOTE], tiêu đề/nút/huy hiệu viết HOA toàn bộ, và
  từ ngữ sáo rỗng kiểu AI. Danh sách từ cấm nằm ở MỘT nơi duy nhất, `core/harness/text_rules.py` (`BANNED_WORDS`,
  `BANNED_PHRASES`); validator, cổng và prompt cùng đọc từ đó, bài chứa từ cấm bị từ chối.
- Tiêu đề bài học (H1) phải là tên chủ đề THUẦN TÚY, không chứa tiền tố "Session XX -"/"Lesson YY -".

---

## 9. Checklist tuân thủ (dùng để tự kiểm tra trước khi coi 1 bài đọc là đạt chuẩn)

- [ ] Đúng 5 section theo bảng mục 2, đủ `id="section-N"`.
- [ ] Toàn bài dùng đúng 1 kịch bản nghiệp vụ thống nhất, khớp Domain SSOT của session.
- [ ] Section 1 có tiêu đề tổng quát, tình huống cụ thể; hình minh họa (nếu dựng được) có chú thích.
- [ ] Section 2: mỗi mục con 2.1–2.3 có đoạn giải thích và một minh họa (khối mã tĩnh, bảng hoặc sơ đồ), không có
      khung chạy (bài dựng tay được đặt 1 trong 3 khung chạy ở đây); cả trang tối đa 1 mô phỏng (2.4 hoặc cuối Section 3).
- [ ] Section 3: đủ 3 ví dụ tiến triển độ khó (có câu "Áp dụng mục 2.x" và hộp "Yêu cầu bài toán"), giải quyết trọn vẹn bài toán Section 1.
- [ ] Section 4: đủ 4.1 + 1 hoặc 2 lỗi, mỗi lỗi có Tình huống, mã sai (môn có mã), Chạy thử, Vì sao, Cách sửa.
- [ ] Section 5: link tham khảo chính thức (URL thật) + khối "Học cùng AI" + đúng 2 câu self-test trắc nghiệm neo vào ví dụ thật.
- [ ] Lesson đầu môn: có khối "Định hướng môn học" trước Mục 1; lesson khác không có.
- [ ] Văn bản không tính mã 1.000–1.300 từ, trần 1.400 (lesson đầu môn 1.700); thời lượng ≤ 15 phút (lesson đầu môn 16); tối đa 3 khung chạy, 1 mô phỏng.
- [ ] `engine_type` sandbox chọn đúng theo tech_stack (Pyodide/JS Worker/AlaSQL/không sandbox cho CLI).
- [ ] Không vi phạm Zero-italic policy, không dùng AI cliché, không lộ prefix "Session/Lesson" ở H1.
- [ ] Không dùng cú pháp/khái niệm vượt phạm vi đã học (scope boundary).

Người duyệt xét thêm (lời nhắc sinh bài yêu cầu, bộ kiểm không bắt, không phải điều kiện đạt): khung "Yêu cầu bài
toán" và danh sách giải nghĩa cú pháp ở mỗi mục con Section 2; bảng quyết định 4.2 trong Section 4.
