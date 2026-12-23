---
name: slide_deck
description: Build the lecture slide deck file (slide.pptx, "Slide bai giang") for a session. The agent writes ONLY a slides.json of content; the project's deck builder applies the Rikkei template, and two scripts lint the data and measure/render the result. Use for any request to create or fix a PowerPoint lecture deck from lesson readings. Not for slides.html (use slide_html). Output language is 100% accented Vietnamese.
---

# Slide Deck Skill (.pptx) — Rikkei Education

## 0. Rules that override your defaults

1. **You do not design.** Colors, fonts, layouts, card shapes, code-block colors and logos come from `templates/pptx/SLIDE TEMPLATE.pptx` through `core/renderers/pptx/deck_engine.py`. Never choose a palette. Never add gradients, shadows, glass or blur effects, colored icons, emoji, accent bars, single-side borders, centered paragraphs, extra decorative shapes or your own layouts.
2. **You write data, not slides.** Your only creative output is `slides.json`. Do not generate the file with python-pptx `add_slide`, another library, or hand-written XML.
3. **Do not report done until** the checker reports 0 errors **and** you have looked at the rendered contact sheets (`sheet_N.png`) yourself. A passing script does not prove the slides look right.
4. **Content comes from the lesson readings.** Do not invent facts, code, numbers or examples. Use only concepts taught up to the current lesson (`allowed_scope`); never introduce a later concept.

## 1. Inputs

Session title, course name, session number, the finished `reading.md`/`reading.html` of every lesson in the session, and the output folder (`.../Slide bai giang/`). If something is missing, ask before writing.

## 2. Procedure

1. Read every lesson reading. List the deck outline first: for each slide, its `type`, h1 and h2.
2. Write `slides.json` (`{"slides": [...]}`) following `reference/slide_types.md`. Start from `reference/example_slides.json`.
3. Build (this also lints the data and stops on errors):
   ```bash
   python goi_ky_nang_hoc_lieu/skills/slide_deck/scripts/build_deck.py slides.json "<session folder>/Slide bai giang/slide.pptx"
   ```
4. Check and render:
   ```bash
   python goi_ky_nang_hoc_lieu/skills/slide_deck/scripts/check_deck.py "<...>/slide.pptx" --json slides.json --render
   ```
   It prints errors/warnings and writes `slide_anh/sheet_N.png` (6 slides per image).
5. View every sheet. Fix the JSON (not the pptx) and repeat from step 3. At most 3 rounds; report remaining warnings to the user honestly.
6. Deliver only `slide.pptx` in the session folder; keep `slides.json` and the image folder in scratch space.

Do not run the project pipeline `main.py` to make slides when working as an IDE agent; this skill replaces it.

In the project pipeline (`agents/creators/slide_deck_creator.py`) the same rules run automatically: the block below is appended to the stage 1 and stage 2 prompts, stage 2 output is linted with `deck_lint.py` and regenerated with the concrete errors (up to 3 attempts), and the built deck is judged by the `slide_pptx` gate of `core.harness`.

## 3. Mandatory deck structure (14 to 18 slides)

| Position | type | Notes |
|---|---|---|
| 1 | `cover` | session tag, session title, course name; nothing else |
| 2 | `agenda` | numbered `1.`, `2.`; at most 7 items |
| 3 | `objectives` | 4-5 goals, each starts with a measurable verb (Giải thích được, Viết được, Phân biệt được...), no CLO codes |
| 4... | content | mix of `code_right_card`, `code_trace_table`, `comparison_2col`, `grid2x2`, `flowchart`, `timeline`, `interactive` |
| n-3 | `glossary_table` | only when 6 or more new terms |
| n-2 | `exercises` | before the summary, never merged into it |
| n-1 | `summary_2col` | key rules only |
| n | `closing` | |

The target is 14-18 slides. The linter treats a count outside 12-20 as an error and a count outside 14-18 as a warning; decks generated before this rule (12-13 slides) are accepted but should be regenerated when the lesson has room for more content.

Choose the type by the nature of the content: process or branching → `flowchart`; stages over time → `timeline`; A versus B → `comparison_2col`; state changing step by step → `code_trace_table`; one code example with explanation → `code_right_card`; four parallel concepts → `grid2x2`. Do not repeat the same type for every slide.

## 4. Rules for the model (loaded into the pipeline prompts)

Everything between the two markers is appended verbatim to the stage 1 and stage 2 prompts of the pipeline. Write each rule as a short command with a number; keep the rest of this file for people.

<!-- PIPELINE-RULES:BEGIN -->
Các giới hạn dưới đây được kiểm tự động bằng deck_lint.py; vượt giới hạn thì lần sinh bị trả lại kèm danh sách lỗi cụ thể và phải sinh lại.

NỘI DUNG
- Chỉ dùng nội dung của bài đọc trong dữ liệu đầu vào. Không bịa sự kiện, số liệu, mã nguồn hay ví dụ.
- Chỉ dùng khái niệm đã dạy đến bài hiện tại (allowed_scope). Không đưa vào khái niệm thuộc forbidden_scope hay bài sau. Khi prompt có hai danh sách này thì đó là ranh giới cứng.
- Dùng MỘT ví dụ xuyên suốt: lặp lại kịch bản và dữ liệu của bài đọc ở mọi slide; không đổi bối cảnh giữa chừng.

CẤU TRÚC
- Tổng 14-18 slide. Thứ tự cố định: cover, agenda, objectives, các slide nội dung, glossary_table (chỉ khi có từ 6 thuật ngữ mới trở lên), exercises, summary_2col, closing.
- agenda: tối đa 7 mục, đánh số "1.", "2.".
- objectives: 4-5 mục tiêu, mỗi mục bắt đầu bằng một động từ đo được (Giải thích được, Viết được, Phân biệt được, Tính được). Không dùng mã CLO.
- Cứ sau 3 slide nội dung phải có một slide interactive (predict_outcome, find_the_bug hoặc quick_quiz). Không để 4 slide nội dung liên tiếp thiếu slide interactive. quick_quiz có 3-5 phương án, không gắn tiền tố "A.", "B."; đáp án chỉ nằm ở trường answer.
- Chọn loại slide theo bản chất nội dung; không lặp một loại cho mọi slide.

TIÊU ĐỀ
- h1 = số phần và tên phần, kèm "— n/m" khi một phần chiếm nhiều slide, dưới 60 ký tự. Ví dụ "4. Kết nối mysql2 — 1/2". Slide cover, agenda, objectives, interactive, glossary_table, exercises, summary_2col, closing không cần số phần.
- h2 = MỘT câu khẳng định nêu điều người học rút ra, dưới 100 ký tự (nên khoảng 70), không trùng với h2 khác trong bộ slide. Nhãn chủ đề ("Khái niệm và đặc điểm") là sai.

MẬT ĐỘ
- Tối đa 5 ý mỗi slide, mỗi ý là cụm ngắn khoảng 30 từ, tối đa 150 ký tự. Lời giải thích dài đưa vào notes.
- card_items, left_items, right_items: 5 mục. exercises và references: 3 mục, mỗi mục tối đa 95 ký tự. goals: 5. grid2x2: 4 ô. flowchart: 7 nút. timeline: 6 mốc. Bảng: 8 hàng.

GHI CHÚ GIẢNG (notes)
- Mỗi slide có notes 3-5 câu: lời chuyển ý, ý cần nói thành lời, một phép so sánh đời thường, một câu hỏi cho lớp. Không lặp lại chữ trên slide.
- Câu cuối của notes kết thúc bằng thời lượng viết đúng dạng [~N phút], có dấu, ví dụ [~2 phút].

MÃ NGUỒN
- Tối đa 12 dòng mỗi khối mã, khoảng 45 ký tự mỗi dòng; comparison_2col tối đa 5 dòng mã mỗi bên.
- Mã lấy nguyên văn từ bài đọc, đúng như đã viết. Định danh (biến, hàm, lớp) bằng tiếng Anh; chú thích ngắn.

NGÔN NGỮ
- Tiếng Việt có dấu đầy đủ. Không emoji, không thẻ ngoặc vuông kiểu [NOTE] hay [TIP], không chữ IN HOA toàn cụm.
- Không viện dẫn tài liệu khác ("trong slide trước", "theo bài đọc", "nhìn vào slide 3").
- Banned words: nhé, bẫy lập trình, bẫy cú pháp, bẫy logic, bẫy lỗi, thần thánh, bí kíp, tất tần tật, bảo bối, thân mến, thực chiến, gotcha, anti-pattern, khám phá, tuyệt vời, chinh phục, bứt phá, làm chủ, giải mã, hành trình.
- Banned fluff: "hãy cùng", "như vậy chúng ta thấy", "thú vị là".
- Technical claims are exact and checkable: name the error the runtime actually raises and the output it actually prints; never write vague effects such as "chương trình bị treo", "cạn tài nguyên" or "sập" unless the code really runs forever. Quadratic growth is "tăng theo bình phương", never "cấp số nhân" or "hàm mũ". A single line is not automatically constant time when a built-in call or a slice walks the data; say so. When a claim holds only under a condition (sorted input, worst case, all items valid), state the condition. Numbers shown as expected output must be the numbers the code really produces.
<!-- PIPELINE-RULES:END -->

## 5. Builder limits (do not fight them)

The builder keeps a fixed layout and silently cuts text beyond these limits; the linter treats each of them as an error so nothing is lost without notice.

| Field | Limit |
|---|---|
| `card_items`, `left_items`, `right_items` | 5 items, 150 characters each |
| `exercises`, `references` | 3 items, 95 characters each |
| `goals` | 5 |
| `grid2x2.items` | 4 |
| `flowchart.nodes` | 7 |
| `timeline.milestones` | 6 |
| `comparison_2col` code | 5 lines per side |
| code blocks | 12 lines |
| table rows (`code_trace_table`, `glossary_table`) | 8 |

Fixed sizes of the engine (14-18 pt for body text, 14 pt code) are intentional. If text does not fit, cut words or split the slide; never shrink fonts.

## 6. What the scripts check

- `deck_lint.py` (run by `build_deck.py` and by the pipeline after stage 2): slide order and count, unique h2, h1 and h2 length, part number in h1, notes with 3 sentences or more and `[~N phút]`, items beyond builder limits, agenda and objectives counts, code length, emoji, banned words, bracket tags, ALL CAPS, references to other materials, interactive cadence.
- `check_deck.py`: on the built file, emoji, banned words, ALL CAPS, font size, shapes beyond the slide, notes present. With `--render` on Windows with PowerPoint: measured text overflow, text touching the footer zone, overlapping text, and PNG export plus contact sheets. Without PowerPoint it only estimates and prints a warning: then you must render the slides with another tool and view them.
- They do **not** judge whether the content is correct or the layout is pleasant. That is your visual review.
- Before reporting the deck done, run the verification gate: `python -m core.harness verify <deck.pptx> --kind slide_pptx` (add `--render` on Windows with PowerPoint; exit 0 required; exit 2 means a tool was missing, so name it and do not claim verified).

## 7. Reference files

- `reference/slide_types.md` — JSON fields of every slide type.
- `reference/example_slides.json` — a complete 15-slide deck that passes the checks.

## Đặt tên bằng tiếng Anh (chốt 2026-12-23)

Biến, hàm, lớp, khóa JSON, tên tệp và tên thư mục đều là tiếng Anh có nghĩa, không dùng tiếng Việt kể cả không dấu (`totalPrice`, `exercise_brief.md`, `reading/`). Chữ hiển thị cho sinh viên vẫn là tiếng Việt có dấu. Bảng tên thư mục và tệp: `docs/ks26/KS26_AI_FIRST.md` mục 8; khi mục khác của skill này nêu tên tiếng Việt thì dùng tên trong bảng.
