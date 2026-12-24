---
name: course_from_pm
description: Orchestrator that turns one course PM (Excel) into KS26 learning material written by the agent itself, with no API key and without main.py. Reads the PM into course_spec.yaml, writes one sample lesson for approval, then loops over the harness task list (write, verify, independent review), resumes where the last session stopped, and learns from feedback. Use when the user hands over a PM or says "làm học liệu từ PM", "làm tiếp môn ...", "soát học liệu môn ...". Output language is 100% accented Vietnamese.
---

# Course from PM

One workflow for every agent tool (Claude Code, Antigravity, others). Run every command from the repository root. Talk to the user in Vietnamese.

Covered now: reading, reading questions, lesson quiz, session entrance and exit quiz. Slides, labs, homework, mini projects, video and exams are listed by the harness as "Chưa hỗ trợ". Do not write them unless the user asks for that specific item; then follow its own skill.

## Hard rules

1. You write the content. Never run `main.py` to generate content and never ask for an API key.
2. Write only inside the course folder (and `scratch/`). If a gate, a script or a skill looks wrong, stop that task, report the file and how to reproduce it, and do not edit source code, skills or gates.
3. A task is done only when the harness prints it as done. Never edit files in `reviews/` by hand.
4. The writer never reviews their own work.
5. Do not overwrite a file that a person has edited without their approval. Before you rewrite an existing file that you did not write in this session, ask.
6. Never teach or use anything listed under "Cấm", or a lesson listed under "Lesson chưa học".

## Step 1. Read the PM

If the course already has a `course_spec.yaml` that names a PM, skip to step 3 (or to step 2 if no sample lesson is approved yet).

```bash
python scripts/source_guard.py snapshot
python -m core.harness init --pm "<PM.xlsx>"
```

- Other sheet of the same file: `--sheet "<name>"`. Other folder: `--course-dir "<folder>"`.
- Exit code 1 with errors: nothing was written. Report the listed sessions to the user; do not repair the PM yourself.
- If the command warns about long paths, settle the folder with the user first.
- Fill every empty `title_en` in `course_spec.yaml`: short natural English, no accents, no session or lesson number, at most 60 characters. Folder names come from it.
- Then show the user ONE message: number of sessions per kind, the table of Vietnamese and English names, and every line under "Cần người dùng trả lời". Wait for the answer, and write it into `course_spec.yaml`.

PM changed later: run the same command. It prints the differences and exits 1 without writing. Show them, and after approval run it again with `--update`. Only what changed in the PM since the last run is applied, so answers and hand-made edits are kept; the previous file is saved as `course_spec.yaml.bak`. Do not delete `.pm_snapshot.json`: it is how the command knows. Read the lines about renamed or moved lessons before writing anything: the old folder may hold material of another lesson. Material whose PM text changed goes back to "needs_review".

## Step 2. One sample lesson

The sample is the first lesson of the first theory session. Use the loop in step 3 with `next <spec> --only sNN/lNN`: write the reading, have it reviewed (step 4), and only then do the questions and the lesson quiz appear. Finish and review all three. If no reviewer is available here, stop after the reading and say so. When the three tasks are done, stop and ask the user to read the sample. Record the feedback (step 5). When the user approves, add the line `Lesson mẫu đã duyệt: <ngày>` to the notes file of the course (`notes` in the spec, normally `course_notes.md`). Do not start other lessons before that line exists.

## Step 3. The loop

```bash
python -m core.harness next "<course_spec.yaml>" --limit 3
```

Tasks come lesson by lesson. For each one:

1. Read everything the block names: the skill, the notes of the course, the experience files, the group profile, the KS26 standard `docs/ks26/KS26_AI_FIRST.md`. For questions and quizzes also read the finished readings in the task's dependencies. The placeholders `{{BANNED_WORDS}}` and `{{BANNED_PHRASES}}` in a skill stand for the lists in `core/harness/text_rules.py`. A Python course without a group profile may use the reading builder too (`reading_generator`, section 6).
2. Act on the line "Việc":
   - **viết**: write the target, following the skill. Instructions there about prompts and batches describe the old pipeline; apply its content rules by hand.
   - **sửa**: fix the reason shown under "Lỗi đầu tiên".
   - **soát**: go to step 4.
3. Quizzes: write only the json file, then let the project build the other files.
   ```bash
   python -m core.harness export-quiz "<...>/lesson_quiz/quiz.json" --balance
   python -m core.harness export-quiz "<...>/exit_quiz/exit_quiz.json" --balance
   ```
   Fields of a lesson question: section 2.1 of `quiz_generator`. Fields of a session question: section 4 of `quizz_session`.
4. Run the command under "Kiểm". Fix and rerun until exit code 0.
5. The same task fails its gate three times: record `--result needs-person` with the reason, and take the next task.

Several agents at once: one lesson per agent, each with its own `--only sNN/lNN`. Never two writers on one lesson.

## Step 4. Independent review

The reviewer is a fresh subagent. If the tool has no subagents, the reviewer is a new conversation: say so to the user and stop after writing. Give the reviewer only the material, the task block printed by `next`, the readings it depends on, and this checklist. Do not give it your reasoning.

- Everything in "Nội dung" and "Chuẩn đầu ra" is covered; nothing goes beyond it.
- Nothing under "Cấm" or "Lesson chưa học" is used, including in code, variable names and quiz options.
- Facts are right. Run every code sample and compare its real output with the text.
- Questions can be answered from the reading. Each quiz question has exactly one correct option, and every explanation matches its option.
- The notes of the course and the experience files are respected.

The reviewer answers pass or fail with concrete places and reasons, and records it:

```bash
python -m core.harness review "<course_spec.yaml>" <task id> --result fail --by "<reviewer>" --note "<place and reason>"
```

`pass` is refused while the gate fails or while a reading it depends on is not approved. After a fail, the writer fixes the material and a new review follows. Three fails in a row, or `needs-person`, hand the task to the user. After the user decides, record the outcome with `--by "<user>"`: `pass` accepts it (the gate must pass), `reopen --note "<what to change>"` sends it back to the loop with the count of failures reset.

A review stops counting when the material, a reading it depends on, the PM text of the lesson or the technology of the course changes; when the PM has no scope, also when an earlier lesson is renamed or inserted. Run `export-quiz` before the review, not after: it rewrites the xlsx.

## Step 5. Learn from feedback

1. **Record.** Add one line to `feedback.md` in the course folder for each remark of the user and each failed review: date, task id, error, cause, who raised it.
2. **Use now.** Copy remarks of the user that apply to the whole course into the notes file. `next` then shows that file with every task. No trial is needed.
3. **Propose.** When the same kind of error appears in 2 or more lessons, write a short, concrete rule into `rule_proposals.md` in the course folder, with the tasks where it happened. If a gate could catch it reliably, propose the gate change instead.
4. **Try once.** Two fresh agents rewrite the same faulty part in `scratch/`: one gets the rule, the other does not. A reviewer compares the two versions without being told which is which. Never put a trial version into the course.
5. **Ask.** At the end of the session, show the user each rule, where the error happened and the result of the comparison. The user picks: only this course (notes file), every course with this technology, or drop it.
6. **Store.** Only after that choice, for a rule that serves several courses: read the existing rules on the same topic in `goi_ky_nang_hoc_lieu/skills/lessons_learned/` (`common.md`, `tech/<technology>.md` or `ks26.md`), merge or replace instead of adding a duplicate, and commit it alone with its source in the message. This is the one approved edit outside the course folder; run `source_guard.py verify` before it and `snapshot` again after it, otherwise step 6 reports it as an unwanted change.

One comparison is a hint, not proof. Say so when you show it.

## Step 6. End of the session

```bash
python -m core.harness status "<course_spec.yaml>"
python scripts/source_guard.py verify
```

Report: done, waiting for review, waiting for the user (with reasons), "Chưa hỗ trợ", and the rule proposals. Exit code 0 is the only "course finished". Code 4 means every supported task is done but the course still has unsupported sessions. The next session starts again from step 3.
