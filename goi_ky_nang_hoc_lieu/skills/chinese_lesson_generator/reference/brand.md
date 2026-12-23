# Thương hiệu Rikkei Education trong học liệu tiếng Trung

Nguồn: `docs/ks26/KS26_DESIGN_SYSTEM.md` (hệ thiết kế đã chốt) và `templates/html/reading.html`. Bộ skill KHÔNG tự đặt màu hay logo: `scripts/build_reading.py` giữ khung này, tác tử chỉ viết nội dung. Đổi một token thì sửa ở `build_reading.py` (hằng `CSS`), ở `docs/ks26/KS26_DESIGN_SYSTEM.md` và ghi vào `CHANGELOG_KS26.md`.

## Token

| Token | Giá trị | Dùng cho |
|---|---|---|
| Đỏ thương hiệu | `#be111c` | chữ nhấn, nhãn, thanh tiến độ, pinyin, đường nét thanh điệu |
| Đỏ đậm | `#90000a` | trạng thái rê chuột đậm |
| Đỏ nhạt | `#fbe9e8`, viền `#f3c9c6` | hộp công thức, nút nghe khi rê chuột, mục đang mở |
| Nền trang | `#fffdfc` | nền mọi trang |
| Panel | `#f7f4f3` | hộp mục tiêu, mục lục, tiêu đề cột bảng |
| Đường kẻ | `#e7dfde` | viền thẻ, bảng |
| Chữ phụ | `#706b70` | phụ đề, chú thích |
| Chữ | `#202024` thân bài, `#171719` tiêu đề | |
| Xanh | `#19704a` | kết quả đúng |

Callout dùng bốn sắc ngữ nghĩa nhạt, chữ tối: vàng nhạt cho `Lưu ý:`, hồng nhạt cho lỗi, lục nhạt cho điều tốt, lam nhạt cho mẹo.

## Chữ

- Tiêu đề: Space Grotesk 600–700, chữ khít (`letter-spacing` -0.02em). Thân bài: Inter 400–600. Nhãn nhỏ, tiêu đề cột bảng: JetBrains Mono, viết hoa chữ cái đầu bình thường (không dùng `text-transform: uppercase`).
- Chữ Hán: Noto Sans SC, rồi PingFang SC, rồi Microsoft YaHei. Mọi đoạn chữ Hán nằm trong `<span lang="zh-CN">` (script tự bọc).
- Cả bốn họ phông đều có bộ ký tự tiếng Việt hoặc chữ Hán tương ứng; khi không có mạng, trang vẫn đọc được bằng phông hệ thống.

## Thành phần nhận diện

1. Thanh đầu cố định cao 64px: logo Rikkei Education (nhúng base64 từ `assets/logo-rikkei.png`, nên hiện cả khi mở offline), vạch đứng mảnh, nhãn môn, thanh tiến độ đỏ 3px ở mép dưới.
2. Eyebrow: vạch đỏ 28px rồi nhãn nhỏ `HSK 1 (HSK 3.0) · Buổi N · Lesson NN`.
3. Tiêu đề h1 có chữ Hán tô đỏ đứng trước.
4. Hộp mục tiêu và hộp mục lục viền trái đỏ 3px, nền panel.
5. Bảng gọn, không kẻ dọc, bọc `overflow-x-auto`; thẻ hội thoại bo 14px, bóng nhẹ; công thức nền đỏ nhạt.
6. Từ 1100px: mục lục dính ở cột trái; dưới 1100px mục lục nằm trong thân bài.

## Cấm (theo hệ thiết kế và quy tắc dự án)

Chế độ tối (`prefers-color-scheme: dark`, lớp `dark:`), kính mờ trên nội dung, gradient trang trí, neon, nhấp nháy, emoji, `▶`, chữ viết hoa toàn bộ bằng CSS, ảnh có chữ thay cho sơ đồ SVG hoặc bảng. Người dùng bật "giảm chuyển động" thì không có chuyển động nào (khung chỉ dùng cuộn mượt và tắt khi được yêu cầu).

## Logo

Tệp `assets/logo-rikkei.png` là bản của `resources/logo-main.png`. Mẫu của repo còn dùng URL `https://rikkei.edu.vn/wp-content/uploads/2025/09/Logo.png`; `build_reading.py` chỉ rơi về URL này khi không đọc được tệp. Không đổi tỉ lệ, không đổi màu, không đặt logo trong ảnh minh họa.

## Phạm vi áp dụng

- Bài đọc: khung trên do `build_reading.py` áp.
- Xlsx và tệp Markdown của quiz, bài tập: không có khung hình ảnh; nội dung do mẫu import của LMS quyết định.
- Slide, dashboard, video của lesson tiếng Trung (nếu được yêu cầu): dùng skill `slide_html`, `classroom_lecture_generator`, `video_generator` với hệ KS26 cùng token trên.
