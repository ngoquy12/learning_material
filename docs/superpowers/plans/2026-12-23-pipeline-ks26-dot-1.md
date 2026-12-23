# Pipeline KS26, đợt 1 (nền tảng, bài đọc, câu hỏi, quiz) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `python main.py --pm ...` sinh bài đọc, câu hỏi bài đọc, quiz lesson và quiz buổi đúng KS26 cho mọi môn, và không ghi đè học liệu đang có.

**Architecture:** `core/course_layout.py` là nguồn duy nhất của tên thư mục và tệp. `core/reading_budget.py` là nguồn duy nhất của số từ, số phút và cách đo; prompt, bộ kiểm lúc sinh và cổng harness đều đọc từ hai tệp này. Bộ dựng trang hiện có được giữ, thêm khối KS26 rồi áp lớp thiết kế bằng `apply_design.py`.

**Tech Stack:** Python 3.10+, pydantic 2, Jinja2, BeautifulSoup, openpyxl, pytest. Không thêm thư viện.

**Spec:** `docs/superpowers/specs/2026-12-23-pipeline-ks26-design.md` (mục 4, 5, 8, 9). Mục 6 và 7 (đợt 2, 3) **không** thuộc kế hoạch này.

## Global Constraints

- Không sửa `core/sandbox/`, các skill `chinese_*`, và nội dung có sẵn trong `output/`.
- Tên mới: `reading/`, `reading_questions/`, `lesson_quiz/` (`quiz.md`, `quiz.json`, `lesson_quiz_s01_l01.xlsx`), `entrance_quiz/entrance_quiz.md|.xlsx`, `exit_quiz/exit_quiz.md|.xlsx`; thư mục `Session 01 - <English title>`, `Lesson 01 - <English title>`.
- Bài đọc: mục tiêu 1.000–1.300 từ không tính mã, trần 1.400; lesson đầu môn trần 1.700. Tối đa 15 phút; lesson đầu môn 16 phút. Dưới 1.000 từ là cảnh báo, dưới 600 từ là lỗi. Không nới 20%. Tối đa 3 khung chạy, 1 mô phỏng; đúng 2 câu tự kiểm tra; "Học cùng AI" ≤ 80 từ, đúng 2 ý.
- Phút đọc = từ / 150 + dòng mã / 20 + 0,5 × khung chạy + 2 nếu có mô phỏng.
- Câu hỏi bài đọc: 3 câu. Quiz lesson: 5 câu, 30 giây mỗi câu. Quiz buổi: 45 câu mỗi bộ, chỉ cho buổi lý thuyết; buổi lý thuyết đầu tiên chỉ có bộ cuối giờ. Mẫu import LMS không đổi.
- Nội dung ra: tiếng Việt có dấu, không emoji. Thiếu công cụ kiểm thì báo "bị bỏ qua", không tính là đạt.
- Test khẳng định hành vi cũ được **sửa theo KS26, không xóa**. Không gọi LLM thật trong test.
- **Chạy test ở bản clone có đường dẫn ngắn** (bản hiện tại dài khoảng 195 ký tự, vượt giới hạn 260 của Windows). Mốc trước khi bắt đầu: 1.646 passed, 4 skipped.
- Không chạy `scripts/sync_agent_entrypoints.py` (thiếu `--check`) ở bản đường dẫn dài: nó xóa nhầm 4 wrapper skill.
- Nhánh `feat/pipeline-ks26`, mỗi task một commit, thông điệp kết bằng `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`. Không gộp vào `main` trước khi xong ba đợt.

## Quyết định thêm khi lập kế hoạch

1. **Tên thư mục của đợt 2 và 3 chưa đổi.** `course_layout` chứa đủ mọi tên và số đợt của từng loại, nhưng chỉ loại thuộc đợt đã bật mới dùng tên mới. Nếu không, bước kiểm đầu vào sẽ chặn chính các thư mục `Bài tập/`, `Slide bài giảng/` mà pipeline còn đang tạo. Script chuyển đổi dùng chung bảng này, nên đợt sau chạy lại script để chuyển phần còn lại.
2. **Giữ bản cũ theo từng phần.** Lesson có bài đọc nhưng thiếu quiz thì chỉ sinh quiz. Ngoại lệ: lesson có điểm lưu KS26 chưa hoàn tất (đang dở hoặc bản nháp) thì chạy tiếp như hiện nay. Đợt 1 áp cho bài đọc, câu hỏi, quiz lesson, `SCRIPT.md` và quiz buổi; slide, lab, bài tập được áp khi tới đợt của chúng.
3. **Tỷ lệ từ của 5 mục** đổi thành 0,11 / 0,34 / 0,24 / 0,14 / 0,17 của 1.300 từ, vì Mục 5 có thêm khối AI 80 từ.
4. **Tệp trong `Quizz session/` không rõ đầu giờ hay cuối giờ** được chuyển vào `legacy/Quizz session/` và in ra.

## Review Focus

1. Môn có hơn 9 buổi, thư mục tên trần hoặc hai thư mục cùng số: `Session 01` không được nhận nhầm `Session 010`; trùng số thì dừng và nêu cả hai tên (Task 1).
2. LLM dịch tiêu đề trả thiếu mục, còn dấu tiếng Việt hoặc có ký tự cấm của Windows: buổi đó dùng tên trần kèm cảnh báo, không hỏng cả môn (Task 2).
3. Bộ quiz có tệp đánh dấu `*.needs_review.json`: đổi tên tệp quiz phải đổi cả tệp dấu, nếu không bản nháp thành "đạt" (Task 3).
4. Tệp giữ chỗ (`<!-- Empty outline ... -->`, `[]`, `quiz.md` chỉ có tiêu đề) không được coi là nội dung, nếu không pipeline bỏ qua cả môn mới (Task 6).
5. Chạy `--session "Session 03"` hoặc môn mở đầu bằng buổi Định hướng: "lesson đầu môn" và "buổi lý thuyết đầu tiên" phải tính trên toàn bộ PM, không trên phần đã lọc (Task 7 và 11).

## Cấu trúc tệp

| Tệp | Trách nhiệm |
|---|---|
| `core/course_layout.py` (mới) | Tên thư mục, tên tệp, bảng cũ → mới, tìm thư mục theo số buổi |
| `core/course_titles.py` (mới) | Dịch tiêu đề cả môn trong một lần gọi |
| `core/course_migration.py`, `scripts/migrate_course_to_ks26.py` (mới) | Lập, thực hiện, hoàn tác kế hoạch đổi tên |
| `core/existing_content.py` (mới) | Phần nào của lesson, buổi đã có nội dung thật |
| `core/course_profiles.py` (mới) | Chọn hồ sơ nhóm môn |
| `core/renderers/reading/ks26_blocks.py`, `ks26_design.py` (mới) | Khối định hướng, "Học cùng AI", thẻ và hộp thoại; áp lớp thiết kế |
| `core/reading_budget.py` | Số từ, số phút, đo Markdown và HTML |

---

### Task 1: `course_layout` và tìm thư mục buổi, lesson

**Files:**
- Create: `core/course_layout.py`
- Modify: `core/harness/registry.py:28` (nhập lại `normalize_name` từ `course_layout`)
- Test: `tests/test_course_layout.py`

**Interfaces — Produces:**
```python
ACTIVE_STAGE: int = 1
@dataclass(frozen=True)
class Folder: kind: str; new: str; old: tuple[str, ...]; stage: int
FOLDERS: dict[str, Folder]
def normalize_name(name: str) -> str
def folder_name(kind: str) -> str                       # tên mới nếu stage <= ACTIVE_STAGE, ngược lại old[0]
def kind_of_folder(name: str) -> str | None             # nhận tên mới, tên cũ có dấu và không dấu
def is_retired_name(name: str) -> bool                  # tên cũ của loại đã bật
def file_name(kind: str, ext: str, session_id: str = "", lesson_id: str = "") -> str
def find_numbered_dir(parent: Path, item_id: str) -> Path | None
def session_path(course_dir: Path, session_id: str, title_en: str = "") -> Path
def lesson_path(session_dir: Path, lesson_id: str, title_en: str = "") -> Path
class LayoutError(ValueError)
```

`FOLDERS` (kind: tên mới; tên cũ; đợt):

| kind | mới | cũ | đợt |
|---|---|---|---|
| `reading` | `reading` | `Bài đọc` | 1 |
| `reading_questions` | `reading_questions` | `Câu hỏi bài đọc` | 1 |
| `lesson_quiz` | `lesson_quiz` | `Quizz lesson` | 1 |
| `entrance_quiz`, `exit_quiz` | trùng kind | `Quizz session` | 1 |
| `homework`, `practice_exercises` | `homework`, `legacy` | `Bài tập` | 2 |
| `lab_guide` | `lab_guide` | `Bài thực hành` | 2 |
| `practice_quiz` | `legacy` | `Câu hỏi Quizz` | 2 |
| `slide_pptx`, `slide_html` | `slides` | `Slide bài giảng`; `Bài giảng trên lớp` | 3 |
| `video` | `video` | `Video` | 3 |
| `mini_project` | `mini_project` | `Mini project` | 3 |
| `exam_practical`, `exam_mcq`, `exam_oral`, `entrance_test`, `srs` | `legacy` | `Đề thi thực hành`; `Đề thi trắc nghiệm`; `Câu hỏi vấn đáp`; `Bài kiểm tra đầu giờ`; `Tài liệu đặc tả SRS` | 3 |

`kind_of_folder` trả loại đầu tiên trong bảng khi một tên ứng với nhiều loại (`slides`, `Bài tập`), và trả `None` với `legacy`, `Quizz session`; hai tên này có xử lý riêng ở Task 3 và 4.

- [ ] **Step 1: Viết test**

```python
def test_folder_name_follows_active_stage():
    assert folder_name("reading") == "reading"
    assert folder_name("homework") == "Bài tập"
    assert is_retired_name("Bai doc") and is_retired_name("Quizz session")
    assert not is_retired_name("Bài tập") and not is_retired_name("reading")

def test_file_names():
    assert file_name("reading", "html") == "reading.html"
    assert file_name("lesson_quiz", "xlsx", "Session 01", "Lesson 01") == "lesson_quiz_s01_l01.xlsx"
    assert file_name("lesson_quiz", "json") == "quiz.json"
    assert file_name("exit_quiz", "xlsx") == "exit_quiz.xlsx"

def test_existing_folder_kept_as_is(tmp_path):
    (tmp_path / "Session 01 - Tên cũ").mkdir()
    (tmp_path / "Session 010").mkdir()
    assert session_path(tmp_path, "Session 01", "New Title").name == "Session 01 - Tên cũ"
    assert session_path(tmp_path, "Session 02", "Lists").name == "Session 02 - Lists"
    assert session_path(tmp_path, "Session 03").name == "Session 03"

def test_duplicate_number_stops(tmp_path):
    (tmp_path / "Session 01 - A").mkdir(); (tmp_path / "Session 1 - B").mkdir()
    with pytest.raises(LayoutError, match="Session 01 - A.*Session 1 - B"):
        find_numbered_dir(tmp_path, "Session 01")
```

- [ ] **Step 2:** `python -m pytest tests/test_course_layout.py -q` → FAIL (chưa có module).
- [ ] **Step 3:** Viết module. So số buổi bằng số nguyên với mẫu `^(session|lesson)\s*0*(\d+)(?!\d)`. Các hàm `*_path` chỉ trả đường dẫn, không tạo và không đổi tên thư mục.
- [ ] **Step 4:** Chạy lại test trên cùng `tests/harness/test_registry.py` → PASS.
- [ ] **Step 5:** Commit `feat: course_layout la nguon duy nhat cua ten thu muc hoc lieu`.

### Task 2: Tên Session, Lesson tiếng Anh

**Files:**
- Create: `core/course_titles.py`
- Modify: `cli/curriculum_parser.py:41-64` (bỏ `get_or_rename_sanitized_folder`), `397-656`; `cli/commands/workflow_cmd.py:297,403,607-608,706-707,750-751,804,913,1016`; `agents/creators/common_utils.py:668` (`get_lesson_dir` gọi `course_layout`); `main.py:14-15`; `agents/creators/blueprint_creator.py:197`
- Test: `tests/test_course_titles.py`

**Interfaces:**
- Consumes: `session_path`, `lesson_path`, `find_numbered_dir`.
- Produces:
```python
def translate_course_titles(sessions: list[dict], course_dir: Path, llm=None) -> dict[tuple[str, str], str]
    # khóa ("Session 01", "") cho buổi, ("Session 01", "Lesson 02") cho lesson
def clean_english_title(text: str) -> str               # "" nếu không dùng được
```
Mỗi session, lesson trong danh sách mang thêm `title_en`; state mang `session_title_en`, `lesson_title_en`. `title` không đổi.

- [ ] **Step 1: Viết test** (`llm` là hàm giả đếm số lần gọi)

```python
def test_one_call_for_whole_course(...):      # 3 buổi, 5 lesson, chưa có thư mục
    assert calls == 1 and titles[("Session 02", "")] == "Linked Lists"
def test_no_call_when_all_folders_exist(...): assert calls == 0
def test_llm_error_gives_bare_names(capsys):  assert titles == {} and "CẢNH BÁO" in capsys.readouterr().out
def test_partial_and_dirty_answers():
    # thiếu Session 02; Session 03 trả "Danh sách liên kết"
    assert ("Session 02", "") not in titles and ("Session 03", "") not in titles
def test_clean_title():
    assert clean_english_title('Session 01 - I/O: Files?') == "I O Files"
    assert clean_english_title("Biến và kiểu") == ""
    assert len(clean_english_title("word " * 40)) <= 60
def test_lesson_dir_same_for_state_and_cli(tmp_path):
    assert get_lesson_dir(state) == lesson_path(session_path(course, sid, sen), lid, len_)
def test_pm_title_change_does_not_rename(tmp_path):   # thư mục cũ giữ nguyên sau khi đổi title trong PM
```

- [ ] **Step 2:** Chạy test → FAIL.
- [ ] **Step 3:** Viết `course_titles`, gọi một lần trong `execute_course_workflow` ngay sau khi có `course_dir`, trên `all_sessions` chứ không trên danh sách đã lọc. Đổi mọi lời gọi cũ sang `course_layout`; xóa hàm tự đổi tên và phần xuất lại của nó.
- [ ] **Step 4:** `python -m pytest tests/test_course_titles.py tests/test_course_version.py tests/test_write_state_artifacts.py -q` → PASS; `grep -rn get_or_rename_sanitized_folder --include=*.py .` không còn kết quả.
- [ ] **Step 5:** Commit `feat: thu muc Session, Lesson dat ten tieng Anh, bo tu doi ten`.

### Task 3: Chặn môn tên cũ và script chuyển đổi

**Files:**
- Create: `core/course_migration.py`, `scripts/migrate_course_to_ks26.py`
- Modify: `cli/commands/workflow_cmd.py:214` (gọi `ensure_ks26_layout` trước `mkdir`, trước mọi lời gọi LLM)
- Test: `tests/test_course_migration.py`

**Interfaces — Produces:**
```python
JOURNAL_NAME = ".ks26_migration.json"
@dataclass(frozen=True)
class Move: source: Path; target: Path
@dataclass
class MigrationPlan: moves: list[Move]; conflicts: list[str]; notes: list[str]
def find_retired_folders(course_dir: Path) -> list[Path]
def plan_migration(course_dir: Path) -> MigrationPlan
def apply_migration(course_dir: Path, plan: MigrationPlan) -> Path   # trả tệp nhật ký
def undo_migration(course_dir: Path) -> int                          # số tệp đã trả về chỗ cũ
def ensure_ks26_layout(course_dir: Path) -> None                     # ném LegacyLayoutError
class LegacyLayoutError(RuntimeError)
```
CLI: `python scripts/migrate_course_to_ks26.py <thư mục môn> [--apply | --undo]`; mã thoát 0 đạt, 1 có xung đột hoặc lỗi.

Quy tắc tên tệp: `quizz_dau_gio.*`, `*Dau_Gio*` → `entrance_quiz.*`; `quizz_cuoi_gio.*`, `*Cuoi_Gio*` → `exit_quiz.*`; `Quizz_SessionNN_LessonNN.xlsx` → `lesson_quiz_sNN_lNN.xlsx`; tệp khác giữ tên. Hậu tố `.needs_review.json` đi theo tệp gốc của nó. `Câu hỏi Quizz/` nằm **trong một lesson** là tên cũ hơn của quiz lesson nên cũng chuyển vào `lesson_quiz/`; nằm trực tiếp trong buổi thì để đợt 2.

- [ ] **Step 1: Viết test** trên môn giả trong `tmp_path`

```python
def test_plan_is_dry_run():                 # cây thư mục trước và sau plan_migration giống hệt
def test_apply_renames_and_splits_session_quiz():
    assert (s1 / "entrance_quiz/entrance_quiz.xlsx").exists() and (s1 / "exit_quiz/exit_quiz.md").exists()
    assert (l1 / "lesson_quiz/lesson_quiz_s01_l01.xlsx").exists() and not (s1 / "Quizz session").exists()
def test_needs_review_marker_follows_file():
    assert needs_review_path(l1 / "lesson_quiz/lesson_quiz_s01_l01.xlsx").exists()
def test_merge_two_old_dirs_and_file_conflict():
    # "Bài đọc/" và "Bai doc/" khác tệp: gộp; trùng reading.html: conflicts có 1 dòng, apply ném lỗi, đĩa không đổi
def test_older_lesson_quiz_name_migrates(): assert (l2 / "lesson_quiz/quiz.json").exists()   # từ "Câu hỏi Quizz/"
def test_stage_2_and_3_folders_untouched(): assert (s1 / "Bài tập").exists() and (s1 / "Bài giảng trên lớp").exists()
def test_unclassified_session_quiz_goes_to_legacy(): assert (s1 / "legacy/Quizz session/ghi_chu.md").exists()
def test_undo_restores_exact_tree_and_bytes(): ...
def test_undo_after_partial_apply(): ...    # giả lỗi ở lần đổi tên thứ 3; undo trả lại 2 tệp đầu
def test_pipeline_stops_before_llm(monkeypatch):
    # call_llm bị thay bằng hàm ném AssertionError; thông báo chứa "Bài đọc" và "migrate_course_to_ks26.py"; không có tệp mới
```

- [ ] **Step 2:** Chạy → FAIL.
- [ ] **Step 3:** Viết module và script. Đổi tên từng tệp bằng `Path.rename`, không ghi đè; nhật ký (danh sách cặp nguồn, đích, đường dẫn tương đối) được ghi **trước** từng lần đổi; xóa thư mục cũ chỉ khi rỗng.
- [ ] **Step 4:** Chạy → PASS.
- [ ] **Step 5:** Commit `feat: chan mon dung ten cu va script chuyen doi co hoan tac`.

### Task 4: Harness theo tên mới

**Files:**
- Modify: `core/harness/registry.py:18-105`, `planner.py:30-225`, `spec_init.py:18-112`, `course_spec.py:50`, `verify.py:20`, `gates/quiz.py:125-126,275`, `gates/reading_questions.py` (`find_sibling_reading`), `core/sanitizers/diacritics_sanitizer.py:22`
- Test: `tests/harness/{conftest,_samples,test_cli,test_gate_quiz,test_gate_reading_questions,test_planner,test_registry,test_spec_init}.py`

**Interfaces — Consumes:** `folder_name`, `file_name`, `kind_of_folder`, `is_retired_name`. **Produces:** `CourseSpec.program` mặc định `"KS26"`; chữ ký `resolve_target`, `build_tasks`, `discover`, `detect_kind` không đổi, trừ bỏ tham số `english_first`.

- [ ] **Step 1: Sửa test cũ sang tên mới, thêm:**

```python
def test_program_field_has_no_effect(): assert tasks_of(program="") == tasks_of(program="KS26")
def test_planner_quiz_sets_first_theory_only_exit(): assert sets(session1) == ["exit_quiz"] and sets(session2) == ["entrance_quiz", "exit_quiz"]
def test_retired_name_is_error_not_missing(tmp_path):
    # Lesson có "Bài đọc/reading.html": verify trả lỗi chứa "migrate_course_to_ks26.py"; plan và status thoát mã 1 cùng thông báo
def test_legacy_dir_ignored(tmp_path): assert discover(course)[0] == []      # chỉ có legacy/...
def test_stage_2_and_3_names_still_found(tmp_path): assert detect_kind(s1 / "Bài tập/1_co_ban_1_x") == "exercise"
```

- [ ] **Step 2:** `python -m pytest tests/harness -q` → FAIL ở các test mới.
- [ ] **Step 3:** Thay `FOLDER_ALIASES`, `_QUIZ_DIR_KIND`, `_SET_ALIASES` bằng bảng `FOLDERS`; thêm `legacy` vào `SKIP_DIRS`.
- [ ] **Step 4:** Chạy lại → PASS.
- [ ] **Step 5:** Commit `feat: harness chi nhan ten thu muc KS26`.

### Task 5: Mọi nơi ghi và đọc dùng `course_layout`

**Files:**
- Modify: `core/artifact_writer.py:98-190`, `core/graph.py:575`, `core/lesson_summary.py:80`, `core/quiz_repair.py`, `core/scorm_exporter.py:440-495`, `core/renderers/lecture/knowledge_extractor.py:143`; `cli/curriculum_parser.py:397-656`; `cli/commands/workflow_cmd.py:110-115,607-615,706-717,750-758,834-849,965-983,1003-1119`; `agents/classroom_lecture_generator_agent.py:124,173,196`; `agents/creators/{lab_guide_creator,slide_deck_creator,reading_creator,reading_questions_creator,blueprint_creator}.py` và các creator bài tập, mini project; `agents/practice_agents.py`, `agents/project_agents.py:565`, `agents/reading_ui_reviewer.py:718`; `core/obsidian_exporter.py`, `core/obsidian_knowledge_linker.py`, `core/learning_analytics.py`, `core/pm_validators/quality_gates.py`, `core/xapi.py`; `scripts/{batch_fix_all_reading_materials,inject_universal_visualizer,rebuild_slides,regen_scene_images,repair_course,run_course_overnight,scaffold_course_resources}.py`
- Test: `tests/test_no_hardcoded_folder_names.py`; sửa các test đang ghi tên cũ (`git grep -lE "Bài đọc|Quizz lesson|Quizz session|Câu hỏi bài đọc" tests`)

**Interfaces — Consumes:** `folder_name`, `file_name`. **Produces:** `write_state_artifacts_to_disk` giữ chữ ký; các khóa trả về không đổi.

- [ ] **Step 1: Viết test quét mã bằng `ast`** trên `agents/ core/ cli/ scripts/ main.py`, trừ `core/course_layout.py` và `core/sandbox/` (không được sửa). Vi phạm là: hằng chuỗi (không phải docstring) có một đoạn đường dẫn trùng tên cũ sau `normalize_name`; hoặc vế phải của phép `/` là hằng trùng một tên mới trong `FOLDERS`.

```python
def test_no_hardcoded_folder_names():
    assert scan_repo() == []            # mỗi vi phạm dạng "tệp:dòng: chuỗi"
def test_scanner_catches_both_forms():
    assert len(scan_source('p = d / "reading"\nq = "Bài đọc/reading.html"')) == 2
```
  Nhãn hiển thị cho người (ví dụ "Bài tập" trong câu tiếng Việt) không phải đoạn đường dẫn. Nhãn đứng một mình thì ghi vào `ALLOWED_LABELS` của test kèm lý do từng dòng.

- [ ] **Step 2: Thêm test đường ghi:** `written["html"]` kết thúc bằng `reading/reading.html`; `written["quiz"]` bằng `lesson_quiz/lesson_quiz_s01_l01.xlsx`; `scaffold_course_resources` tạo đúng cây mới; `build_lesson_summary`, SCORM và lab đọc được bài ở `reading/`.
- [ ] **Step 3:** Chạy → FAIL, in danh sách vi phạm.
- [ ] **Step 4:** Thay từng chỗ. Loại thuộc đợt 2, 3 cũng gọi `folder_name(...)`, giá trị vẫn là tên cũ.
- [ ] **Step 5:** Chạy toàn bộ test ở bản đường dẫn ngắn → 0 failed.
- [ ] **Step 6:** Commit `refactor: moi noi ghi va doc hoc lieu lay ten tu course_layout`.

### Task 6: Phiên bản chuẩn trong điểm lưu, bộ đệm; giữ nội dung đã có

**Files:**
- Create: `core/existing_content.py`
- Modify: `core/persistence.py`, `core/semantic_cache.py:113-130`, `core/graph.py:23-29,209-222`, `core/artifact_writer.py:80-88`, `cli/commands/workflow_cmd.py:579-625,735-745,899,1003-1060`
- Test: `tests/test_existing_content.py`, `tests/test_cache_namespace.py`, `tests/test_legacy_checkpoint_keys.py`, `tests/test_published_not_rewritten.py`

**Interfaces — Produces:**
```python
STANDARD_VERSION = "ks26"                                                    # core/persistence.py
def lesson_checkpoint_key(course: str, session_id: str, lesson_id: str) -> str
def lesson_parts_on_disk(lesson_dir: Path) -> set[str]                       # core/existing_content.py
    # tập con của {"html", "reading_questions", "quiz", "video_script"}
def session_quizzes_on_disk(session_dir: Path) -> set[str]                   # {"entrance_quiz", "exit_quiz"}
def kept_parts(lesson_dir: Path, checkpoint: dict | None, force: bool) -> set[str]
```
State mang `kept_parts: list[str]`. `skip_if_locked` và `write_state_artifacts_to_disk` coi phần nằm trong `kept_parts` như đã khóa, với thông báo riêng.

- [ ] **Step 1: Viết test**

```python
def test_placeholders_are_not_content(tmp_path): assert lesson_parts_on_disk(scaffolded_lesson) == set()
def test_real_files_are_content(tmp_path): assert lesson_parts_on_disk(lesson) == {"html", "quiz"}
def test_force_keeps_nothing(): assert kept_parts(lesson, None, force=True) == set()
def test_unfinished_ks26_checkpoint_resumes(): assert kept_parts(lesson, {"artifacts_status": {"session": "Pending"}}, False) == set()
def test_old_checkpoint_key_not_reused(): assert "ks26" in lesson_checkpoint_key("IT-301", "Session 01", "Lesson 01")
def test_cache_namespace_carries_standard(): assert "ks26" in build_namespace("a", "s", "l") and "ks26" in build_namespace()
def test_rerun_after_migration_keeps_bytes(...):
    # đủ mọi phần: workflow.run không được gọi, byte không đổi, in "giữ bản cũ, chưa theo KS26"
def test_only_missing_part_generated(...):
    # có bài đọc và câu hỏi, thiếu quiz: chỉ quiz_agent chạy; reading.html và reading_questions.md không đổi byte
def test_session_quiz_kept_unless_force(...)
```

- [ ] **Step 2:** Chạy → FAIL.
- [ ] **Step 3:** Viết. Có nội dung nghĩa là: HTML có `id="section-1"` và không có `Empty outline`; JSON quiz là danh sách khác rỗng; Markdown có dòng ngoài tiêu đề. Ba nơi dựng khóa điểm lưu ở `workflow_cmd` và một ở `graph.py` gọi cùng `lesson_checkpoint_key`.
- [ ] **Step 4:** Chạy lại cùng `tests/test_approval_lock.py` → PASS.
- [ ] **Step 5:** Commit `feat: khong ghi de hoc lieu da co, tach diem luu va bo dem theo KS26`.

### Task 7: Ngân sách và cách đo bài đọc

**Files:**
- Modify: `core/reading_budget.py`, `core/session_types.py`, `goi_ky_nang_hoc_lieu/skills/reading_generator/scripts/dem_thoi_luong.py`, `core/renderers/reading/visualizer_component.py:165` (khối bọc có `data-simulator="1"`)
- Test: `tests/test_reading_measure.py`, `tests/test_reading_section_budget.py`, `tests/test_learning_analytics.py:175-178`

**Interfaces — Produces:**
```python
READING_WORD_BUDGET = (1000, 1300); READING_WORD_CAP = 1400; READING_WORD_CAP_FIRST = 1700
READING_WORD_FLOOR = 600; READING_TARGET_MINUTES = 15; READING_MINUTES_FIRST = 16
MAX_SANDBOXES = 3; SELF_TEST_COUNT = 2; LEARN_WITH_AI_MAX_WORDS = 80
SECTION_WORD_SHARES = (0.11, 0.34, 0.24, 0.14, 0.17)
@dataclass(frozen=True)
class ReadingMeasure: words: int; code_lines: int; sandboxes: int; has_simulator: bool; minutes: float
def measure_markdown(md: str) -> ReadingMeasure
def measure_html(html: str) -> ReadingMeasure
def budget_findings(m: ReadingMeasure, first_lesson: bool) -> tuple[list[str], list[str]]   # (lỗi, cảnh báo)
def first_theory_lesson(all_sessions: list[dict]) -> tuple[str, str] | None                 # core/session_types.py
```
State mang `is_first_lesson: bool`, tính từ `all_sessions`.

`measure_html` theo đúng cách sau (đã thử trên một bài dựng từ Markdown: 1.577 so với 1.522 từ, lệch 3,6%):

```text
Phạm vi: h1 + section#course-orientation + section#section-1..5.
Bỏ trước khi đếm: chú thích HTML; .sim, [data-simulator], [id^=viz-] (có thì has_simulator = True).
sandboxes  = số code[id^=code-sb-].
code_lines = dòng không trống trong "pre code", bỏ language-text|txt|output|plaintext; cộng dòng trong $$...$$.
Bỏ khỏi văn bản: script, style, svg, pre, [data-output-block], [id^=container-sb-], [id^=feedback-],
  [id$=-explanation], dialog .ks-modal-head, dialog .ks-modal-foot, mọi button không có lớp ks-card, URL, $$...$$.
words      = số khớp [0-9A-Za-zÀ-ỹĐđ_]+
```

- [ ] **Step 1: Viết test**

```python
def test_formula(): assert measure_markdown(md_300_words_20_code_1_sandbox).minutes == pytest.approx(3.5)
def test_script_and_core_agree(): assert dem_thoi_luong.measure(md)[:4] == astuple(measure_markdown(md))[:4]
def test_html_and_markdown_within_10_percent():      # dựng fixture bằng md_to_reading_html.Builder
    assert abs(h.words - m.words) / m.words <= 0.10 and h.code_lines == m.code_lines and h.sandboxes == m.sandboxes
@pytest.mark.parametrize("words,first,errors,warnings", [
    (599, False, 1, 0), (600, False, 0, 1), (999, False, 0, 1), (1000, False, 0, 0), (1300, False, 0, 0),
    (1301, False, 0, 1), (1400, False, 0, 1), (1401, False, 1, 0), (1700, True, 0, 0), (1701, True, 1, 0)])
def test_word_limits(...): ...
def test_minutes_and_sandbox_limits():               # 15,1 phút lỗi; lesson đầu 16,0 đạt; 4 khung chạy lỗi
def test_first_lesson_skips_orientation_and_ignores_filter():
    assert first_theory_lesson([orientation, practice, theory3]) == ("Session 03", "Lesson 01")
```

- [ ] **Step 2:** Chạy → FAIL. **Step 3:** Viết; `dem_thoi_luong.measure` vẫn trả bộ 5 giá trị, tìm gốc repo như `check_reading.py:23-25`.
- [ ] **Step 4:** Chạy → PASS.
- [ ] **Step 5:** Commit `feat: mot cong thuc do thoi luong bai doc cho script, bo kiem va cong`.

### Task 8: Bộ kiểm và cổng bài đọc

**Files:**
- Modify: `core/validators/reading_validator.py:14-75,115-280`, `core/validators/visual_linter.py:175-211`, `core/harness/gates/reading.py:15-80`, `agents/reviewer_agents.py:315-350`, `goi_ky_nang_hoc_lieu/skills/reading_generator/scripts/check_reading.py:54-73`
- Test: `tests/test_reading_ks26_rules.py`; sửa `tests/harness/test_gate_reading.py`, `tests/test_{reading_unification,orientation_lesson_routing,visual_linter,reviewer_feedback_cap}.py`

**Interfaces — Consumes:** `measure_html`, `budget_findings`. **Produces:** `ks26_structure_errors(html: str, *, first_lesson: bool, is_orientation: bool, is_non_code: bool) -> list[str]` trong `reading_validator.py`; metadata nhận `is_first_lesson`. Cổng độc lập nhận ra lesson đầu môn khi trang có `id="course-orientation"`.

Bắt buộc với bài thường:

| Điểm | Lỗi khi |
|---|---|
| Tự kiểm tra | số `.selftest-question` khác 2 |
| "Học cùng AI" | không có đúng một `#learn-with-ai` trong `#section-5` trước `#selftest-section`; khác 2 `li`; trên 80 từ |
| Định hướng | lesson đầu thiếu `#course-orientation` trước `#section-1`, khác 3 phần, hoặc có mã; bài khác lại có khối này |
| Mục 3 | thiếu câu "Áp dụng mục 2.x" ở mỗi ví dụ |
| Mục 4 | mỗi lỗi thường gặp thiếu một trong: Tình huống, Chạy thử, Vì sao, Cách sửa (Mã sai chỉ bắt buộc ở môn có mã) |

Buổi Định hướng khai báo trong PM chỉ áp ngân sách từ và phút, không áp bảng này.

- [ ] **Step 1: Viết test:** một HTML mẫu đạt cho mỗi loại Python, JavaScript, không mã; mỗi dòng trong bảng một test phá đúng điểm đó và khẳng định đúng một lỗi nêu tên điểm; bài 1.401 từ bị cả `validate_reading_material` lẫn cổng từ chối; bài 900 từ qua kèm cảnh báo; Python có 1 khung chạy không bị đòi thêm.
- [ ] **Step 2:** Chạy → FAIL. **Step 3:** Viết; xóa `READING_WORD_TOLERANCE_*`, `WORD_MIN`, `WORD_MAX`; phản hồi rút gọn vẫn bắt đầu bằng "Bài đọc quá dài" hoặc "Bài đọc quá ngắn" vì `_ALWAYS_SHOWN_PREFIXES` dựa vào đó.
- [ ] **Step 4:** Chạy → PASS. **Step 5:** Commit `feat: bo kiem va cong bai doc theo KS26`.

### Task 9: Quy tắc skill, prompt và hồ sơ nhóm môn

**Files:**
- Create: `core/course_profiles.py`
- Modify: `goi_ky_nang_hoc_lieu/skills/{reading_generator,reading_questions_generator,quiz_generator,quizz_session}/SKILL.md`; `templates/prompts/reading_master_prompt.j2`; `agents/creators/reading_creator.py:285-355`; `agents/creators/common_utils.py:138,292-299,354-359`; `core/schemas/llm_schemas.py:60`
- Test: `tests/test_course_profiles.py`, `tests/test_skill_pipeline_rules.py`, `tests/test_reading_unification.py`, `tests/test_reading_section_budget.py`

**Interfaces — Produces:**
```python
@dataclass(frozen=True)
class CourseProfile: name: str; verified: bool; prompt_text: str
def resolve_profile(tech_stack: str, course_name: str) -> CourseProfile | None
```
JSON bài đọc thêm: `orientation_parts: [{title, summary, html}]` (đúng 3, chỉ ở lesson đầu), `learn_with_ai: {prompt, verify}`, `example_summaries: [str, str, str]`; `self_test_questions` đúng 2 phần tử.

`resolve_profile` khớp theo mã môn hoặc tên môn, không theo riêng `tech_stack`: `thuat_toan_python` cho IT-301, IT-401 hoặc tên có "thuật toán", "cấu trúc dữ liệu" **và** stack Python; `toan_du_lieu` IT-302; `ung_dung_ai_llm` IT-303, 304, 402, 403, 501, 502; `ha_tang_devops` IT-404. `prompt_text` lấy mục 1–4 và 6 của hồ sơ.

- [ ] **Step 1: Viết test**

```python
def test_profile_never_borrowed():
    assert resolve_profile("Python", "IT-301 CTDL GT").name == "thuat_toan_python"
    assert resolve_profile("Python", "Lập trình Python cơ bản") is None
    assert resolve_profile("JavaScript", "Cấu trúc dữ liệu với JavaScript") is None
def test_missing_profile_is_announced(capsys): assert "chưa có hồ sơ nhóm môn" in capsys.readouterr().out
def test_skill_blocks_have_no_old_rules():
    for s in STAGE_1_SKILLS:
        text = skill_text(s)
        assert "Applies ONLY when" not in text and "chỉ áp dụng khi" not in text
        for old in ("1,500-2,000", "240/720/520/280/240", "exactly 3 scenario-based", "Quizz lesson", "Quizz session"):
            assert old not in text
def test_reading_rules_state_new_numbers():      # 1,000-1,300; 1,400; 1,700; "exactly 2"; "80 words"; giới hạn từng mục từ section_word_budgets()
def test_prompt_forbids_invented_measurements(): assert "Never state a measured time" in reading_rules
def test_first_lesson_prompt_has_orientation_schema(): # có orientation_parts khi is_first_lesson, không có khi ngược lại
```

- [ ] **Step 2:** Chạy → FAIL. **Step 3:** Viết. Nhập K1–K8 vào khối `PIPELINE-RULES` của `reading_generator`; K9, K10 vào phần cho người vận hành; bỏ các mục "chỉ áp dụng khi" ở bốn skill. Quy tắc trái KS26 bị xóa, phần còn lại giữ nguyên.
- [ ] **Step 4:** Chạy → PASS. **Step 5:** Commit `feat: quy tac skill, prompt bai doc va quiz theo KS26; chon ho so nhom mon`.

### Task 10: Trang bài đọc KS26

**Files:**
- Create: `core/renderers/reading/ks26_blocks.py`, `core/renderers/reading/ks26_design.py`
- Modify: `core/renderers/reading_renderer.py:155-250`, `templates/html/reading_master.html.j2:11-70,439-end`, `core/renderers/reading_markdown.py`, `goi_ky_nang_hoc_lieu/skills/reading_generator/scripts/apply_design.py`, `agents/creators/reading_creator.py`
- Test: `tests/test_ks26_reading_page.py`; sửa `tests/test_{reading_renderers_modular,golden_design,reading_markdown}.py` và bản vàng trong `tests/golden/expected`

**Interfaces — Produces:**
```python
def render_orientation(parts: list[dict]) -> str        # <section id="course-orientation">
def render_learn_with_ai(block: dict) -> str            # <aside id="learn-with-ai"> gồm ul có 2 li
def render_example_cards(sec3_html: str, summaries: list[str]) -> str   # tách theo h3; không đủ 3 h3 thì trả nguyên văn
def apply_ks26_design(html: str, eyebrow: str) -> str   # nạp apply_design.py bằng importlib
class DesignError(RuntimeError)
```
Chi tiết thẻ, hộp thoại: theo `md_to_reading_html.py::render_cards` (lớp `ks-card`, `ks-modal`, nút trước và sau), CSS ở `reference/ks26_page.css:24-33`, JS `openModal`, `closeModal`, `switchModal` ở `reference/ks26_page.js`. `h3` trong hộp thoại giữ số mục (`3.1. ...`) để bộ kiểm và Markdown đọc được. Eyebrow: `<môn> · Session 01 · Lesson 02 · Bài đọc`.

- [ ] **Step 1: Viết test**

```python
@pytest.mark.parametrize("piece", ["fonts", "tailwind", "highlight_css", "eyebrow", "style"])
def test_each_replacement_hits_project_template(piece): ...   # trên trang dựng từ reading_master.html.j2
def test_apply_twice_is_identical(): assert apply(apply(h, e), e) == apply(h, e)
def test_missing_anchor_raises():                              # trang không có tailwind.config → DesignError, không im lặng
def test_first_lesson_page():                                  # orientation trước section-1, đúng 3 thẻ và 3 dialog
def test_other_lesson_has_no_orientation(): ...
def test_every_card_opens_existing_dialog():                   # mọi openModal('x') có dialog id="x"; id không trùng
def test_learn_with_ai_before_selftest_and_two_questions(): ...
def test_markdown_roundtrip():                                 # reading.md có "## Định hướng môn học", 3 "### 3.x", không lặp
    assert abs(measure_html(html).words - measure_markdown(md).words) / measure_markdown(md).words <= 0.10
@pytest.mark.parametrize("stack", ["Python", "JavaScript", "UML"])
def test_rendered_page_passes_validator_and_gate(stack): ...   # không có lỗi
```

- [ ] **Step 2:** Chạy → FAIL. **Step 3:** Viết. Biểu thức trong `apply_design.py` nhận thẻ nhiều dòng (`\s+` giữa thuộc tính, `re.S`); `apply()` vẫn chạy được với trang do `md_to_reading_html.py` dựng.
- [ ] **Step 4:** Chạy → PASS.
- [ ] **Step 5:** Mở một trang Python và một trang JavaScript trong trình duyệt ở 1366 px và 390 px: bấm mọi thẻ, nút trước và sau, khung chạy, nút kiểm tra đáp án. Đạt khi không có lỗi console và không cuộn ngang.
- [ ] **Step 6:** Commit `feat: trang bai doc co khoi dinh huong, hoc cung AI, the tom tat va thiet ke KS26`.

### Task 11: Câu hỏi bài đọc, quiz lesson, quiz buổi

**Files:**
- Modify: `core/harness/reading_questions_rules.py` (`HINT_MIN_BULLETS`, `HINT_MAX_BULLETS` = 2, 3), `agents/creators/reading_questions_creator.py:31-170`, prompt câu hỏi và quiz, `cli/commands/workflow_cmd.py:128-131,1003-1135`, `core/session_types.py`
- Test: `tests/test_session_quiz_layout.py`; sửa `tests/test_{reading_questions_gate_loop,session_quiz_grounding,session_quiz_markdown,quiz_lesson_import,quiz_rules}.py`

**Interfaces — Consumes:** `folder_name`, `file_name`, `session_quizzes_on_disk`. **Produces:** `session_quiz_sets(all_sessions: list[dict], session_id: str) -> tuple[str, ...]` trong `core/session_types.py`.

- [ ] **Step 1: Viết test**

```python
def test_session_quiz_sets():
    pm = [orientation1, theory2, practice3, theory4, project5, exam6]
    assert [session_quiz_sets(pm, s["session_id"]) for s in pm] == [
        (), ("exit_quiz",), (), ("entrance_quiz", "exit_quiz"), (), ()]
def test_filtered_run_still_has_entrance():            # --session "Session 04" vẫn ra hai bộ
def test_session_quiz_files_written():                 # đúng 4 tệp mới, 45 câu mỗi bộ, 14 cột import
def test_hint_bullets(): # 2 và 3 gạch đầu dòng đạt; 1 và 4 là lỗi
def test_no_stale_files_deleted_from_user_folder():    # tệp lạ trong entrance_quiz/ còn nguyên sau khi chạy
def test_quiz_prompts_state_30_seconds_and_ai_level_0(): ...
```

- [ ] **Step 2:** Chạy → FAIL. **Step 3:** Viết; bỏ đoạn xóa tệp `*Dau_Gio*` cũ, vì tên tệp nay cố định.
- [ ] **Step 4:** Chạy cùng `tests/harness/test_gate_quiz.py` → PASS. **Step 5:** Commit `feat: cau hoi bai doc va quiz theo KS26`.

### Task 12: Tài liệu điều khiển agent

**Files:**
- Modify: `docs/ks26/KS26_AI_FIRST.md:3`, `.agents/AGENTS.md` (mục 0.2, 0.7, 1, 9 và tên thư mục của đợt 1), `docs/quy_chuan_chi_tiet.md:5,40`, `docs/TIEU_CHUAN_BAI_DOC.md:54,351-352`, `README.md:389`, `docs/architecture.md:135,205`, `docs/HUONG_DAN_SU_DUNG.md:49,92,136`, `docs/harness.md:71,109`, `goi_ky_nang_hoc_lieu/skills/reading_generator/reference/directive_map.md:42`, `core/reading_budget.py` và `core/renderers` (chú thích số cũ)
- Test: `tests/test_operator_docs_consistency.py`

- [ ] **Step 1: Viết test:** các tệp trên không còn `1.500-2.000`, `1.500 đến 2.000`, `đúng 3 câu self-test`, `Khi đặc tả môn ghi`; `KS26_AI_FIRST.md` có "Áp dụng cho mọi môn"; `.agents/AGENTS.md` nêu 1.000–1.300 từ và lệnh `migrate_course_to_ks26.py`.
- [ ] **Step 2:** Chạy → FAIL. **Step 3:** Sửa tài liệu. Không sửa `docs/PROJECT_STATE.md`, `docs/archive/`, spec và plan cũ, `docs/ks26/vi_du_dac_ta_mon/` (tư liệu lịch sử). Phần của đợt 2, 3 để nguyên.
- [ ] **Step 4:** Ở bản đường dẫn ngắn: `python scripts/sync_agent_entrypoints.py`, rồi `git status` phải không có tệp bị xóa, rồi `--check` thoát 0.
- [ ] **Step 5:** Chạy test, cùng `tests/test_agent_entrypoints_sync.py` → PASS. **Step 6:** Commit `docs: tai lieu dieu khien agent theo KS26 cho moi mon`.

### Task 13: Kiểm đầu cuối bằng LLM giả

**Files:**
- Create: `tests/test_e2e_ks26_stage1.py`, `tests/fixtures/ks26_e2e/` (câu trả lời LLM cố định cho ba loại môn)

**Interfaces — Consumes:** `execute_course_workflow` qua tham số CLI thật; thay `call_llm`, sinh ảnh và cơ sở dữ liệu bằng bản giả trong `tmp_path`.

- [ ] **Step 1: Viết test** cho PM ba buổi (lý thuyết, thực hành, lý thuyết), `parametrize` Python, JavaScript, môn không mã, chạy `--parts html,reading_questions,quiz`:

```python
def test_course_tree(stack):
    assert stage_1_tree(course) == EXPECTED_TREE       # buổi 1: exit_quiz; buổi 2: không quiz; buổi 3: cả hai bộ
    assert find_retired_folders(course) == []
def test_only_first_lesson_has_orientation(stack): ...
def test_harness_verify(stack):
    assert exit_code in ({0} if tools_available else {0, 2}) and no_error_findings
def test_second_run_makes_no_llm_call_and_no_change(stack): ...
def test_failed_reading_is_not_reported_as_passed():   # LLM giả luôn trả bài 2.000 từ: có bản nháp, trạng thái chờ duyệt tay, verify thoát 1
```

- [ ] **Step 2:** Chạy; sửa lỗi ghép nối ở đúng tệp gây lỗi, mỗi lỗi có test đi kèm trong task sở hữu.
- [ ] **Step 3:** Chạy toàn bộ `python -m pytest -q` ở bản đường dẫn ngắn → 0 failed; số test đạt không thấp hơn 1.646.
- [ ] **Step 4:** Commit `test: kiem dau cuoi dot 1 KS26 bang LLM gia`.
- [ ] **Step 5:** Báo người dùng và **hỏi** trước khi chạy thật một lesson với Gemini (cần khóa API, tốn chi phí). Dừng ở đây, không bắt đầu đợt 2.
