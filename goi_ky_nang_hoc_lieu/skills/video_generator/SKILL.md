---
name: video_generator
description: Sản xuất video bài học KS26 hoàn chỉnh cho một lesson (hoặc cả session) từ bài đọc đã duyệt - kịch bản giọng giảng bài, giọng đọc tổng hợp VieNeu-TTS, các cảnh hoạt hình Remotion theo tone đỏ Rikkei, video.mp4 và ảnh soát - tất cả nằm trong thư mục Video của lesson.
---

# Video Generator — video bài học KS26 (giọng tổng hợp + Remotion)

Skill chỉ cho môn thuộc chương trình KS26 (đặc tả môn ghi `program: KS26`; chuẩn chung ở `docs/ks26/KS26_AI_FIRST.md`), áp dụng cho mọi lesson **Lý thuyết**. Môn không thuộc KS26 dùng `video_script_generator`. Thay cho `video_script_generator` (SCRIPT.md để giảng viên quay): ở KS26 video không cần quay, giọng đọc được tổng hợp và hình được dựng bằng mã.

Ví dụ chuẩn đã duyệt: IT-301 Session 01 Lesson 01, xem `reference/vi_du_IT301_L01/` (kịch bản và `scenes.tsx`).

## 1. Đầu ra (trọn trong thư mục `video/` của lesson)

```
Lesson NN - .../
└── video/
    ├── narration_script.md    kịch bản giọng đọc (nguồn sự thật cho lời đọc và phụ đề)
    ├── scenes.tsx             các phân cảnh của lesson, viết bằng bộ thành phần ở mục 5
    ├── voice/                 sceneNN.wav + timeline.json (mốc từng câu) + durations.json   (sinh tự động)
    ├── video.mp4              video 1920x1080, 30 fps                                     (sinh tự động)
    └── review/sheet.jpg       ảnh ghép khung hình mỗi cảnh để soát                         (sinh tự động)
```

Học liệu làm trước ngày 2026-12-23 giữ `Video/KICH_BAN_THU_AM.md` và `canhNN.wav`; các script nhận cả hai bộ tên.

Claude viết hai tệp đầu. Ba mục sau do lệnh `make_video.py` sinh ra trên máy người dùng (mục 7).

## 2. Thứ tự làm

1. Bài đọc của lesson đã được duyệt (video là bản rút gọn bằng lời của bài đọc; bài đọc là bản đầy đủ và mở rộng).
2. Viết `narration_script.md` theo mục 3 và mục 4.
3. Viết `scenes.tsx` theo mục 5 và mục 6. Cụm canh thời điểm copy nguyên từ dòng `> ` của kịch bản.
4. Chép hai tệp vào thư mục `video/` của lesson, chạy kiểm tra không dựng (`--no-render`, mục 7) qua shell của máy người dùng nếu có.
5. Nhờ người dùng chạy `make_video.py` (một lệnh cho cả lesson hoặc cả session).
6. Lấy `review/sheet.jpg` (và cắt thêm khung hình nếu cần), soát theo mục 8, sửa, dựng lại.

## 3. Quy tắc kịch bản giọng đọc

- **Văn phong giảng bài, nói với lớp**: câu có từ nối ("Các em thử hình dung thế này", "Vậy tại sao…?", "Còn … thì sao?"), đặt câu hỏi rồi tự trả lời, kể như chuyện thật. Không liệt kê cụt, không dùng dấu `/` để ngắt.
- Câu mở đầu nguyên văn: "Chào mừng các bạn đến với buổi học hôm nay. …" (rồi nối ý bài trước nếu có, và "Trong nội dung bài học này, …"). Không nhắc tên hệ thống hay thương hiệu trong lời đọc. Câu kết nguyên văn: "Cảm ơn các em đã theo dõi, hẹn gặp lại trong các bài học tiếp theo." Không dùng câu chuyển cố định cho mọi cảnh; mỗi cảnh mở bằng câu nối riêng theo mục 3A.
- Từ cấm giống mọi học liệu (`nhé`, `hãy cùng`, `khám phá`, `tuyệt vời`, `thú vị là`, …) và không emoji.
- Mạch theo bài đọc: (lesson đầu môn: định hướng) → bài toán thực tế → khái niệm → tính chất / cách đánh giá → ví dụ trong bài đọc (chỉ nêu ý, chi tiết để bài đọc) → lỗi thường gặp → tổng kết ba ý và việc tiếp theo. Không dùng khái niệm của lesson sau (R25 của `reading_generator`).
- **Lời đọc nói bằng tiếng Việt, không có từ điển phát âm (chốt 2026-11-04).** Hải Đăng được đưa nguyên văn lời đọc và tự suy ra cách đọc, nên kịch bản tránh tiếng Anh: tên hàm và lệnh thành mô tả ("hàm cộng dồn", "lệnh thêm vào cuối", "lệnh lấy phần tử đầu"), `Big-O` thành "O lớn", `O(n)` thành "O của n", `call stack` thành "ngăn xếp lời gọi", `None` thành "giá trị rỗng", tên lỗi thành mô tả ("lỗi chỉ số vượt phạm vi"), `AI` thành "trí tuệ nhân tạo", `Rikkei Learn` thành "nền tảng học trực tuyến". Chỉ giữ chữ gốc khi không thể nói khác (`Python`, đơn vị `byte`, `mili giây`) và biến một chữ cái (`n`, `i`). Tên hàm và mã đúng chữ gốc nằm trên màn hình (mã, chip, thẻ), không nằm trong lời đọc. Lời đọc, phụ đề và `timeline.json` là cùng một chuỗi chữ. Số viết bằng chữ khi đọc ("năm trăm nghìn"). Mã học viên, tên biến (`RL2000`, `_size`) không đọc thành tiếng: nói "một mã không hề có", "số phần tử đang chứa".
- Mỗi câu tối đa khoảng 35 tiếng (giọng được tạo từng câu; phụ đề cắt theo dấu phẩy).
- 9-14 phân cảnh. **Thời lượng: không quá 10 phút** (trần cứng). Mục tiêu 5-7 phút, khoảng 1.250-1.750 tiếng (giọng Hải Đăng khoảng 250 tiếng mỗi phút).
- **Trọng tâm nhưng đủ ý.** Trước khi viết, liệt kê mọi mục trong phạm vi lesson; mỗi mục có ít nhất một cảnh giải thích kèm ví dụ cụ thể. Bỏ chuyện dẫn dài và ý ngoài lesson, không bỏ ý của lesson.
- **Tiêu đề video và chữ trên hình không chứa mã môn, số buổi, số bài** (không "IT-106", "Session 01", "Lesson 02"). Tiêu đề là cụm danh từ nêu đúng kỹ năng của bài, ví dụ "Khai báo và đặt tên biến trong JavaScript".

## 3A. Giảm tiếng Anh trong lời đọc và câu nối giữa các cảnh (sửa 2026-11-04)

**Giảm tiếng Anh.** Từ điển phát âm Việt hóa (`phat_am.tsv`, mục `## Phát âm`, `--preview-lexicon`) đã bị bỏ: giọng nghe không tự nhiên với các cách viết lại như "rích kây ét du kây sần". Thay vào đó mỗi tên hàm, lệnh, thuật ngữ tiếng Anh trong lời đọc được nói bằng tiếng Việt như mục 3. Quy tắc viết:
- Lần đầu gặp thuật ngữ cần nhớ, nói tên tiếng Việt và để chữ gốc hiện trên màn hình; các lần sau chỉ dùng tên tiếng Việt.
- Cụm từ canh thời điểm `at('...')` phải trích đúng từ lời đọc (tiếng Việt), không dùng chữ gốc trong mã.
- `engine/scripts/phat_am.py` không còn kiểm từ tiếng Anh; nó chỉ kiểm câu nối. Muốn rà tiếng Anh còn sót: tìm trong dòng `> ...` các từ chỉ có chữ cái không dấu ngoài `Python`, `byte`, `mili`, `nano`.

**Câu nối.** Từ cảnh 2, câu đầu của lời đọc nối ý cảnh trước với ý cảnh này. Câu nối viết theo đúng nội dung, không chép khuôn; khoảng 15 tiếng; bốn kiểu luân phiên:

| Kiểu | Khi dùng | Ví dụ |
|---|---|---|
| Tóm và mở | sang ý kế tiếp cùng mạch | "Có cách thu nhỏ rồi, giờ mình viết nó thành Python." |
| Đặt câu hỏi | trước phần giải thích hoặc mô phỏng | "Vậy máy theo dõi các lời gọi đệ quy thế nào?" |
| Đổi hướng | từ phần đúng sang phần lỗi | "Còn khi viết sai, lỗi thường nằm ở đâu?" |
| Quay về vấn đề | trước ví dụ áp dụng hoặc tổng kết | "Quay lại câu hỏi của chị Lan lúc đầu." / "Trước khi kết thúc, mình gom lại ba ý chính." |

Từ mở câu nối bộ kiểm tra nhận: tiếp theo, bây giờ, giờ mình, vậy, còn, thế còn, nhưng, quay lại, trở lại, sang phần, chuyển sang, trước hết, đầu tiên, cuối cùng, trước khi kết thúc, tóm lại, như vừa thấy, vừa rồi, từ đó, để, "Có … rồi", hoặc một câu hỏi. Mỗi từ nối tối đa 2 lần một video. Cảnh cố ý không cần câu nối: ghi `<!-- khong-cau-noi -->` ngay dưới tiêu đề phân cảnh.

**Kiểm tra.** `python scripts/tao_giong.py <KICH_BAN> --check` (không cần VieNeu, chạy được trên máy của Claude). `make_video.py` và `tao_giong.py` tự chạy bước này trước khi tạo giọng; lỗi thì dừng.

**Cách đọc từ tiếng Anh (chốt 2026-12-23).** Người nghe phải hiểu ngay, không nghe lơ lớ. Theo thứ tự ưu tiên:
1. Có từ tiếng Việt thì nói tiếng Việt ("biến", "chuỗi", "hàm in ra màn hình"); chữ gốc hiện trên hình.
2. Từ tiếng Anh đã quen miệng người Việt thì viết theo cách đọc quen đó trong lời đọc ("file" viết "phai").
3. Tên bắt buộc phải nói đúng tên (JavaScript, console, null) thì tạo giọng thử một câu bằng `tao_giong.py --sample`, người dùng nghe duyệt rồi mới dùng cách viết đó; ghi vào đặc tả môn để mọi lesson đọc giống nhau.
Không phiên âm từng âm tiết kiểu "rích kây ét". Chưa nghe duyệt thì chưa dựng hàng loạt.

## 3B. Câu hỏi popup trong video (chốt 2026-11-06)

- Mỗi video có `video/popup.md`: **đúng 2 câu** trắc nghiệm, đúng khuôn `quiz.md` của lesson (`## Câu N (Nội dung video)`, bốn phương án A-D, `**Đáp án: X**`, `**Giải thích:**`, `**Phản hồi khi chọn sai:**`), thêm dòng cuối `**Mốc:** "cụm chép nguyên văn từ một câu của lời đọc"`.
- Hỏi nội dung riêng của video (ví dụ, nhân vật, con số, hình vừa xuất hiện), không hỏi kiến thức chung tự suy ra hoặc tra AI được, không hỏi con số tự tính được từ dữ kiện trong câu hỏi. Mỗi câu ở một cảnh khác nhau, theo thứ tự, tránh cảnh 1 và cảnh cuối.
- `python scripts/tao_popup.py <Lesson|Session> --check` kiểm cụm mốc (chạy được khi chưa có giọng). Có giọng rồi thì chạy không `--check`: ghi `**Thời điểm:**` (giọng đọc xong câu chứa cụm, tính cả 1 giây nghỉ cuối mỗi cảnh như `Lesson.tsx`) và xuất `video/Popup_SessionNN_LessonNN.xlsx`. Sửa lời đọc thì chạy lại sau khi tạo giọng lại.

## 3C. Lesson Thực hành thao tác công cụ (bổ sung 2026-11-13, IT103)

Lesson có dạng bài **Thực hành** (thao tác trên công cụ như Figma, bài đọc gồm các bước làm theo) không dùng ngân sách 5 phút: 4 phút hoạt hình chỉ đủ nói *làm gì*, chưa cho thấy *bấm vào đâu*.
- Thời lượng khoảng **7 phút** (1.650-1.850 tiếng), 14-18 phân cảnh. Kiểm bằng `check_lesson.py "<Lesson>" --practice`.
- Mỗi bước thao tác trong bài đọc có 1-2 cảnh riêng, mô phỏng từng cú bấm: con trỏ di chuyển và bấm (`ClickCursor` trong `web.tsx`), panel hoặc hộp thoại bật ra đúng vị trí trên giao diện công cụ, phím tắt hiện thành phím bấm, kết quả trước và sau. Lời đọc dẫn theo thứ tự thao tác ("bấm vào…, giữ phím…, kéo sang…").
- Giữ mạch mở đầu, bài toán, lỗi thường gặp, tổng kết như mục 3; tên nút, menu, phím tắt bằng tiếng Anh chỉ hiện trên màn hình.

## 4. Định dạng `narration_script.md` (script đọc đúng mẫu này)

```markdown
# Kịch bản thu âm – Lesson 01: <Tiêu đề video, không chứa mã>

Môn: <Tên môn> · <số> phân cảnh · ...

## Phân cảnh 1 – <Tiêu đề cảnh>
File: `scene01`

> <Lời đọc của cả phân cảnh, một đoạn, có thể có **in đậm** để nhấn giọng>

Hình: <mô tả hình cho người dựng>
```

Dòng `<!-- khong-cau-noi -->` (nếu có) đặt ngay dưới tiêu đề phân cảnh.

`build_script_ts.py` lấy tiêu đề, mã môn, lesson và lời đọc từng cảnh từ tệp này; tiêu đề cảnh thành tiêu đề trên màn hình. Lời đọc chỉ là một đoạn bắt đầu bằng `> `.

## 5. Bộ thành phần (engine/src/lib)

| Thành phần | Dùng khi | Ghi chú |
|---|---|---|
| `SceneFrame` / `PlainFrame` | Khung mọi cảnh (do `Lesson.tsx` bọc sẵn) | Theo hệ thiết kế KS26 (giống slide): logo Rikkei + nhãn môn ở góc trái, bộ đếm cảnh góc phải, thanh tiến độ mảnh mép trên, nhãn phần có vạch đỏ (`Eyebrow`), tiêu đề Space Grotesk, số cảnh in mờ góc dưới phải, phụ đề ≤ 2 dòng; `PlainFrame` cho cảnh mở đầu và tổng kết (vòng tròn mảnh, số lesson in mờ) |
| `useScene()` → `at('cụm từ')` | Canh thời điểm hình xuất hiện | Cụm từ phải là chữ nguyên văn nằm trong **một câu** của lời đọc cảnh đó; mốc tự kéo sớm để hình ở trên màn hình ≥ 3 giây |
| `Appear`, `Swap` | Hiện dần; chuyển từ trạng thái A sang B trong cùng cảnh | Mỗi cảnh tối đa 2 trạng thái |
| `Card`, `Chip`, `Kicker`, `Big`, `Small`, `Row` | Định hướng, mở đầu, tổng kết, ý chính | Chỉ dùng thẻ khi không có hình thuật toán phù hợp |
| `CodeView` | Cửa sổ mã tối giống slide và bài đọc (nền `#171719`, từ khóa `#ff8c8c`, chuỗi `#a9d6b9`), tô dòng đang nói (`hl`); `bad` cho mã sai (viền đỏ) | ≤ 8 dòng; mã lấy đúng từ bài đọc |
| `ArrayTrace` | Duyệt mảng: mũi tên chạy qua từng ô, bộ đếm `steps`, kết quả tìm thấy / None / IndexError | `overflow` cho vòng lặp chạy quá cuối danh sách |
| `VarPanel` | Bảng biến giống mô phỏng trong bài đọc | Dùng cùng `traceState` để giá trị biến khớp mũi tên |
| `GrowthChart` | Số bước (hoặc thời gian) tăng theo n | Nhãn số đặt ở cột bên cạnh, không đặt trên đường |
| `CompareBars` | So sánh hai/ba con số (1.000 và 51 bước) | |
| `HalvingSteps` | Chia đôi n đến khi còn 1, bộ đếm số lần chia (log n, tìm kiếm nhị phân) | |
| `NestedGrid` + `nestedState` | Hai vòng lồng nhau n × n, mỗi ô là một lần lặp trong | Dùng với `VarPanel` để hiện i, j, steps |
| `MemoryRow` | Bộ nhớ phụ tăng theo bước (O(1) so với O(n)) | |
| `CallStack` + `callStackState`, `RecursionTree` + `fibTree` | Ngăn xếp lời gọi đệ quy; cây lời gọi (có chế độ nhớ kết quả) | Session 03 |
| `CapacityArray` + `capacityTimeline` | Mảng động: size, capacity, chép sang vùng gấp đôi khi đầy | Session 05 |
| `ShiftArray` | Chèn hoặc xóa ở vị trí i, đếm số phần tử phải dịch | Session 05 |
| `LinkedChain` + kiểu `ChainState` | Danh sách liên kết đơn hoặc đôi (`doubly`), vẽ theo mảng trạng thái: `nodes`, `cur` (biến current, = số node nghĩa là None), `hot`, `fresh` (node mới), `gone` (node bị tách, mũi tên nét đứt), `tail`, `note` | Session 07; mỗi trạng thái hiện `stepFrames` khung hình |
| `StackPile`, `QueueLine` + kiểu `PileState` | Ngăn xếp dựng đứng (đỉnh ở trên, nhãn "đỉnh") và hàng đợi nằm ngang (đầu hàng xanh, cuối hàng đỏ), vẽ theo mảng trạng thái: `items`, `fresh` (phần tử vừa thêm), `out` (giá trị vừa lấy ra), `note` | Session 09 |

Thành phần chung cho mọi môn: `SceneFrame`, `PlainFrame`, `Appear`, `Swap`, `Card`, `Chip`, `Kicker`, `Big`, `Small`, `Row` (`ui.tsx`), `CodeView` (`code.tsx`), `CompareBars`, `GrowthChart`, `VarPanel`. Các thành phần còn lại của bảng trên thuộc hồ sơ `thuat_toan_python` (`dsa.tsx`). Mỗi hồ sơ nhóm môn có thư viện riêng trong `engine/src/lib/` (ví dụ `math.tsx` cho `toan_du_lieu`, `flow.tsx` cho `ung_dung_ai_llm`; mục 5 của hồ sơ), viết theo cùng phong cách: hàm thuần của frame, không `setTimeout`, không thư viện ngoài, chỉ màu `C.*`; không đổi tên hay chuyển `dsa.tsx` vì các lesson đã có import nó. Thêm thành phần thì cập nhật bảng trên và hồ sơ.

Không dùng: Lottie, emoji động, light leaks, noise, 3D, phụ đề từng chữ kiểu mạng xã hội. Chuyển cảnh chỉ mờ dần (đã có trong `Lesson.tsx`).

## 6. Quy tắc viết `scenes.tsx`

- Mỗi phân cảnh N là `export const SNN: React.FC = () => {...}` (đúng tên S01, S02, … để kiểm tra cụm từ chạy được). Cuối tệp xuất `SCENE_COMPONENTS`, `SECTION_LABELS` (nhãn phần đỏ phía trên tiêu đề) và `PLAIN` (chỉ số cảnh dùng `PlainFrame`).
- Import từ `'../lib/...'` và `META` từ `'./script'` (tiêu đề, môn, lesson): không gõ cứng tên bài.
- Hình phải là hình của chính thuật toán khi bài nói về thuật toán (ArrayTrace, CodeView, VarPanel), không thay bằng chữ trên thẻ.
- Mỗi trạng thái màn hình tối đa 4 khối; chữ nội dung ≥ 28px, tiêu đề thẻ ≥ 38px; nội dung căn giữa vùng giữa, không dồn nửa trên.
- Thứ tự xuất hiện theo thứ tự lời đọc; hai khối cùng hàng mà giọng nói khác thứ tự thì đổi bố cục (ví dụ Đầu vào → Đầu ra ở hàng trên, Các bước ở dưới).
- Dữ liệu, tên hàm, bối cảnh giống hệt bài đọc và đặc tả môn (ví dụ IT-301: Rikkei Learn, `RL1001`, `find_student`).
- Màu và phông theo hệ thiết kế KS26 (`docs/ks26/KS26_DESIGN_SYSTEM.md`), lấy từ `theme.ts`: `C.red` cho điểm nhấn, `C.green` cho đúng / tìm thấy, `C.amber` cho None, `C.sky` cho khái niệm phụ, `C.panel`, `C.line`, `C.redSoft`, `C.redLine` cho nền và viền. Không viết mã màu tay trong `scenes.tsx` (trừ `'#fff'`). Phông: `HEAD` (Space Grotesk) cho tiêu đề, `FONT` (Inter), `MONO` (JetBrains Mono). `Kicker` hiển thị in hoa bằng mono.

## 7. Chạy (trên máy người dùng)

Quy tắc khi đưa lệnh cho người dùng: dùng đường dẫn thật (kiểm bằng `ls -d`), không để chỗ giữ chỗ; thêm `--revoice` chỉ khi lời đọc vừa đổi và chưa tạo giọng lại; sau khi sửa `engine/scripts/` phải chép sang `~/Desktop/KS26_video_remotion/scripts/`.

Bộ máy dùng chung, cài một lần ở `~/Desktop/KS26_video_remotion` (chép từ `engine/`, rồi `npm install`; Python 3.10+ với `.venv` và `pip install vieneu`). Mọi lesson dùng chung bộ máy này, không chép `node_modules` vào lesson.

```
cd ~/Desktop/KS26_video_remotion && source .venv/bin/activate
python scripts/make_video.py "<thư mục Lesson hoặc Session>"            # giọng (nếu cần) -> kiểm tra -> dựng -> ảnh soát
python scripts/make_video.py "<...>" --no-render                         # chỉ kiểm tra cụm từ + TypeScript (chạy được cả khi chưa có giọng)
python scripts/make_video.py "<...>" --only 7                            # sửa lời cảnh 7 rồi tạo lại giọng cảnh đó
python scripts/tao_giong.py <KICH_BAN> --sample --voices "Hải Đăng,Mai Anh"   # nghe thử giọng
```

- Giọng mặc định: **Hải Đăng** (VieNeu-TTS v3, Apache 2.0, chạy trên CPU). Giọng được tạo từng câu rồi ghép, `timeline.json` ghi mốc từng câu để hình và phụ đề khớp giọng.
- `tao_giong.py` tải mô hình vào `models/` dạng tệp thật: onnxruntime ≥ 1.31 chặn tệp dữ liệu ngoài nằm ngoài thư mục mô hình (bản vá bảo mật), kho đệm Hugging Face dùng liên kết tắt nên sẽ lỗi nếu tải kiểu mặc định. Không hạ phiên bản onnxruntime.
- Lỗi `No option name near '3x4'` của ffmpeg khi ghép `review/sheet.jpg` là vô hại: bộ máy tự dùng `review/sheet.html` thay.
- Giới hạn: phiên làm việc đám mây không cài được npm/pip (bị chặn), shell của máy người dùng là máy Linux riêng nên không chạy được Remotion và VieNeu đã cài cho Mac. Claude chỉ chạy được `--no-render` (Python + TypeScript) và đọc ảnh soát; bước tạo giọng và dựng do người dùng chạy.
- Khi chép tệp sang máy người dùng: công cụ chép có thể giữ bản cũ nếu dùng lại cùng đường dẫn nguồn đã chép trước đó. Luôn chép từ một thư mục tạm mới và so `md5sum` hai phía sau khi chép.

## 8. Soát trước khi giao

- [ ] Mọi cụm từ canh thời điểm khớp và TypeScript không lỗi. `make_video.py` kiểm ba dạng: `at('...')`, `cue: '...'` và mảng bộ đôi `['...', n]`; sửa lời đọc thì phải đối chiếu cả ba dạng.
- [ ] `review/sheet.jpg`: không cảnh nào trống hoặc thiếu khối; không chữ tràn, xuống dòng xấu, đè lên đường kẻ; phụ đề ≤ 2 dòng.
- [ ] Cắt thêm khung hình ở 30% và 60% mỗi cảnh: thứ tự xuất hiện đúng thứ tự lời đọc, hình cuối mỗi cảnh hiện đủ lâu.
- [ ] Số liệu trên hình trùng bài đọc (đã chạy thật ở bài đọc).
- [ ] Thời lượng trong ngân sách mục 3.
- [ ] Không từ cấm, không emoji trong kịch bản và trên hình.
- [ ] `--check`: mỗi cảnh từ cảnh 2 mở bằng câu nối hợp nội dung; lời đọc không còn tên hàm, tên lỗi, từ tiếng Anh ngoài `Python`, `byte`, `mili`, `nano`.

## Đặt tên bằng tiếng Anh (chốt 2026-12-23)

Biến, hàm, lớp, khóa JSON, tên tệp và tên thư mục đều là tiếng Anh có nghĩa, không dùng tiếng Việt kể cả không dấu (`totalPrice`, `exercise_brief.md`, `reading/`). Chữ hiển thị cho sinh viên vẫn là tiếng Việt có dấu. Bảng tên thư mục và tệp: `docs/ks26/KS26_AI_FIRST.md` mục 8; khi mục khác của skill này nêu tên tiếng Việt thì dùng tên trong bảng.
