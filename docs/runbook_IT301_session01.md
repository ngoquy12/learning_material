# Runbook: sinh tài nguyên IT-301 (Cấu trúc dữ liệu và giải thuật I), Session 01, trên Antigravity

> Tài liệu của cách làm cũ (`main.py` và Gemini). Cách làm hiện nay: agent tự viết học liệu từ PM theo `goi_ky_nang_hoc_lieu/skills/course_from_pm/SKILL.md`.
>
> Phần đợt 1 (bài đọc, câu hỏi bài đọc, quiz lesson, quiz buổi) theo chuẩn KS26. Slide, lab và bài tập về nhà vẫn theo chuẩn cũ cho tới khi xong đợt 2 và 3: chỉ chạy trên bản sao của môn.
> Môn còn thư mục tên cũ thì lệnh sinh và lệnh kiểm dừng: trên bản sao, chạy `python scripts/migrate_course_to_ks26.py "<thư mục môn>"` để xem trước, rồi thêm `--apply` (`--undo` để trả lại).

Mục tiêu: sinh đủ tài nguyên Session 01 bằng pipeline của dự án (Gemini qua proxy cục bộ), kiểm bằng `core.harness`, báo kết quả cho người duyệt. Agent chỉ chạy lệnh và báo cáo, không sửa mã nguồn.

## 0. Hiện trạng (khi bàn giao)

- PM của agent: `output/pms/Cấu_trúc_dữ_liệu_và_giải_thuật_I/PM_IT301_CTDL_GT_I.xlsx` (26 session, dựng từ PM thô KS26 bằng `--import-pm`).
- Session 01 = 4 lesson lý thuyết: L01 Giới thiệu môn học và vai trò của thuật toán (lesson đầu môn: bài đọc thường cộng khối "Định hướng môn học"), L02 Đếm số bước và ký hiệu Big-O, L03 Nhận diện độ phức tạp thời gian từ code, L04 Độ phức tạp không gian.
- Giai đoạn A và B đã chạy trên Antigravity: Lesson 01-04 đều có bài đọc và quiz lesson đạt cổng của THỜI ĐIỂM ĐÓ. Sau đó pipeline được thống nhất với skill (cổng bài đọc, quiz, slide, bài tập, bài thực hành siết chặt hơn: từ cấm mở rộng như "làm chủ", quiz không được trỏ về bài đọc, bài đọc phải có liên kết tham khảo ở Mục 5...). Vì vậy hãy chạy mục "Kiểm lại 4 lesson" ngay dưới đây TRƯỚC khi sinh tài nguyên cấp session.
- Các tài nguyên cấp session hiện có trong output (bài giảng trên lớp, bài tập, quiz session, `practical_lab.*` cũ trong thư mục lesson) là bản cũ, sai chuẩn mới; Giai đoạn C/D/E/F sinh lại. Bài thực hành giờ là MỘT `lab_guide.md` cho cả buổi (thư mục `Bài thực hành` cấp buổi), không còn `practical_lab.*` theo lesson.
- Đặc tả theo dõi: `output/pms/Cấu_trúc_dữ_liệu_và_giải_thuật_I/course_spec.yaml`.

## 1. Điều kiện trước khi chạy

1. Mở thư mục gốc `D:\Rikkei Education\Elearning_Agent\Learning-Material` (nhánh `main`). Không mở worktree.
2. Đóng Excel nếu đang mở file PM (file khóa `~$PM_IT301...xlsx` làm đọc PM lỗi).
3. Proxy Gemini của Antigravity phải chạy ở `127.0.0.1:8045`. `.env` đã có `GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_BASE_URL`. Không đổi model, không thêm key khác.
4. Terminal PowerShell, đặt mã hóa trước mọi lệnh Python: `$env:PYTHONIOENCODING = "utf-8"`.

Kiểm tra proxy (mong đợi in `200`):

```powershell
curl.exe -s -o NUL -w "%{http_code}" http://127.0.0.1:8045/v1/models
```

## 2. Các lệnh (chạy theo thứ tự, mỗi giai đoạn xong và kiểm đạt mới sang giai đoạn sau)

Biến dùng chung (dán một lần cho mỗi phiên terminal):

```powershell
$env:PYTHONIOENCODING = "utf-8"
$PM = "output/pms/Cấu_trúc_dữ_liệu_và_giải_thuật_I/PM_IT301_CTDL_GT_I.xlsx"
$S1 = "output/pms/Cấu_trúc_dữ_liệu_và_giải_thuật_I/Session 01 - Tổng quan CTDL va GT và Phân tích độ phức tạp"
$SPEC = "output/pms/Cấu_trúc_dữ_liệu_và_giải_thuật_I/course_spec.yaml"
```

### Kiểm lại 4 lesson (bắt buộc, vài phút, không gọi model)

```powershell
foreach ($n in 1..4) { python -m core.harness verify (Get-ChildItem "$S1" -Directory | Where-Object { $_.Name -like "Lesson 0$n*" }).FullName }
```

Mỗi lesson phải `pass` ở cả `reading` và `quiz_lesson`. Lesson nào `fail`: ghi tên lesson và thông báo lỗi, rồi sinh lại CHỈ lesson đó bằng lệnh của Giai đoạn A (đổi số `--lesson`). Cả bốn lesson đều có thể phải sinh lại: bài đọc Lesson 01 từng có từ cấm "làm chủ", và phản hồi quiz các lesson từng có chỗ trỏ "Mục N" của bài đọc.

### Giai đoạn A: Lesson 01 (chạy lại, khoảng 30 phút)

```powershell
python main.py --pm $PM --session "Session 01" --lesson 1 --parts html,quiz --tech-stack "python/core" --domain none --force --approve-pm
```

Cờ `--lesson` chỉ chạy lesson được chọn và KHÔNG sinh tài nguyên cấp session. Log mong đợi: dòng `Chế độ domain: none`, `0 BLOCKER` ở cổng tiên quyết, và bài đọc Lesson 01 (lesson đầu môn) có khối "Định hướng môn học" trước Mục 1.

Kiểm:

```powershell
python -m core.harness verify "$S1/Lesson 01 - Giới thiệu môn học và vai trò của thuật toán"
```

Đạt khi: bài đọc không báo "quá dài", quiz lesson `pass`. Nếu bài đọc vẫn vượt trần (lesson đầu môn 1.700 từ văn bản không tính mã) sau 3 lần thử, pipeline in `[CẢNH BÁO TỪ PM]` và vẫn xuất bản bản cuối: ghi lại số từ và báo người duyệt, không tự sửa mã.

### Giai đoạn B: Lesson 02, 03, 04 (khoảng 30 phút mỗi lesson)

Bản Lesson 02-04 cũ đặt tên biến bằng tiếng Việt (sai chuẩn mã nguồn mới), nên Giai đoạn B chạy với `--force` để sinh lại. Chỉ ảnh hưởng thư mục của môn IT-301. Giai đoạn C không dùng `--force`.

```powershell
python main.py --pm $PM --session "Session 01" --lesson 2,3,4 --parts html,quiz --tech-stack "python/core" --domain none --force --approve-pm
```

Kiểm từng lesson bằng `core.harness verify` như trên (đổi tên thư mục Lesson). Cả ba đều phải: bài đọc 1.000–1.300 từ văn bản không tính mã (trần 1.400), quiz lesson 5 câu `pass`. Lesson 02-04 là bài lập trình nên bài đọc cần có mô phỏng và code; Lesson 01 (bài giới thiệu) có hay không mô phỏng đều được.

### Giai đoạn C: toàn bộ tài nguyên cấp session (lâu nhất)

Chạy khi Giai đoạn A và B đã đạt. Đây là lệnh gộp của Giai đoạn D (bài giảng trên lớp + slide), E (bài tập, quiz session) và F (bài thực hành). KHÔNG dùng `--force`: `--force` sinh lại cả bốn lesson vừa đạt; không có nó pipeline dùng lại các lesson đã lưu trạng thái `PUBLISHED`.

```powershell
python main.py --pm $PM --session "Session 01" --parts practical_lab,homework,quiz,slide --tech-stack "python/core" --domain none --approve-pm
```

Sinh: bài thực hành (`lab_guide.md` cho cả buổi), bộ bài tập (15 + 1, mỗi bài 1-15 là gói có starter, đáp án mẫu, hướng dẫn), quiz session (buổi đầu chỉ có bộ cuối giờ), slide bài giảng và bài giảng trên lớp. Chạy xong, thực hiện các lệnh kiểm của Giai đoạn D, E và F (mỗi giai đoạn có mục "Kiểm"), rồi cập nhật đặc tả ở dưới. Nếu chỉ cần sinh lại một nhóm, dùng Giai đoạn D, E hoặc F thay vì C.

Sau cùng, cập nhật đặc tả để thấy thêm các tài nguyên cấp session và xem toàn cảnh:

```powershell
python -m core.harness init "output/pms/Cấu_trúc_dữ_liệu_và_giải_thuật_I" --force
python -m core.harness status $SPEC
python -m core.harness verify $S1
```

### Giai đoạn D: chỉ sinh lại Bài giảng trên lớp (slides.html)

Điều kiện: Giai đoạn A và B đã xong và đạt (slide dựng từ bài đọc đã duyệt; bài đọc cũ còn tên biến tiếng Việt sẽ kéo slide sai theo). Không dùng `--force` ở giai đoạn này: `--force` sinh lại cả bài học.

```powershell
python main.py --pm $PM --session "Session 01" --parts slide --tech-stack "python/core" --domain none --approve-pm
```

`--parts slide` bỏ qua bài tập, quiz; bài học đã có checkpoint được dùng lại. Lệnh chạy hai bước theo thứ tự: (1) Slide bài giảng: sinh `.pptx` và `outline_bai_giang.md`, code trong outline phải đặt tên bằng tiếng Anh, sai thì tự sinh lại tối đa 2 lần; (2) Bài giảng trên lớp: dựng `slides.html` từ outline trên khung `skills/slide_html/reference/slides_frame.html`. Log mong đợi: dòng `[Frame Deck Compiler] Đã dựng N slide trên khung slides_frame.html`. Nếu thấy cảnh báo `slides.html chỉ là bản dashboard Visualizer` nghĩa là bước (1) lỗi: báo người duyệt, không tự sửa.

Kiểm (cả hai lệnh phải đạt):

```powershell
python -m core.harness verify "$S1/Bài giảng trên lớp" --runtime
Get-Content "$S1/Slide bài giảng/slide_deck_review_report.md"
```

Đạt khi: `slide_html` pass (không tràn khung ở 1366x768, 1920x1080, 1280x720, không còn tên biến tiếng Việt, 15-20 slide) và báo cáo `slide_deck_review_report.md` không ghi `REJECTED`. Exit 2 nghĩa là thiếu Playwright/Chrome: nêu tên công cụ thiếu, không coi là đã kiểm.

### Giai đoạn E: sinh lại Bài tập (15 + 1) và Quiz session theo chuẩn Claude

Điều kiện: Giai đoạn A và B đã xong (bài tập và quiz bám bài đọc đã duyệt). Môn IT-301 là Python nên mỗi bài 1-15 là một gói đầy đủ: `de_bai_bai_tap.md` (đúng 5 tiêu đề `###`), `tieu_chi_cham_diem_ai.md`, `starter/` có test, đáp án mẫu và hướng dẫn giảng viên nằm ở `Bài tập/tai_lieu_giang_vien/`. Bài 16 (tổng hợp trên lớp) chỉ cần đề và tiêu chí chấm. Session 01 là buổi lý thuyết đầu tiên nên Quiz session chỉ có bộ cuối giờ (md + xlsx).

```powershell
python main.py --pm $PM --session "Session 01" --parts homework,quiz --tech-stack "python/core" --domain none --approve-pm
```

Không dùng `--force`. Bộ quiz buổi đã có nội dung được giữ nguyên; muốn sinh lại thì chuyển thư mục `exit_quiz` cũ ra ngoài môn trước. Lệnh gọi Gemini tối đa khoảng 45 lần cho bài tập (mỗi bài thử tối đa 3 lần) cộng quiz session; ghi lại thời gian. Mỗi gói được nghiệm thu bằng cổng thật trước khi xuất bản: đáp án mẫu phải đạt 100% test, starter còn test chưa đạt. Bài nào hết 3 lần vẫn chưa đạt được giữ lại và ghi vào `Bài tập/tai_lieu_giang_vien/can_duyet_tay.md`.

Kiểm (cả hai lệnh phải đạt; `--runtime` chạy pytest thật):

```powershell
python -m core.harness verify "$S1/Bài tập" --kind exercise --runtime
python -m core.harness verify "$S1/exit_quiz" --kind quiz_session
Get-Content "$S1/Bài tập/tai_lieu_giang_vien/can_duyet_tay.md" -ErrorAction SilentlyContinue
```

Đạt khi: 16 thư mục bài tập đều pass (bài 1-15 có starter, đáp án mẫu, hướng dẫn; bài 16 có đề và tiêu chí), quiz session pass với đúng một bộ cuối giờ, và không có `can_duyet_tay.md` (hoặc có thì báo người duyệt, không tự sửa). Exit 2 là thiếu công cụ (ví dụ pytest): nêu tên công cụ thiếu, không coi là đã kiểm.

### Giai đoạn F: chỉ sinh lại Bài thực hành (`lab_guide.md`)

Điều kiện: Giai đoạn A và B đã đạt (lab bám các bài đọc đã xong để tên hàm, dữ liệu, thông báo khớp bài đọc).

```powershell
python main.py --pm $PM --session "Session 01" --parts practical_lab --tech-stack "python/core" --domain none --approve-pm
```

Không dùng `--force`. Bước này đứng sau bài giảng trên lớp và trước quiz session; kết quả là `Bài thực hành/lab_guide.md` cấp buổi (3-6 Lab, tổng thời lượng do mã tính, có `## Tổng kết` và `## Rubric`). Sinh theo từng phần và chỉ sinh lại phần lỗi, tối đa 3 lần; hết lượt thì giữ bản nháp kèm `can_duyet_tay.md`. Chưa có bước chạy thật mã của lab để đối chiếu "Kết quả mong đợi": người duyệt cần chạy thử tay các Lab.

Kiểm:

```powershell
python -m core.harness verify "$S1/Bài thực hành" --kind lab
Get-Content "$S1/Bài thực hành/can_duyet_tay.md" -ErrorAction SilentlyContinue
```

Đạt khi cổng `lab` pass (mọi mục `## Lab N - ... (K phút)` có "Kết quả mong đợi", có `## Tổng kết` và `## Rubric`) và không có `can_duyet_tay.md`.

## 3. Theo dõi tiến độ

```powershell
python -m core.harness status $SPEC      # đếm done/failed/missing, ghi storage/harness/...
python -m core.harness next $SPEC        # liệt kê nhiệm vụ sẵn sàng làm, kèm skill và lệnh kiểm
```

Tệp giữ chỗ chưa sinh hiển thị `failed`/`missing`: bình thường cho tới khi sinh xong.

## 4. Xử lý sự cố thường gặp

| Hiện tượng trong log | Ý nghĩa và cách xử lý |
|---|---|
| `Fallback ... 'gemini-3.1-pro' không dùng được (HTTP 503)` | Bình thường, pipeline tự chuyển sang `gemini-3.8-flash-high`. |
| `Request timed out` rồi `Retrying` | Lời gọi Gemini quá 300 giây, tự thử lại tối đa 4 lần. Chờ, không dừng. |
| `[PM CHƯA ĐẠT CHUẨN TUẦN TỰ] ... BLOCKER` | Chỉ lesson của buổi giữ vi phạm bị dừng (dòng `[Tiên quyết]` nêu tên các buổi), buổi khác vẫn chạy. Dừng ở buổi đó, mở `prerequisite_report.md` cạnh PM, gửi nội dung cho người duyệt. Không sửa mã để vượt qua. |
| `Bài đọc quá dài (đang N từ ...)` lặp 3 lần | Pipeline hết lượt thử và xuất bản bản cuối kèm cảnh báo. Ghi số từ, báo người duyệt. |
| `REJECTED (Quiz Referral Audit failed)` | Quiz tự sinh lại; chỉ báo nếu lần cuối vẫn lỗi. |
| `WinError 123`/lỗi đường dẫn dài | Báo ngay, kèm tên thư mục. |
| `Mã nguồn đặt tên biến/hàm bằng tiếng Việt: ...` | Chuẩn mã nguồn (core/code_style.py): định danh phải bằng tiếng Anh. Bài đọc tự được sinh lại; nếu hết lượt thử vẫn lỗi, ghi tên định danh và báo người duyệt. |
| Lệnh chạy lại sau khi bị ngắt | Chạy lại đúng lệnh cũ (không `--force`); pipeline dùng lại những gì có thể, xem log để biết lesson nào bị sinh lại. |

## 5. Quy tắc cho agent chạy lệnh

- Chỉ ghi vào `output/` và `storage/`. Không sửa `agents/`, `core/`, `cli/`, `templates/`, `skills/`, `.env`.
- Không đổi model, không thêm API key, không `git push`, không `git commit`.
- Gặp lỗi không nằm trong bảng trên: dừng, chép nguyên văn 30 dòng log cuối vào báo cáo, không tự vá.
- Sau mỗi giai đoạn: chạy `core.harness verify`, báo cáo gồm (1) lệnh đã chạy, (2) thời gian, (3) kết quả `pass/fail`, (4) số từ từng bài đọc, (5) cảnh báo `[CẢNH BÁO TỪ PM]` nếu có, (6) đường dẫn thư mục kết quả.

## 6. Prompt dán vào Antigravity

```text
Bạn là agent vận hành pipeline học liệu trong thư mục D:\Rikkei Education\Elearning_Agent\Learning-Material (nhánh main). Nhiệm vụ: sinh tài nguyên Session 01 của môn IT-301 theo docs/runbook_IT301_session01.md.

Đọc kỹ file docs/runbook_IT301_session01.md rồi làm đúng theo các mục 1, 2, 3, 4, 5. Chạy lần lượt Giai đoạn A, B, C. Sau mỗi giai đoạn chạy python -m core.harness verify và dừng lại báo cáo cho tôi theo mẫu ở mục 5 trước khi sang giai đoạn tiếp theo; chỉ sang giai đoạn sau khi tôi nói "tiếp".

Ràng buộc: chỉ ghi vào output/ và storage/; không sửa mã nguồn, không đổi model, không commit hay push. Gặp lỗi ngoài bảng ở mục 4 thì dừng và báo nguyên văn log, không tự sửa.

Bắt đầu bằng mục 1 (kiểm tra điều kiện) rồi Giai đoạn A.
```

## 7. Prompt dán vào Antigravity: chỉ chạy lại Bài giảng trên lớp

```text
Bạn là agent vận hành pipeline học liệu trong thư mục D:\Rikkei Education\Elearning_Agent\Learning-Material (nhánh main). Nhiệm vụ: sinh lại Bài giảng trên lớp (slides.html) của Session 01 môn IT-301 theo docs/runbook_IT301_session01.md, mục "Giai đoạn D".

Làm đúng mục 1 (kiểm tra điều kiện), các biến dùng chung ở mục 2, rồi Giai đoạn D. Chỉ chạy lệnh trong Giai đoạn D; không thêm --force, không chạy Giai đoạn A, B, C. Trước khi chạy, mở output/pms/Cấu_trúc_dữ_liệu_và_giải_thuật_I và xác nhận Lesson 01-04 đều có reading/reading.html; thiếu thì dừng và báo.

Sau khi chạy: chạy hai lệnh kiểm trong Giai đoạn D, rồi báo cáo theo mục 5 (lệnh đã chạy, thời gian, pass/fail của slide_html, số slide, nội dung slide_deck_review_report.md, đường dẫn thư mục kết quả). Gặp lỗi ngoài bảng ở mục 4 thì dừng và báo nguyên văn 30 dòng log cuối, không tự sửa.

Ràng buộc: chỉ ghi vào output/ và storage/; không sửa mã nguồn, không đổi model, không commit hay push.
```

## 8. Prompt dán vào Antigravity: sinh lại Bài tập và Quiz session

```text
Bạn là agent vận hành pipeline học liệu trong thư mục D:\Rikkei Education\Elearning_Agent\Learning-Material (nhánh main). Nhiệm vụ: sinh lại Bài tập (15 bài + bài tổng hợp trên lớp) và Quiz session của Session 01 môn IT-301 theo docs/runbook_IT301_session01.md, mục "Giai đoạn E".

Làm đúng mục 1 (kiểm tra điều kiện), các biến dùng chung ở mục 2, rồi Giai đoạn E. Chỉ chạy lệnh trong Giai đoạn E; không thêm --force, không chạy Giai đoạn A, B, C, D. Trước khi chạy, xác nhận Lesson 01-04 đều có reading/reading.html; thiếu thì dừng và báo.

Sau khi chạy: chạy các lệnh kiểm trong Giai đoạn E, rồi báo cáo theo mục 5 (lệnh đã chạy, thời gian, pass/fail từng cổng, số thư mục bài tập pass, nội dung can_duyet_tay.md nếu có, đường dẫn thư mục kết quả). Gặp lỗi ngoài bảng ở mục 4 thì dừng và báo nguyên văn 30 dòng log cuối, không tự sửa.

Ràng buộc: chỉ ghi vào output/ và storage/; không sửa mã nguồn, không đổi model, không commit hay push.
```

## 9. Prompt dán vào Antigravity: kiểm lại 4 lesson, rồi sinh toàn bộ tài nguyên cấp session

```text
Bạn là agent vận hành pipeline học liệu trong thư mục D:\Rikkei Education\Elearning_Agent\Learning-Material (nhánh main). Trước khi làm, chạy `git log --oneline -3` và báo cho tôi hai commit trên cùng (để biết bạn đang ở bản mã mới nhất). Nhiệm vụ: sinh tài nguyên cấp session của Session 01 môn IT-301 theo docs/runbook_IT301_session01.md.

Bước 1: làm mục 1 (kiểm tra điều kiện) và biến dùng chung ở mục 2. Bước 2: chạy đúng mục "Kiểm lại 4 lesson". Nếu lesson nào fail, DỪNG, báo cho tôi tên lesson và nguyên văn thông báo lỗi, chờ tôi trả lời (tôi sẽ cho biết có sinh lại lesson đó bằng lệnh Giai đoạn A hay không). Nếu cả 4 lesson pass, làm Bước 3: chạy lệnh của Giai đoạn C (không --force). Bước 4: chạy các lệnh kiểm trong mục "Kiểm" của Giai đoạn D, E và F, rồi báo cáo theo mục 5 (lệnh đã chạy, thời gian, pass/fail từng cổng, số thư mục bài tập pass, nội dung các tệp can_duyet_tay.md nếu có, nội dung slide_deck_review_report.md, đường dẫn thư mục kết quả).

Gặp lỗi ngoài bảng ở mục 4 thì dừng và báo nguyên văn 30 dòng log cuối, không tự sửa. Ràng buộc: chỉ ghi vào output/ và storage/; không sửa mã nguồn, không đổi model, không commit hay push.
```

