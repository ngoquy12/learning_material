# Thiết kế: từ PM đến học liệu bằng agent

Trạng thái: chờ duyệt. Chưa sửa mã.

## 1. Mục đích

Người dùng đưa một tệp PM (Excel). Claude Code hoặc Antigravity tự viết học liệu theo KS26, không cần khóa Gemini hay `main.py`. Hai công cụ đi cùng một quy trình, và phiên sau làm tiếp được từ chỗ phiên trước dừng.

Phần đã có và giữ nguyên: skill KS26, các cổng `python -m core.harness verify`, lệnh `plan`/`next`/`status`, bộ đọc PM `parse_all_sessions` (không gọi AI).

Phần còn thiếu, đã thấy khi thử với `PM_Template_Standard.xlsx`:

- `init` đoán đặc tả từ thư mục: buổi lý thuyết có thư mục lab bị ghi thành thực hành; mất nội dung chi tiết, chuẩn đầu ra, phạm vi và công nghệ.
- `next` giao bài tập trước bài đọc do sai loại buổi.
- Buổi định hướng, mini project và thi không có việc nào, cũng không được báo.
- `slides.html` rỗng do `--scaffold` tạo được tính là xong.
- Tên thư mục tiếng Anh hiện do AI của pipeline dịch.
- Không có bước soát nội dung độc lập; cổng chỉ kiểm hình thức và quy tắc.
- Kho `lessons_learned` chỉ được `main.py` nạp; `next` không đưa kho này vào việc giao cho agent.

## 2. Phạm vi

Làm: lệnh đọc PM, đặc tả đủ thông tin, quy trình agent, ghi nhận soát, vòng học từ góp ý. Áp cho phần đã theo KS26: bài đọc, câu hỏi bài đọc, quiz lesson, quiz đầu giờ và cuối giờ.

Không làm: slide, lab, bài tập, mini project, video, đề thi (đợt 2 và 3 nối vào sau); đẩy lên LMS; sửa `core/sandbox/`; xóa `main.py`; cài Harness² hay công cụ tự cải thiện nào khác.

## 3. Các hướng đã xét

| Hướng | Được | Mất |
|---|---|---|
| **Lệnh từ PM (đã chọn)** | Mọi agent hiểu PM giống nhau; phạm vi cấm không bị sót; làm tiếp được | Phải sửa mã harness |
| Chỉ viết hướng dẫn | Không sửa mã | Mỗi agent hiểu PM một kiểu |
| Thử một buổi trước | Sát thực tế | Quy trình chung có muộn hơn |

## 4. Lệnh đọc PM

```bash
python -m core.harness init --pm "<PM.xlsx>" [--sheet "<tên sheet>"] [--course-dir "<thư mục môn>"]
python -m core.harness init --pm "<PM.xlsx>" --course-dir "<thư mục môn>" --update
```

- Thư mục môn mặc định: PM đã nằm trong `output/pms/<môn>/` thì là thư mục đó, còn lại là `output/pms/<tên tệp PM>/`. Lệnh chỉ ghi `course_spec.yaml`, không tạo tệp rỗng.
- Dùng lại `parse_all_sessions` và quy tắc loại buổi của `core/session_types.py`. Không viết bộ đọc PM thứ hai.
- Tệp có nhiều sheet: lệnh in tên sheet đã đọc; `--sheet` để chọn sheet của môn (tệp khung KS26 có nhiều môn).
- Đã có đặc tả: lệnh in những chỗ PM khác đặc tả rồi dừng. `--update` cập nhật các trường lấy từ PM, giữ tên tiếng Anh và phần người đã thêm. Buổi hoặc lesson không còn trong PM chỉ được báo, không xóa thư mục.
- `init <thư mục môn>` như hiện nay vẫn chạy cho môn không có PM.

**Dừng, không ghi gì:** không đọc được PM; không có buổi nào; trùng số buổi hoặc số lesson; môn còn thư mục tên cũ (nhắc lệnh chuyển đổi).

**Vẫn ghi, kèm danh sách "Cần người dùng trả lời":** buổi thiếu loại hoặc loại lạ; loại trái với tên buổi; buổi lý thuyết không có lesson; lesson thiếu nội dung chi tiết, chuẩn đầu ra hoặc phạm vi; thiếu công nghệ. PM không có hẳn một cột (dạng khung PTIT không có cột phạm vi) thì chỉ hỏi một câu cho cả môn.

## 5. Đặc tả môn

Thêm các trường không bắt buộc vào `course_spec.yaml`; đặc tả cũ vẫn đọc được.

```yaml
pm: PM_IT108.xlsx
tech_stack: python 3.12
sessions:
  - id: Session 02
    kind: theory
    title: Biến, Kiểu dữ liệu và Nhập xuất dữ liệu
    title_en: Variables, Data Types and Input Output
    lessons:
      - id: Lesson 01
        title: Khai báo biến và các kiểu dữ liệu cơ bản
        title_en: Variables and Basic Data Types
        details: Khái niệm biến và ô nhớ; int, float, str, bool; ...
        expected_output: Khai báo được các kiểu biến căn bản, ...
        allowed: ["Môi trường VS Code, Hello World"]
        forbidden: ["if-else, Loop, List, Dict, Function, Class"]
```

- `folder` lấy từ thư mục đang có theo số buổi; chưa có thì là `Session NN - <title_en>`.
- Agent điền `title_en` ở bước đầu và đưa bảng tên cho người dùng xem. `next` không giao việc viết khi còn tên trống, tránh phải đổi tên thư mục về sau.
- Phạm vi giữ nguyên chữ của PM; lệnh không tự suy diễn hay cắt nhỏ. PM không ghi phạm vi thì `next` kèm tên các lesson đã học trước đó và các lesson chưa học, để agent không dạy vượt.

| Loại buổi | Việc được giao |
|---|---|
| Lý thuyết | Mỗi lesson: bài đọc, câu hỏi bài đọc, quiz 5 câu. Cấp buổi: quiz đầu giờ và cuối giờ, mỗi bộ 45 câu; buổi lý thuyết đầu tiên chỉ có cuối giờ |
| Định hướng | Bài đọc |
| Thực hành, mini project, hackathon, thi, dự án | Chưa giao; `status` liệt kê ở mục "Chưa hỗ trợ" và không báo cả môn đã hoàn thành |

"Kiểm tra" và loại ghép theo quy tắc hiện có. Người dùng vẫn thêm được `slide_html`, `lab`, `exercises` vào đặc tả bằng tay, theo chuẩn cũ.

## 6. Quy trình agent

Một skill mới `course_from_pm`, dùng chung cho cả hai công cụ, và một workflow `/course` cho Antigravity trỏ về skill đó. Người dùng chỉ cần nói: "Làm học liệu từ PM <đường dẫn>".

1. **Đọc PM.** Chạy `init --pm`, điền tên tiếng Anh, đưa một lần cho người dùng: số buổi theo loại, bảng tên, danh sách câu cần trả lời.
2. **Làm mẫu một lesson.** Hoàn thành bài đọc, câu hỏi và quiz của lesson lý thuyết đầu tiên rồi dừng cho người dùng duyệt. Góp ý được ghi lại theo mục 8.
3. **Làm hàng loạt.** Lặp: `next` → đọc skill được chỉ định → viết → `verify` → soát → ghi kết quả soát.
4. **Kết thúc phiên.** Chạy `status`, báo phần đã xong, phần chờ người duyệt và phần chưa hỗ trợ. Phiên sau bắt đầu lại từ `next`.

Mỗi việc do `next` giao có đủ: nội dung chi tiết, chuẩn đầu ra, phạm vi được dạy và cấm, công nghệ, hồ sơ nhóm môn, các tệp kinh nghiệm phải đọc (mục 8), đích, skill, lệnh kiểm.

Quy tắc cho agent:

- Bài đọc phải được soát đạt trước khi viết câu hỏi và quiz của lesson đó. Quiz buổi chờ mọi bài đọc của buổi.
- Chỉ ghi trong thư mục môn. Lỗi của cổng hoặc skill thì báo, không sửa mã để vượt qua.
- Không ghi đè tệp người đã sửa khi chưa được đồng ý.
- Cùng một việc không đạt cổng hoặc không đạt soát 3 lần: ghi "cần người duyệt" và làm việc khác.
- Nhiều agent làm cùng lúc thì mỗi agent một lesson.

## 7. Soát độc lập

Người viết không tự soát. Agent soát là subagent mới, hoặc một phiên mới nếu công cụ không có subagent. Agent soát chỉ nhận: học liệu, thông tin PM của lesson và tiêu chí. Tiêu chí gồm: đúng và đủ phạm vi PM, không dùng kiến thức cấm, kiến thức và mã đúng, câu hỏi khớp bài đọc, đáp án duy nhất đúng.

```bash
python -m core.harness review <course_spec.yaml> <id> --result pass|fail|needs-person --by "<tên>" --note "<lý do>"
```

- Kết quả lưu trong thư mục môn, mỗi việc một tệp, kèm dấu của tệp học liệu lúc soát. Việc phụ thuộc bài đọc lưu thêm dấu của bài đọc.
- Học liệu đổi, hoặc bài đọc mà quiz dựa vào đổi, thì kết quả soát hết hiệu lực và việc trở lại "cần soát".
- Kết quả soát không bao giờ biến một cổng không đạt thành đạt.
- Với đặc tả tạo từ PM, "xong" nghĩa là cổng đạt và soát đạt. Đặc tả cũ giữ nghĩa hiện tại: cổng đạt.

Giới hạn: lệnh chỉ ghi lời khai của agent soát, không chứng minh việc soát đã diễn ra. Vì vậy người dùng vẫn duyệt lesson mẫu và nên xem ngẫu nhiên vài lesson.

## 8. Vòng học từ góp ý

Mục đích: lỗi đã được chỉ ra một lần thì không lặp lại ở lesson sau. Ý tưởng "đề xuất, thử, so sánh rồi mới giữ" lấy từ Harness² của Google Research; không dùng mã của repo đó.

1. **Ghi.** Mỗi góp ý của người dùng và mỗi lần soát không đạt thành một dòng trong `feedback.md` của thư mục môn: ngày, việc, lỗi, nguyên nhân, ai nêu.
2. **Dùng ngay trong môn.** Góp ý của người dùng áp cho cả môn được chép vào tệp `notes` của môn. Tệp này đi kèm mọi việc sau đó, không cần thử nghiệm.
3. **Đề xuất quy tắc chung.** Cùng một loại lỗi xuất hiện ở từ 2 lesson trở lên thì agent viết một quy tắc ngắn vào `rule_proposals.md` của môn, kèm các lần gặp lỗi. Lỗi mà cổng có thể bắt chắc chắn thì đề xuất sửa cổng, không viết quy tắc.
4. **Thử.** Hai agent mới viết lại cùng một phần đã mắc lỗi, trong thư mục tạm: một bản có quy tắc, một bản không. Agent soát so hai bản mà không được cho biết bản nào có quy tắc. Mỗi đề xuất thử một lần. Bản thử không thay học liệu đang có.
5. **Duyệt.** Agent đưa người dùng: quy tắc, các lần gặp lỗi, kết quả so sánh. Người dùng chọn một trong ba: chỉ cho môn này, cho mọi môn cùng công nghệ, hoặc bỏ.
6. **Đưa vào kho.** Quy tắc cho nhiều môn được ghi vào `common.md`, `tech/<công nghệ>.md` hoặc `ks26.md` của `lessons_learned`, trong một commit riêng ghi nguồn. Agent không tự sửa kho, skill hay cổng khi chưa được duyệt.

`next` liệt kê các tệp kinh nghiệm phải đọc: `common.md`, tệp khớp công nghệ (dùng `matched_sections` sẵn có), `ks26.md` và `notes` của môn.

Đề xuất được gom lại và đưa người dùng duyệt ở cuối phiên, không ngắt giữa chừng. Khi thêm quy tắc, agent đọc quy tắc cũ cùng chủ đề và gộp hoặc thay, để kho không phình ra và không có hai quy tắc trái nhau.

Giới hạn: một lần so sánh chỉ là dấu hiệu, không phải bằng chứng chắc chắn. Người dùng quyết định cuối cùng; quy tắc gây hại thì hoàn lại bằng commit của nó.

## 9. Sửa kèm

- Tệp khung rỗng không bao giờ được tính là xong, ở mọi loại.
- Thêm lệnh xuất Excel cho quiz đầu giờ và cuối giờ, dùng hàm sẵn có trong `core/quiz_excel.py`.
- `AGENTS.md`: quy trình này là đường chính để tạo học liệu; `main.py` là đường phụ, chỉ dùng khi người dùng yêu cầu.
- `docs/ks26/README.md`: bỏ câu nói KS26 chỉ dành cho một số môn.

## 10. Tiêu chí nghiệm thu

1. Với `PM_Template_Standard.xlsx` và không có khóa: đủ 9 buổi, đúng loại, đủ phạm vi; việc đầu tiên sau khi điền tên là một bài đọc.
2. Một PM dạng PTIT (cột "Hình thức học", không có cột phạm vi) cũng tạo được đặc tả, và mỗi việc có danh sách lesson đã học và chưa học.
3. PM lỗi hoặc thiếu thông tin được báo đúng buổi, đúng lesson.
4. Chạy lại không mất tên tiếng Anh hay ghi chú; không ghi đè học liệu.
5. Sửa bài đọc sau khi quiz đã soát: quiz trở lại "cần soát".
6. Môn còn buổi chưa hỗ trợ không bao giờ được báo là đã hoàn thành.
7. Đặc tả cũ cho kết quả như trước; toàn bộ test hiện có vẫn đạt.
8. `next` liệt kê đúng tệp kinh nghiệm theo công nghệ của môn.
9. Góp ý ở lesson mẫu xuất hiện trong việc giao cho lesson sau.
10. Chạy hết một vòng học với một lỗi lặp lại: có đề xuất, có kết quả so sánh, và kho không đổi khi người dùng chưa duyệt.
11. Thử thật: một agent mới, chỉ có câu "Làm học liệu từ PM ...", làm xong một lesson của PM thật mà không gọi AI ngoài.

## 11. Thứ tự làm

1. Lệnh `init --pm` và đặc tả mở rộng.
2. `next`/`status`: thông tin đầy đủ, thứ tự việc, mục "Chưa hỗ trợ", tệp rỗng.
3. Lệnh `review` và xuất Excel quiz buổi.
4. Skill `course_from_pm` (gồm vòng học), workflow Antigravity, `AGENTS.md`, README.
5. Thử thật với một lesson, rồi một vòng học.

## 12. Lựa chọn tôi tự đưa ra, bạn sửa được khi duyệt

- Dừng cho duyệt sau lesson mẫu, sau đó agent làm liền mạch.
- Tên thư mục tiếng Anh do agent đặt, bạn xem trước.
- Bắt buộc soát độc lập; tốn thêm token và thời gian so với chỉ chạy cổng.
- Buổi thực hành, mini project và thi chưa được giao cho tới đợt 2 và 3.
- Vòng học là quy trình trong skill, không phải chương trình tự chạy. Phần mã chỉ là `next` liệt kê tệp kinh nghiệm.
- Ngưỡng đề xuất quy tắc chung là 2 lesson; mỗi đề xuất chỉ thử một lần để đỡ tốn token.
