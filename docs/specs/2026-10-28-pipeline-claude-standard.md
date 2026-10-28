# Đồng bộ pipeline Gemini với chuẩn Claude (bài tập, quiz session, slide, bài đọc)

Quyết định của người duyệt (2026-10-28):

| Tài nguyên | Chuẩn | Ghi chú |
|---|---|---|
| Bài đọc | Chuẩn CTDL hiện có (cổng `reading` hiện đạt) | Không đổi |
| Slide (html, pptx) | Chuẩn Claude (khung `slides_frame.html`, cổng `slide_html`) | Đã làm, xem commit frame-deck |
| Quiz session | Chuẩn Claude (md + xlsx mỗi bộ, cổng `quiz_session`) | Còn thiếu md; session đầu không có bộ đầu giờ |
| Bài tập | Chuẩn Claude (cổng `exercise`) nhưng số lượng gấp 3: 15 bài theo cấp độ + 1 bài tổng hợp trên lớp + 1 bài hệ thống kiến thức bằng mindmap | Còn lại toàn bộ |

## 1. Hợp đồng bài tập (một buổi)

```
Bài tập/
  <N>_<cấp>_<k>_<slug>/            N = 1..15
    de_bai_bai_tap.md              đúng 5 tiêu đề `### `, 350-700 từ (ngoài khối mã), không emoji/từ cấm
    tieu_chi_cham_diem_ai.md
    starter/                       dự án chạy được; test của starter PHẢI còn test chưa đạt
  16_tong_hop_..._tren_lop/        bài tổng hợp trên lớp (giảng viên làm mẫu): chỉ cần đề + tiêu chí chấm
  17_tong_hop_..._mindmap/         bài hệ thống kiến thức bằng mindmap: chỉ cần đề + tiêu chí chấm
  tai_lieu_giang_vien/
    dap_an_mau/bai_<N>/            đáp án mẫu; test đạt 100%
    huong_dan_bai_<N>.md
  tieu_chi_danh_gia.md             (giữ nguyên như hiện nay)
```

Cấp độ theo `skills/exercise_generator/SKILL.md`: 1-6 cơ bản (đọc mã cũ có lỗi, tìm lỗi logic), 7-9 nâng cao, 10-12 phân tích (>= 2 giải pháp, so sánh đánh đổi), 13-15 sáng tạo (yêu cầu mở).

### Dự án Python (môn `python/*`)
- Bộ chạy: `pytest` (`python -m pytest`, cwd = thư mục dự án để mô-đun import được bằng tên thường).
- Nhận dạng: không có `package.json` vitest, không có `tests.html`; có `tests/test_*.py` hoặc `test_*.py` ở gốc dự án.
- Starter cơ bản (1-6): mã cũ có lỗi + test (một phần test đỏ). Starter nâng cao/phân tích/sáng tạo (7-15): khung hàm (`raise NotImplementedError`) + test.
- Định danh tiếng Anh, thụt lề 4 khoảng trắng, chú thích tiếng Việt có dấu (chuẩn `core/code_style.py`).
- Không dùng cấu trúc ngoài `allowed_scope` của buổi (cổng `skills/exercise_generator` mục 8).

## 2. Hợp đồng quiz session
- Mỗi bộ gồm đúng 1 tệp `.md` và 1 tệp `.xlsx` (cổng `quiz_session` hiện có, 45 câu).
- Buổi đầu tiên của môn (không có bài trước): chỉ sinh bộ cuối giờ.
- Các buổi sau: cả đầu giờ và cuối giờ.

## 3. Quy trình sinh có vòng nghiệm thu
Sinh -> chạy cổng `core.harness` tương ứng -> trả lỗi cụ thể cho model -> thử lại (tối đa 3 lần) -> hết lượt thì đánh dấu "cần duyệt tay" và báo cáo, không xuất bản im lặng.

## 4. Thứ tự làm
1. Bộ chạy pytest + nhận dạng dự án Python + luật cho bài 16/17 trong cổng `exercise`.
2. Quiz session: ghi md đúng chuẩn, bỏ bộ đầu giờ ở buổi đầu.
3. Bộ sinh gói bài tập 1-15 (đề, tiêu chí, starter, đáp án, hướng dẫn) có vòng nghiệm thu.
4. Bài 16 và 17 theo hợp đồng trên.
5. Runbook cho Antigravity.
