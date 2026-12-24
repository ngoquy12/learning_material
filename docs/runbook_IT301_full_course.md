# Runbook: sinh toàn bộ tài nguyên môn IT-301 (Cấu trúc dữ liệu và giải thuật I) trên Antigravity

> Tài liệu của cách làm cũ (`main.py` và Gemini). Cách làm hiện nay: agent tự viết học liệu từ PM theo `goi_ky_nang_hoc_lieu/skills/course_from_pm/SKILL.md`.
>
> Phần đợt 1 (bài đọc, câu hỏi bài đọc, quiz lesson, quiz buổi) theo chuẩn KS26. Slide, lab và bài tập về nhà vẫn theo chuẩn cũ cho tới khi xong đợt 2 và 3: chỉ chạy trên bản sao của môn.
> Môn còn thư mục tên cũ thì lệnh sinh và lệnh kiểm dừng: trên bản sao, chạy `python scripts/migrate_course_to_ks26.py "<thư mục môn>"` để xem trước, rồi thêm `--apply` (`--undo` để trả lại).

Phạm vi: 26 session của PM `output/pms/Cấu_trúc_dữ_liệu_và_giải_thuật_I/PM_IT301_CTDL_GT_I.xlsx`. Runbook này thay cho việc chạy từng session lẻ; các chi tiết lệnh và xử lý sự cố của Session 01 nằm ở `docs/runbook_IT301_session01.md` (mục 1, 4, 5 vẫn áp dụng nguyên: điều kiện trước khi chạy, bảng sự cố, quy tắc cho agent).

## 1. Cấu trúc môn và nhánh xử lý

| Loại | Session | Nhánh pipeline | Tài nguyên sinh ra | Cổng kiểm của harness |
|---|---|---|---|---|
| Lý thuyết (11) | 01, 03, 05, 07, 09, 13, 15, 17, 19, 21, 23 | Mỗi buổi 4 lesson + tài nguyên cấp buổi | Bài đọc, câu hỏi bài đọc, quiz lesson; `lab_guide.md`, bộ bài tập 15 + 1, quiz session, slide (pptx + outline), bài giảng trên lớp | `reading`, `reading_questions`, `quiz_lesson`, `lab`, `exercise`, `quiz_session`, `slide_pptx`, `slide_html` |
| Thực hành (11) | 02, 04, 06, 08, 10, 14, 16, 18, 20, 22, 24 | `practice_agents` (cần `--parts` có `homework` hoặc `practical_lab`; mặc định `all` là đủ) | Bộ bài thực hành của buổi | CHƯA CÓ (harness xếp là `unknown`) |
| Mini project (2) | 11, 25 | `project_agents` (điều kiện `--parts` như buổi thực hành) | Đề và mẫu mini project | CHƯA CÓ |
| Hackathon (1) | 12 | `project_agents` (điều kiện `--parts` như buổi thực hành) | Đề hackathon | CHƯA CÓ |
| Project (1) | 26 | `project_agents` (điều kiện `--parts` như buổi thực hành) | Mẫu project (đề tài chưa chốt trong PM) | CHƯA CÓ |

Lưu ý quan trọng: việc thống nhất skill với agent (một nguồn chuẩn, cổng trong vòng sinh) mới áp dụng cho 11 buổi lý thuyết. Bốn nhóm còn lại vẫn dùng bộ sinh cũ, chưa có cổng và chưa được đo chất lượng. Agent chạy chúng được nhưng KHÔNG được báo là "đã kiểm"; chỉ báo "đã sinh" kèm đường dẫn.

## 2. Nguyên tắc chạy

1. Chạy theo thứ tự session 01 -> 26: phạm vi kiến thức, bài cũ của quiz đầu giờ và bối cảnh buổi thực hành đều lấy từ các buổi trước.
2. Mỗi lệnh chỉ một session (`--session "Session NN"`). Không dùng `--force` ở lệnh chính: `--force` sinh lại cả lesson đã đạt. Lệnh bị ngắt thì chạy lại đúng lệnh cũ (pipeline dùng lại những gì đã lưu `PUBLISHED`).
3. Mọi lệnh có `--tech-stack "python/core" --domain none --approve-pm`. Không đổi model, không thêm khóa, không sửa mã nguồn; chỉ ghi vào `output/` và `storage/`.
4. Nhật ký chạy: tạo và cập nhật `output/pms/Cấu_trúc_dữ_liệu_và_giải_thuật_I/run_log_IT301.md`, mỗi session một dòng: session, thời gian bắt đầu/kết thúc, trạng thái từng cổng (pass/fail), số lần sinh lại, các tệp `can_duyet_tay.md`, ghi chú.
5. Chính sách lỗi:
   - Cổng cấp lesson (`reading`, `reading_questions`, `quiz_lesson`) fail: sinh lại ĐÚNG lesson đó một lần: `python main.py --pm $PM --session "Session NN" --lesson K --parts html,quiz --tech-stack "python/core" --domain none --force --approve-pm` (cờ `--lesson` chỉ chạy lesson đó, không đụng tài nguyên cấp buổi). Vẫn fail: ghi vào nhật ký là "cần duyệt tay", KHÔNG sinh lại lần nữa, tiếp tục.
   - Tài nguyên cấp buổi fail cổng (bài tập, lab, quiz session, slide, bài giảng): pipeline đã tự thử tối đa 3 lần và để lại `can_duyet_tay.md` hoặc `*.needs_review.json`. Không sinh lại thủ công; ghi vào nhật ký và tiếp tục.
   - `[PM CHƯA ĐẠT CHUẨN TUẦN TỰ] ... BLOCKER` ở một session: KHÔNG dừng cả môn. Ghi nguyên văn thông báo vào nhật ký, bỏ qua session đó và làm tiếp session kế tiếp (session sau có thể phụ thuộc nên cũng có thể gặp lỗi tương tự; vẫn ghi và tiếp tục).
   - Proxy Gemini mất (`curl.exe -s -o NUL -w "%{http_code}" http://127.0.0.1:8045/v1/models` khác 200): chờ và thử lại mỗi 5 phút, tối đa 60 phút; vẫn mất thì DỪNG và ghi lý do vào nhật ký.
   - DỪNG chỉ khi: proxy mất quá 60 phút, hoặc 5 session liên tiếp mà lệnh chính chết bằng lỗi chương trình (traceback) và không sinh ra tệp mới nào. Cổng rớt (fail) KHÔNG phải điều kiện dừng: đó là dữ liệu cho buổi review, cứ ghi nhật ký và đi tiếp.
6. Không báo "xong" khi chưa chạy lệnh kiểm của session đó. Exit 2 của `core.harness` nghĩa là thiếu công cụ (pytest, Playwright, Chrome): nêu tên công cụ thiếu, không coi là đã kiểm.

## 3. Biến dùng chung (dán một lần mỗi phiên terminal)

```powershell
$env:PYTHONIOENCODING = "utf-8"
$PM = "output/pms/Cấu_trúc_dữ_liệu_và_giải_thuật_I/PM_IT301_CTDL_GT_I.xlsx"
$COURSE = "output/pms/Cấu_trúc_dữ_liệu_và_giải_thuật_I"
function Get-SessionDir($n) { (Get-ChildItem $COURSE -Directory | Where-Object { $_.Name -like ("Session {0:D2}*" -f $n) } | Select-Object -First 1).FullName }
```

## 4. Lệnh theo loại session

Buổi lý thuyết (NN = 01, 03, 05, 07, 09, 13, 15, 17, 19, 21, 23):

```powershell
python main.py --pm $PM --session "Session NN" --parts html,quiz,practical_lab,homework,slide --tech-stack "python/core" --domain none --approve-pm
```

Buổi thực hành, mini project, hackathon, project (NN = 02, 04, 06, 08, 10, 11, 12, 14, 16, 18, 20, 22, 24, 25, 26):

```powershell
python main.py --pm $PM --session "Session NN" --tech-stack "python/core" --domain none --approve-pm
```

Không truyền `--parts` cho nhóm này: buổi thực hành, mini project, hackathon, project và buổi thi chỉ được sinh khi `--parts` là `all` (mặc định) hoặc có `homework`/`practical_lab`; với `--parts` khác, lệnh in một dòng bỏ qua và không chạm tới thư mục của buổi. Khi được sinh, bộ đề thi và bộ project cũ bị ghi đè: chép bản cần giữ ra ngoài trước. Video script không nằm trong `--parts` ở trên: chỉ thêm `video_script` nếu người duyệt yêu cầu.

## 5. Kiểm một buổi lý thuyết (sau lệnh của buổi đó)

```powershell
$S = Get-SessionDir NN
foreach ($d in Get-ChildItem $S -Directory | Where-Object { $_.Name -like "Lesson*" }) { python -m core.harness verify $d.FullName }
python -m core.harness verify "$S/Bài thực hành" --kind lab
python -m core.harness verify "$S/Bài tập" --kind exercise --runtime
foreach ($q in "entrance_quiz","exit_quiz") { if (Test-Path "$S/$q") { python -m core.harness verify "$S/$q" --kind quiz_session } }
python -m core.harness verify "$S/Bài giảng trên lớp" --kind slide_html --runtime
python -m core.harness verify "$S/Slide bài giảng" --kind slide_pptx
Get-ChildItem $S -Recurse -Include can_duyet_tay.md,*.needs_review.json | Select-Object FullName
```

Buổi thực hành/mini project/hackathon/project: chỉ liệt kê tệp đã sinh (`Get-ChildItem $S -Recurse | Select-Object FullName`) và đối chiếu với đề của PM; ghi "chưa có cổng" vào nhật ký.

Sau mỗi 4 session, và sau session cuối, cập nhật đặc tả và xem toàn cảnh:

```powershell
python -m core.harness init $COURSE --force
python -m core.harness status "$COURSE/course_spec.yaml"
```

## 6. Quy trình theo giai đoạn (chạy liền một mạch, không dừng hỏi)

1. Giai đoạn 0: kiểm tra điều kiện (mục 1 của runbook Session 01), `git log --oneline -3`, tạo nhật ký.
2. Giai đoạn 1, Session 01: kiểm lại 4 lesson (runbook Session 01, mục "Kiểm lại 4 lesson"); lesson nào fail thì sinh lại đúng lesson đó theo chính sách lỗi (mỗi lesson tối đa một lần); rồi chạy lệnh buổi lý thuyết cho Session 01 và kiểm theo mục 5. KHÔNG dừng chờ trả lời: ghi kết quả vào nhật ký và sang Session 02.
3. Giai đoạn 2: Session 02 -> 26 theo thứ tự, theo mục 2 và mục 5. Sau mỗi session cập nhật nhật ký; sau mỗi 4 session in một dòng tóm tắt tiến độ và chạy `python -m core.harness init $COURSE --force`.
4. Giai đoạn 3 (cuối): chạy `python scripts/review_course.py $COURSE --runtime` (ghi `review_toan_mon.md` trong thư mục môn; nếu quá chậm thì chạy không `--runtime`), rồi viết báo cáo cuối theo mục 8 vào `bao_cao_cuoi_IT301.md` trong thư mục môn.
5. Không có câu hỏi nào dành cho người dùng trong lúc chạy: gặp điểm chưa rõ thì chọn phương án an toàn đã nêu trong runbook (bỏ qua, ghi nhật ký, đi tiếp) và ghi lý do. Người duyệt xem lại toàn bộ vào hôm sau.

Điều kiện máy (người vận hành lo, agent không làm được): tắt chế độ ngủ/ngủ đông và tự khóa màn hình tắt máy, cắm điện, giữ Antigravity và proxy Gemini mở suốt đêm.

## 7. Ước lượng thời gian (thô, chưa đo bằng Gemini thật)

Buổi lý thuyết: khoảng 4 lesson x 30 phút cộng tài nguyên cấp buổi (bài tập tối đa 46 lần gọi model, lab, quiz session, slide) tức vài giờ mỗi buổi; 11 buổi vào khoảng 40-50 giờ. Buổi thực hành/dự án: chưa có số đo. Cả môn có thể mất nhiều ngày; lệnh ngắt thì chạy lại đúng lệnh cũ.

## 8. Báo cáo cuối

Bảng 26 dòng (session, loại, cổng pass/fail hoặc "chưa có cổng", số lần sinh lại, `can_duyet_tay`), tổng thời gian, số session phải duyệt tay, các lỗi lặp lại nhiều nhất (nguyên văn thông báo của cổng, kèm số lần), đường dẫn nhật ký và `review_toan_mon.md`.

## 9. Prompt dán vào Antigravity (chạy tự động cả môn qua đêm, không hỏi)

```text
Bạn là agent vận hành pipeline học liệu trong thư mục D:\Rikkei Education\Elearning_Agent\Learning-Material (nhánh main). Nhiệm vụ: sinh toàn bộ tài nguyên của môn IT-301 (26 session) theo docs/runbook_IT301_full_course.md, chạy LIỀN MỘT MẠCH qua đêm. Đọc kỹ runbook đó và docs/runbook_IT301_session01.md (mục 1, 4, 5) trước khi làm và làm đúng theo chúng. Trong suốt lúc chạy KHÔNG hỏi tôi bất cứ điều gì và KHÔNG dừng chờ trả lời: người duyệt sẽ xem toàn bộ kết quả vào sáng mai. Gặp điểm chưa rõ thì chọn phương án an toàn đã nêu trong runbook (bỏ qua, ghi nhật ký, đi tiếp) và ghi lý do vào nhật ký.

Bắt đầu: chạy `git log --oneline -3` và ghi hai commit trên cùng vào nhật ký; kiểm tra điều kiện (mục 1 của runbook Session 01), tạo biến dùng chung (mục 3 của runbook toàn môn) và tạo run_log_IT301.md.

Giai đoạn 1: Session 01 đúng mục 6.2 (kiểm lại 4 lesson, sinh lại lesson fail mỗi lesson tối đa một lần, chạy lệnh buổi lý thuyết, chạy các lệnh kiểm của mục 5). Ghi kết quả rồi sang Session 02 ngay, không dừng.

Giai đoạn 2: Session 02 đến 26 theo đúng thứ tự, mỗi session một lệnh theo loại (mục 4), kiểm theo mục 5, cập nhật nhật ký, áp dụng chính sách lỗi ở mục 2.5. Cổng rớt không phải lý do để dừng. BLOCKER của cổng tiên quyết ở một session: ghi nguyên văn, bỏ qua session đó, làm tiếp. Proxy Gemini mất: chờ và thử lại mỗi 5 phút, tối đa 60 phút rồi mới dừng. Chỉ DỪNG hẳn nếu proxy mất quá 60 phút, hoặc 5 session liên tiếp mà lệnh chính chết bằng traceback và không sinh ra tệp mới nào; khi đó ghi lý do vào nhật ký rồi chuyển thẳng sang Giai đoạn 3. Với buổi thực hành, mini project, hackathon, project: chỉ ghi "đã sinh" kèm đường dẫn, không ghi "đã kiểm".

Giai đoạn 3: chạy `python scripts/review_course.py $COURSE --runtime` (nếu quá chậm thì chạy không --runtime), rồi viết bao_cao_cuoi_IT301.md trong thư mục môn theo mục 8 của runbook (kèm đường dẫn review_toan_mon.md và nhật ký).

Ràng buộc: chỉ ghi vào output/ và storage/; không sửa mã nguồn; không đổi model, không thêm khóa API; không dùng --force ngoài chính sách lỗi ở mục 2.5; không commit hay push. Gặp lỗi ngoài bảng ở mục 4 của runbook Session 01: ghi nguyên văn 30 dòng log cuối vào nhật ký, bỏ qua session đó và đi tiếp (không tự sửa mã).
```
