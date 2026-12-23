# Hệ thiết kế KS26 (slide, bài đọc, video)

Chốt ngày 2026-10-29 sau khi duyệt bộ học liệu Session 01 môn IT-301. Một hệ thiết kế dùng chung cho ba loại học liệu, để sinh viên thấy cùng một "giọng" hình ảnh dù đang xem slide trên lớp, đọc bài trên e-learning hay xem video.

Nguồn gốc: slide mẫu Session 05 API Gateway (người duyệt gửi), đổi màu thương hiệu sang đỏ Rikkei và thêm logo Rikkei Education.

## 1. Token

| Token | Giá trị | Dùng cho |
|---|---|---|
| Đỏ thương hiệu | `#be111c` | điểm nhấn, chữ nhấn trong tiêu đề, nhãn, thanh tiến độ, nút chính |
| Đỏ nhạt | `#fbe9e8` (panel-2), `#f3c9c6` (viền) | nền mã trong dòng, hộp "Ví dụ thực tiễn", ô đã đánh dấu |
| Nền trang | `#fffdfc` | nền mọi trang, mọi khung hình video |
| Panel | `#f7f4f3` | khung sơ đồ, hộp định nghĩa, hàng bảng khi rê chuột |
| Đường kẻ | `#e7dfde` | viền thẻ, đường kẻ bảng |
| Chữ phụ | `#706b70` | chú thích, tiêu đề cột bảng |
| Chữ | `#202024` (thân), `#171719` (mực, tiêu đề) | |
| Xanh | `#19704a` | kết quả đúng, số liệu "tốt" |
| Khung mã | nền `#171719`, thanh tiêu đề `#232227`; từ khóa `#ff8c8c`, chuỗi và số `#a9d6b9`, chú thích `#8d8d95`, tên hàm `#f6e3c8` | mọi khối mã ở cả ba loại học liệu |
| Bóng | `0 18px 50px rgba(35,21,20,.08)`; khi nổi bật `0 22px 54px rgba(73,19,18,.16)` | thẻ |

## 2. Phông chữ

- **Space Grotesk** 600–700 cho tiêu đề, chữ cách hơi khít (`letter-spacing` từ -0.02em đến -0.04em).
- **Inter** 400–600 cho thân bài.
- **JetBrains Mono** cho mã, nhãn nhỏ (eyebrow), tiêu đề cột bảng, bộ đếm.
- Cả ba đều có bộ ký tự tiếng Việt. Không dùng Montserrat nữa (lớp `font-montserrat` cũ được ánh xạ sang Space Grotesk).

## 3. Thành phần nhận diện

1. **Brandmark**: logo Rikkei Education (`https://qldt.rikkei.edu.vn/re-logo.png`), vạch đứng mảnh, nhãn môn học in hoa bằng JetBrains Mono màu đỏ.
2. **Eyebrow**: vạch đỏ 28px (video 48px) đứng trước nhãn nhỏ in hoa, giãn chữ 0.12–0.14em. Đứng trên mọi tiêu đề slide, tiêu đề bài đọc, tiêu đề cảnh video.
3. **Tiêu đề có chữ nhấn đỏ**: một cụm từ khóa trong tiêu đề tô đỏ (`<span class="accent">`).
4. **Số chương in mờ** cỡ lớn ở góc dưới phải (slide: số phần; video: số cảnh).
5. **Thanh tiến độ** mảnh màu đỏ ở mép trên.
6. **Khung mã tối** có thanh tiêu đề và ba chấm xám.
7. **Bảng gọn**: không kẻ dọc, tiêu đề cột in hoa nhỏ bằng mono màu xám, chỉ kẻ ngang.
8. **Hộp định nghĩa** (`.def`): viền trái đỏ 3px, nền panel, nhãn mono đỏ ("Định nghĩa", "Quy tắc", "Quy ước").
9. **Nhãn "Ví dụ thực tiễn"** (`.ex-tag`, `.def.ex`): viên thuốc đỏ chữ trắng, hoặc hộp nền đỏ nhạt. Bắt buộc trên slide bài giảng trên lớp cho mọi ví dụ.
10. **Thẻ**: bo 16–24px, viền đường kẻ, khi nổi bật đổi viền đỏ và tăng bóng; thẻ "nóng" (`.hot`) nền đỏ chữ trắng cho phương án cần chú ý.

## 4. Hiệu ứng

- Khối nội dung trượt lên và hiện dần lần lượt (khoảng 0.1 giây giữa các khối).
- Sơ đồ: nút bật ra (`back.out`), đường vẽ dần (`stroke-dashoffset`), thanh chạy ngang, chấm đỏ chạy lặp theo luồng dữ liệu. Chấm chỉ chạy khi slide vào khung.
- Không: kính mờ trên nội dung, gradient trang trí, neon, nhấp nháy, emoji, biểu tượng màu trang trí.
- Người dùng bật "giảm chuyển động" thì tắt mọi hiệu ứng, trang vẫn hiển thị đủ.

## 5. Áp dụng theo loại học liệu

| Học liệu | Cách áp | Tệp |
|---|---|---|
| Slide bài giảng trên lớp | Bắt đầu từ khung đã duyệt, chỉ thay các section và sơ đồ | `goi_ky_nang_hoc_lieu/skills/slide_html/reference/ks26_slide_frame.html`, ví dụ đầy đủ `goi_ky_nang_hoc_lieu/skills/slide_html/reference/vi_du_IT301_S01/slides.html` |
| Bài đọc | Bộ dựng `md_to_reading_html.py` tự áp; trang dựng tay thì chạy `apply_design.py` | `goi_ky_nang_hoc_lieu/skills/reading_generator/reference/ks26_design.css`, `goi_ky_nang_hoc_lieu/skills/reading_generator/scripts/apply_design.py` |
| Video | Bộ thành phần Remotion đã theo hệ này; `scenes.tsx` chỉ dùng `C.*` từ `theme.ts`, không viết mã màu tay | `goi_ky_nang_hoc_lieu/skills/video_generator/engine/src/lib/{theme.ts, ui.tsx, code.tsx, dsa.tsx}` |

Đổi một token thì đổi ở cả ba nơi trên cùng lúc, rồi ghi vào `CHANGELOG_KS26.md`.

## 6. Lỗi đã gặp

- Bỏ tệp màu của highlight.js thì khối `pre code.hljs` trở về `display: inline`, mỗi dòng mã bị vẽ riêng và nền dòng dưới đè lên dòng trên. `ks26_design.css` đặt lại `display: block`. Khi kiểm tra trang, phải nạp highlight.js thật, không dùng bản giả.
- Số chương bằng chữ số La Mã (I, II, III) in mờ cỡ lớn trông như các vạch đứng; dùng 01–04.
