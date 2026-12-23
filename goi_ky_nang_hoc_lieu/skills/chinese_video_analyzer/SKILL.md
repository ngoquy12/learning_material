---
name: chinese_video_analyzer
description: Step 1 of the Chinese-language resource set. Takes a YouTube link or a video file of a Chinese lesson (pronunciation, text and vocabulary, grammar), gets the transcript and the textbook text, and writes a structured lesson_analysis.json - lesson type, dialogue, vocabulary with pinyin and stroke counts, grammar patterns, teacher warnings, chapters with time marks, and a list of what is uncertain. Use before any reading, quiz or homework is written for a Chinese lesson. Output language is 100% accented Vietnamese with Hanzi and pinyin.
---

# Chinese Video Analyzer - step 1

Part of the set run by `chinese_lesson_generator` (read it first for the pipeline, naming and checks). This step turns a video into DATA. It writes no reading, quiz or homework. Everything later is built from `lesson_analysis.json`, so a word wrong here is wrong everywhere.

## 1. Inputs

- The video: a YouTube link or a local file (mp4, mkv, mov, m4a).
- The position: Buổi, Lesson, course (HSK 0-3 = `XUEBA`). If an LMS connector is available, read the Buổi and Lesson titles and the existing video link from the course tree (`chinese_lms_publisher` section 2) instead of asking.
- Optional but strongly better: the textbook page or slide of the lesson (image or text). The textbook decides every Hanzi, pinyin and meaning that the transcript hears differently.

## 2. Get the source

From the repo root:

```
python goi_ky_nang_hoc_lieu/skills/chinese_lesson_generator/scripts/fetch_video_source.py "<link or file>" --out "output/<course>/Session NN - <name>/Lesson NN - <name>/Nguồn" [--transcript phude.srt] [--frames-every 30]
```

- Exit 0: `source.json` and `transcript.txt` exist. Read them completely.
- Exit 3: there is NO transcript. Do not write anything from the title. Ask the person for one of: the YouTube transcript pasted into a `.txt`, an `.srt` or `.vtt`, a video file (then install `faster-whisper` and rerun), or the textbook page. In a tool with a browser, open the video, press "Hiện bản chép lời" and copy the text with its time marks.
- The script uses `youtube_transcript_api` or `yt-dlp` when installed and a local `faster-whisper` for files; missing tools are skipped, never faked. With `--frames-every N` on a local file it cuts one still every N seconds into `Nguồn/frames/` so that you can read the vocabulary table or textbook shown on screen. For a YouTube link without a downloaded file, take stills from the browser instead.
- Chinese auto-captions are often wrong on homophones, names and numbers. Treat the transcript as a draft: confirm names (王一飞, 陈天中, 白家月, 安妮, 李文 ...), numbers and every word that the teacher writes on screen against the textbook or frames, and put every doubt into `uncertain`.

## 3. Decide the lesson type

Choose from what the teacher actually teaches, not from the lesson title:

| Type | Signs in the video |
|---|---|
| `ngu_am` | Initials, finals, tones, tone change, spelling rules, read-aloud drills, no dialogue. |
| `bai_khoa` | A dialogue is read, a vocabulary list is explained word by word, a sentence pattern follows. |
| `ngu_phap` | One structure with a formula and examples; fold it into a `bai_khoa` reading when the video does so. |

## 4. Write `lesson_analysis.json`

Schema in `reference/lesson_spec.md` section 2 of `chinese_lesson_generator`. Rules:

1. **Dialogue.** Each line with speaker (Hanzi and pinyin), Hanzi, pinyin with tone marks, Vietnamese, and the second at which the teacher reads it. Use the textbook's names exactly.
2. **Vocabulary.** One row per word the teacher explains: Hanzi, pinyin, part of speech in Vietnamese, meaning, stroke count, time mark. Stroke counts only after checking (`check_strokes.py` after the reading exists, or a reference); never estimate. Pinyin by hand and by `pypinyin` (`check_pinyin.py` later), neutral tone without a mark.
3. **Grammar and pronunciation points.** The formula as the teacher states it, the examples used, and the second of the explanation. Keep the teacher's order; the reading follows it.
4. **Teacher warnings.** Every "đừng nói", "hay sai", "khác với tiếng Việt" the teacher says is gold for quiz distractors and for the "Lỗi thường gặp" section: write `wrong`, `right`, `why`.
5. **Chapters.** Split the video into 3 to 7 time ranges with a topic each. These decide where popup questions go (`chinese_quiz_homework_builder`): a popup comes right after a chapter that teaches the tested point.
6. **Known before.** List the Hanzi and words of earlier lessons (the course vocabulary lists in `reference/mau_hsk_0_3.md` and the earlier readings under `output/<course>/`). It is the knowledge boundary for every later resource.
7. **Uncertain.** Everything you could not confirm: unclear audio, a stroke count not yet checked, a time mark that is an estimate, a translation choice (a pronoun rendered by the real relation, for example "em" from a teacher to a student).

## 5. Done when

- `source.json` has segments, `lesson_analysis.json` parses as JSON and every `t` is a number of seconds inside `duration_sec`.
- Every Hanzi in dialogue and vocabulary has pinyin with tone marks and a Vietnamese meaning.
- `uncertain` is filled honestly (an empty list is allowed only when every item was checked against the textbook).
- Report to the person in a few lines: the lesson type chosen and why, number of dialogue lines and words, the `uncertain` items. Then continue with `chinese_reading_builder`, or stop here if they asked only for analysis.
