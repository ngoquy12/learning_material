---
name: chinese_quiz_homework_builder
description: Step 3 of the Chinese-language resource set. From the lesson analysis and the finished reading, writes and builds the 3 popup video questions, the 5-question lesson quiz (LMS import xlsx plus quiz.json and quiz.md), the per-session homework with grading criteria for every item (homework.md and homework.json), and the 45-question entrance and exit quizzes of a session, using scripts/build_quiz.py, build_homework.py and build_lms_items.py. Use for any request to create or fix quizzes, popup questions or homework of a Chinese course. Output language is 100% accented Vietnamese with Hanzi and pinyin.
---

# Chinese Quiz, Popup and Homework Builder - step 3

Part of the set run by `chinese_lesson_generator` (pipeline, naming, checks). Inputs: `lesson_analysis.json` and the finished `reading.html` of each lesson (these items reuse the words, sentences and names of the reading, so the reading comes first). You write JSON specs (schemas in `reference/lesson_spec.md` sections 4, 5, 7, 8); scripts add labels, answer positions, points, files and checks. Always run from the repo root; the scripts need `core/` of this repo.

## 1. Popup video questions (3 per lesson)

Spec `Video/popup.json`, build:

```
python goi_ky_nang_hoc_lieu/skills/chinese_lesson_generator/scripts/build_lms_items.py popup "<Lesson>/Video/popup.json" --out "<Lesson>/Video"
```

- Single choice, 10 points, 4 options. Each question tests one point the teacher just taught: place it RIGHT AFTER the chapter of the analysis that teaches it (`time` in seconds from the transcript) and set `rewind` to the start of that chapter. Do not spread the marks evenly over the video; when only a proportional estimate was possible, write that in the report.
- The wrong options are real learner errors (a wrong tone, a swapped word order), not random strings. Do not use a distractor that is also correct (check a question such as "Ngày mai anh ấy đi đâu?" for alternative valid wordings). Do not put a word that the course has not taught as an option unless it is clearly wrong and glossed.
- Output `Video/popup_questions.json` has `durationTime` and `questions` exactly as the LMS tool `lms_set_lesson_video` takes them (`chinese_lms_publisher`).

## 2. Lesson quiz (5 questions)

Spec `Quizz lesson/quiz_lesson.json`, build:

```
python goi_ky_nang_hoc_lieu/skills/chinese_lesson_generator/scripts/build_quiz.py lesson "<Lesson>/Quizz lesson/quiz_lesson.json" --out "<Lesson>/Quizz lesson"
python -m core.harness verify "<Lesson>/Quizz lesson" --kind quiz_lesson
```

- A Chinese lesson is a non-code subject: the five labels are `CONCEPT`, `PROCESS_FLOW`, `SPEC_OR_DIAGRAM_TRACE`, `COMPARISON`, `ANTI_PATTERN_DETECTION` in STT order (the script assigns them). Never ask for code.

| STT | Pronunciation lesson | Text lesson |
|---|---|---|
| 1 | Name the parts of a syllable or the class of a sound. | Meaning or polite register of a new word. |
| 2 | Split a given syllable into initial, final, tone. | Correct word order of a question or statement. |
| 3 | Read a small table of sounds and name the group. | Grammatical role of a part of a given sentence. |
| 4 | A pair that differs only by aspiration or by tone. | Two confusable words or patterns. |
| 5 | A syllable without initial, a spelling that is not an initial. | The correct reading or answer against a typical wrong one. |

- Stem at most 220 characters, option at most 110, four options of similar length (longest at most 1.5 times the shortest), the correct option not the unique longest in more than 1 of 5 questions (the script and the gate both check). No "Tất cả đều đúng", no clue repeated from the stem, no letter references, one closing punctuation mark per stem (no `??`).
- Wrong options: tone swapped, aspirated and unaspirated swapped, n and l swapped, word order copied from Vietnamese, wrong register (`你` for a teacher instead of `您`), `bù` kept before a fourth tone. Not random characters.
- `feedback` opens with "Chưa chính xác!" and says which point to revise without giving the key.
- Points: 20 per question (total 100), same for all five.
- LMS title: `<course code> - Session <NN> - Lesson <NN>` where `Session NN` is the number of the TEXTBOOK lesson, not the Buổi position (see the orchestrator, section 2 item 5); the xlsx file name uses the Buổi number. The script prints the title to use on the LMS.

## 3. Homework of a session (once all lessons of the Buổi exist)

Spec `Bài tập về nhà/homework_spec.json`, build:

```
python goi_ky_nang_hoc_lieu/skills/chinese_lesson_generator/scripts/build_homework.py "<Buổi>/Bài tập về nhà/homework_spec.json" --out "<Buổi>/Bài tập về nhà"
```

| Part | Name | LMS type | Level | Items |
|---|---|---|---|---|
| 1 | Luyện phát âm | Ghi âm | Dễ | 3 |
| 2 | Trắc nghiệm | Trắc nghiệm | Dễ | 2 |
| 3 | Sắp xếp câu | Tự luận | Khá | 2 |
| 4 | Viết chữ Hán | Tự luận | Giỏi | 3 |
| 5 | Ngữ pháp | Tự luận | Trung bình | 2 |
| Notebook | Vở viết bài tập | Nộp bài viết tay | Dễ | 1 |

- Every item 10 points; the parts are numbered by position (the script numbers them), and the part title agrees with its position.
- Every item uses only words and structures of this Buổi and earlier ones. A sentence-ordering item gives words separated by ` / ` with one natural answer; when two orders are valid, accept both in the criteria.
- **Grading criteria are required for every item.** The LMS marks free-text and recording items with AI from the prompt and the criteria; an empty criteria field leaves it nothing to grade against. Write the model answer in Hanzi and pinyin, the accepted variants (with or without `请问`), and what loses points (wrong tone mark, missing character, wrong order). For recording items list the sounds or tones that are checked. Criteria are `[["tiêu chí", điểm], ...]` adding up to the item's points; a plain string is allowed only for an all-or-nothing multiple-choice item.
- Multiple-choice items follow the quiz option rules. Hanzi writing items ask for words of the lesson's list and state whether pinyin is also required.
- Multiple-choice options are shuffled by the script (a different correct position per item) and the letters A to D in `answer` and `criteria` follow; write them as in the spec order. A spec already pushed to the LMS keeps `"keep_option_order": true` so a rebuild matches what students see.
- The script writes `homework.md` (for people) and `homework.json` (per item, for pasting into the LMS). The LMS homework dialog has "Nhập từ Excel"; its template columns were not inspected, so download the template from the dialog and use its exact columns; never guess a header row.

## 4. Session entrance and exit quizzes (45 questions each)

Read `goi_ky_nang_hoc_lieu/skills/quizz_session/SKILL.md` for the matrix and the 14-column template. Spec `Quizz session/quiz_session.json` (schema section 5), build:

```
python goi_ky_nang_hoc_lieu/skills/chinese_lesson_generator/scripts/build_quiz.py session "<Buổi>/Quizz session/quiz_session.json" --out "<Buổi>/Quizz session" --dry
python goi_ky_nang_hoc_lieu/skills/chinese_lesson_generator/scripts/build_quiz.py session "<Buổi>/Quizz session/quiz_session.json" --out "<Buổi>/Quizz session"
python -m core.harness verify "<Buổi>/Quizz session" --kind quiz_session
```

- Entrance: 30 old-lesson questions (earlier Buổi) and 15 new-lesson questions; exit: 45 new-lesson questions. Old-lesson questions revisit earlier tones, initials, finals and words; new-lesson questions use only this Buổi.
- Mix four skills over the deck: sound (tone and initial discrimination from a printed description), word meaning, word order, reading a short dialogue. No listening items and nothing that needs audio or a picture: the template cannot hold them.
- Every option carries an explanation, so a student who reviews sees why each wrong option is wrong. The explanations of wrong options may not name a word from a later lesson as if it were taught.
- Do not let the stem leak the answer in its own pinyin: when the options are pinyin, show the stem as Hanzi with a Vietnamese gloss.
- The script shuffles positions evenly, runs the gate rules before writing, and reports "đúng là dài nhất duy nhất" counts (the limit is 11 of 45) and near-duplicate stems (reword until none reaches 60%).
- In the HSK 0-3 course tree there is NO slot for a session-level quiz; the banks live only in the quiz library `/exams-sets-el`, named `XUEBA - Session NN - Entrance Quiz (Ngân hàng 45 câu)` and `... Exit Quiz ...` (NN = book lesson number). Tell the person.

## 5. Done when

All scripts exit 0, `python -m core.harness verify` exits 0 for the quiz folders (exit 2 means a tool is missing: name it, do not count it as a pass), `check_pinyin.py` on the Markdown files shows no error you cannot explain (a Hanzi run followed by Vietnamese words can be a false positive: read the context), and you have read every question once for a fact error: the key, the pinyin and the tone rules against the lesson. The report lists the commands, exit codes and what was not run.
