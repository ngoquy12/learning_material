---
name: chinese_reading_builder
description: Step 2 of the Chinese-language resource set. From lesson_analysis.json, writes reading.json and builds the interactive Rikkei-branded reading.html (pronunciation lesson or text-and-vocabulary lesson with Hanzi, pinyin, Vietnamese gloss, listen buttons, tone chart, tables and a 5-question self-test) with scripts/build_reading.py, then writes the 3 reading questions with answers. Use for any request to create or fix a Chinese reading. Output language is 100% accented Vietnamese with Hanzi and pinyin.
---

# Chinese Reading Builder - step 2

Part of the set run by `chinese_lesson_generator` (pipeline, naming, checks). Input: `Nguồn/lesson_analysis.json`. Output: `Bài đọc/reading.json` -> `Bài đọc/reading.html`, and `Câu hỏi bài đọc/reading_questions.json` -> `.md`.

**You write content, the script writes the page.** Do not write HTML by hand. The frame (logo, red `#be111c`, Space Grotesk and Inter, Noto Sans SC, light mode, sticky table of contents, red progress bar, listen button, `overflow-x-auto` around every table, `lang="zh-CN"` on every run of Hanzi) comes from `scripts/build_reading.py`; brand tokens are in `reference/brand.md`. A valid example is `assets/examples/reading_bai_khoa.json`; the block list and schema are in `reference/lesson_spec.md` section 3.

## 1. Build

```
python goi_ky_nang_hoc_lieu/skills/chinese_lesson_generator/scripts/build_reading.py "<Lesson>/Bài đọc/reading.json" --out "<Lesson>/Bài đọc/reading.html"
python goi_ky_nang_hoc_lieu/skills/chinese_lesson_generator/scripts/check_chinese_reading.py "<Lesson>/Bài đọc/reading.html" --type bai_khoa
```

The builder lists every spec defect and exits 1 (missing field, goals that start with "hiểu" or "nắm được", a table row with the wrong cell count, no or two self-tests, a title with `Lesson 01 -`). The checker then tests the page (structure, tone marks, banned words, emoji, source references, button types). Both must exit 0. Fix the spec and rebuild; never patch the HTML.

## 2. Page content

- `eyebrow`: `HSK 1 (HSK 3.0) · Buổi N · Lesson NN` in normal case. `title_zh` is the Hanzi title, `title_vi` the clean topic (no `Lesson 01 -`). `lead` is one sentence naming the concrete items ("11 thanh mẫu đầu tiên: b p m f · d t n l · g k h").
- `goals`: 3 to 5 bullets that start with a measurable verb (mô tả, tách, phân nhóm, phân biệt, đọc đúng, viết, đặt câu).
- Sections are numbered `h2`; each has `sub`, a short bilingual line such as `课文 · Hội thoại gốc`. At least 5 sections; 15-minute budget, 1,500 to 2,000 words of Vietnamese prose plus tables (the checker warns above 2,000). Cut side topics before cutting examples.
- Order of the last three sections is fixed: `Lỗi thường gặp` (a table Sai, Đúng, Giải thích; use the teacher warnings of the analysis), `Luyện tập` (`h3 "{n}.1. ..."` read-aloud or role-play `drill`, then the `selftest` block with exactly 5 questions, at least 3 using only data printed in this reading), `Tóm tắt` (4 to 6 flat bullets with Hanzi and pinyin for each key item).

### Sections by type

`ngu_am` (observed, 10 sections): 1 Khái quát (what the topic is, a table of 3 sample words), 2 Pinyin và Hán tự (one worked example with three labelled lines), 3 Cấu tạo âm tiết (formula plus a table comparing with a Vietnamese syllable), 4 What the target sound class is, 5 Groups by place of articulation (table), 6 The decisive contrast (aspirated versus unaspirated; a pair table with meaning), 7 Detailed pronunciation guide (table with a "gần giống âm Việt" column), 8 Lỗi người Việt hay mắc (table), 9 Luyện tập, 10 Tóm tắt. Use the `tone_chart` block in a tone lesson.

`bai_khoa` (observed, 9 sections): 1 Bài khóa (a `scene`, then `dialogue`), 2 Từ vựng (`vocab` table: `# | Từ | Pinyin | Từ loại | Nghĩa | Số nét`), 3 Giải thích từ vựng (one `h3` per word: composition, position in the sentence, one example), 4 Mẫu câu (a `formula`, then a table of 3 sentences), 5 The question pattern of the lesson, 6 A contrast of two confusable words with a "dùng khi" column, 7 Lỗi thường gặp, 8 Luyện tập, 9 Tóm tắt. A lesson of fewer than 9 sections is allowed if the video teaches less; the checker only warns.

### Rules for Chinese

- Simplified characters only. Traditional appears only in a lesson that explains the two systems, paired with the simplified form and labelled "phồn thể".
- Hanzi always travels with pinyin and meaning. Pinyin has tone marks (`nǐ hǎo`), never numbers (`ni3`). Neutral tone has no mark (`míngzi`). Syllables of one word are written together. `ü` is written `ü` (`lǜ`, `nǚ`) except after j, q, x, y where Pinyin writes `u` (`qù`, `xué`). `y` and `w` are spelling conventions, not initials: say so once in a `Góc chuyên gia:` note.
- Tone change. Tables show the base tone; a third-tone sequence is read as second plus third. Add one note under the first table that contains it; do not rewrite the pinyin. 不 and 一 show the tone they are read with (`bú shì`, `yí gè`) and the neutral middle in A 不 A and A 一 A (`hǎo bu hǎo`, `kàn yi kàn`).
- The "gần giống âm Việt" column is labelled approximate and an expert note states where the Vietnamese letter misleads (b, d, g are unaspirated and unvoiced; k is an aspirated stop, not "kh").
- Vietnamese gloss for every word and sentence. A pronoun is translated by the real relation when natural (a teacher to a student says "em"); say so in one note.
- Stroke counts per character, `请 10 · 问 6` for a multi-character word, only after checking (`scripts/check_strokes.py`). Never estimate.
- Dialogue lines use the textbook names exactly and carry a listen button (the builder adds it). Listen buttons use the browser voice (`zh-CN`); the page adds the disclaimer. No `▶` glyph, no emoji.
- Callout labels: `Mẹo nhớ:`, `Lưu ý:`, `Góc chuyên gia:`, `Thử nghiệm:`, `Tin vui cho người Việt:`. Kinds: `note` amber, `err` rose, `good` emerald, `tip` sky. No square-bracket tags (`[NOTE]`), no all-capital labels.
- **No source references.** Never write "trên slide", "trong video", "theo bài giảng", "ở phần trên". Each statement stands alone.
- Knowledge boundary: only words and grammar taught up to this lesson (`known_before`). A later word may appear only glossed in place and never in the self-test.
- Diagrams are inline SVG or tables, never an image of text. The builder draws the tone chart; for any other figure add a `table` or ask for a new block type rather than hand-writing HTML.
- Sentence style: Vietnamese sentences and list items end with a period; Chinese ones end with `。`, `？` or `！`. Sentence Case for headings and labels.

## 3. Reading questions (3, with answers)

Write `Câu hỏi bài đọc/reading_questions.json` (schema `reference/lesson_spec.md` section 6) and build:

```
python goi_ky_nang_hoc_lieu/skills/chinese_lesson_generator/scripts/build_lms_items.py reading-questions "<Lesson>/Câu hỏi bài đọc/reading_questions.json" --out "<Lesson>/Câu hỏi bài đọc"
```

- Exactly 3 questions that prove the person READ this page: each quotes a line, number, name or table row of this reading (a phone number of the dialogue, a speaker, a pinyin pair), so that a search engine or a generic model cannot answer it.
- Question 1 asks what a real excerpt means or does. Question 2 changes exactly ONE value of the same excerpt and asks for the new result. Question 3 uses a boundary value or a typical mistake of the same excerpt and asks for the error and the fix.
- Never print the level names (Thông hiểu, Vận dụng, Phân tích). A question starts with its real content and asks one thing.
- Answer: 2 to 4 lines, each starting with `- ` and ending with a period (`。 ？ ！` for a Chinese sentence): the mechanism, the computed result and, for question 3, the fix.
- No textbook question ("Pinyin là gì?"). No concept outside this lesson.

## 4. Done when

`build_reading.py` and `check_chinese_reading.py` exit 0, `build_lms_items.py reading-questions` exit 0, and by hand: every Hanzi and pinyin pair against the textbook, every translation against the source, every self-test answer against the text it asks about. In a browser press every "Nghe" button, open every self-test item, check the console and a 390 px width for horizontal scroll. Report the commands and exit codes you ran and what you did not run.
