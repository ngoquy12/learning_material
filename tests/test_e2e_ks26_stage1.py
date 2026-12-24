"""Kiểm thử đầu cuối đợt 1 KS26: `main.py` thật chạy trong bản sao mã nguồn, chỉ LLM, sinh ảnh và mạng là giả.

Mỗi môn mẫu có ba buổi (lý thuyết, thực hành, lý thuyết). Lượt chạy là một tiến trình riêng với thư mục làm việc là bản sao
trong thư mục tạm, nên output/, storage/, dist/ của kho mã không bị ghi. Xem `tests/fixtures/ks26_e2e/`.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from collections import Counter
from dataclasses import dataclass, field, replace
from pathlib import Path

import openpyxl
import pytest

from core.course_layout import FOLDERS, to_long_path
from core.course_migration import find_retired_folders

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "ks26_e2e"
SOURCES = ("agents", "cli", "config", "core", "goi_ky_nang_hoc_lieu", "scripts", "templates")
PARTS = ("--parts", "html,reading_questions,quiz")

PM_HEADER = ("Session", "Loại Session", "Mã Session", "Tên tiêu đề session", "Tên lesson", "Nội dung chi tiết", "Kết quả mong đợi",
             "Phạm vi cấm", "Kiến thức đã học", "Tech stack")


@dataclass(frozen=True)
class Stack:
    """Một môn mẫu: công nghệ ghi trong PM, kiến thức có sẵn, khái niệm chưa học và tên các buổi, lesson."""
    name: str
    tech_stack: str
    known: str
    forbidden: str  # khối định hướng của lesson đầu môn có nêu, bài đọc thì không
    sessions: tuple


PYTHON = Stack("python", "python/core", "Biến, toán tử so sánh, câu lệnh if", "từ điển", (
    ("Vòng lặp for", (("Vòng lặp for và biến tích lũy", "Vòng lặp for, biến tích lũy"),
                      ("Lọc dữ liệu trong vòng lặp", "Điều kiện if trong vòng lặp"))),
    ("Thực hành vòng lặp for", ()),
    ("Tổng hợp đơn hàng cuối ngày", (("Tổng hợp đơn hàng theo điều kiện", "Cộng và đếm có điều kiện"),))))
JAVASCRIPT = Stack("javascript", "javascript", "Biến, hàm mũi tên, mảng", "sự kiện", (
    ("Lọc dữ liệu trong mảng", (("Lọc mảng bằng phương thức filter", "Hàm kiểm tra, mảng kết quả"),
                                ("Tìm sản phẩm theo thuộc tính", "Đọc thuộc tính trong hàm kiểm tra"))),
    ("Thực hành lọc mảng", ()),
    ("Kết hợp nhiều điều kiện", (("Nối điều kiện khi lọc", "Hai điều kiện cùng đúng, một trong hai đúng"),))))
UML = Stack("uml", "uml", "Đọc hiểu quy trình bằng lời", "quan hệ", (
    ("Sơ đồ hoạt động", (("Ký hiệu và nhánh quyết định", "Việc làm, câu hỏi, mũi tên"),
                         ("Từ sơ đồ tới kịch bản kiểm tra", "Mỗi đường đi là một kịch bản"))),
    ("Thực hành vẽ sơ đồ", ()),
    ("Vòng quay lại trong quy trình", (("Nhánh quay lại bước trước", "Điều kiện kết thúc của vòng quay lại"),))))


@dataclass
class Run:
    exit_code: int
    output: str
    calls: list = field(default_factory=list)

    def agents(self) -> Counter:
        return Counter(re.sub(r"_Att\d+$", "", c["agent"]) for c in self.calls)


class Factory:
    """Bản sao mã nguồn của một môn mẫu; mỗi `run` là một lần gọi `python main.py`."""

    def __init__(self, box: Path, stack: Stack):
        self.box, self.stack = box, stack
        self.course = box / "output" / "pms" / "KS26"
        self.cwd, self.pm = box, "KS26.xlsx"

    def add_sessions(self, *rows) -> None:
        """Thêm buổi không có lesson vào cuối PM: (mã buổi, hình thức, tiêu đề)."""
        wb = openpyxl.load_workbook(self.box / "KS26.xlsx")
        for sid, kind, title in rows:
            wb.active.append((sid, kind, "", title, "", "", "", "", "", self.stack.tech_stack))
        wb.save(self.box / "KS26.xlsx")

    @classmethod
    def create(cls, box: Path, stack: Stack) -> "Factory":
        box.mkdir(parents=True)
        for name in SOURCES:
            shutil.copytree(ROOT / name, box / name, ignore=shutil.ignore_patterns(".pytest_cache"))
        shutil.copy2(ROOT / "main.py", box)
        factory = cls(box, stack)
        factory._write_pm()
        return factory

    def clone(self, box: Path) -> "Factory":
        """Bản sao cả mã nguồn lẫn kết quả đã sinh, để kiểm thử làm thay đổi mà không ảnh hưởng kiểm thử khác."""
        shutil.copytree(to_long_path(self.box), to_long_path(box))
        return Factory(box, self.stack)

    def _write_pm(self) -> None:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Chương trình đào tạo chi tiết"
        ws.append(PM_HEADER)
        for n, (title, lessons) in enumerate(self.stack.sessions, 1):
            kind = "Lý thuyết" if lessons else "Thực hành"
            ws.append((f"Session {n:02d}", kind, "", title, "", "", "", "", "", self.stack.tech_stack))
            for i, (lesson, details) in enumerate(lessons, 1):
                ws.append(("", "", "", "", f"Lesson {i:02d}: {lesson}", details, "Bài làm có kết quả đúng", self.stack.forbidden,
                           self.stack.known, self.stack.tech_stack))
        wb.save(self.box / "KS26.xlsx")

    def python(self, *argv) -> subprocess.CompletedProcess:
        env = {**os.environ, "PYTHONIOENCODING": "utf-8", "STORAGE_DIR": str(self.box / "storage"), "PYTHONPATH": str(self.box)}
        return subprocess.run([sys.executable, *map(str, argv)], cwd=self.cwd, env=env, stdin=subprocess.DEVNULL, capture_output=True,
                              text=True, encoding="utf-8", errors="replace", timeout=300)

    def run(self, *argv, exit_code: int = 0, **fake_options) -> Run:
        """`exit_code`: mã thoát phải có; `fake_options`: long_reading, reject_quiz, raise_for, kill_at, reject_reading, empty_quiz của LLM giả."""
        log, config = self.box / "llm.jsonl", self.box / "run.json"
        log.write_text("", encoding="utf-8")
        config.write_text(json.dumps({"answers": str(FIXTURES / f"{self.stack.name}.json"), "log": str(log), **fake_options}), encoding="utf-8")
        done = self.python(FIXTURES / "run_cli.py", config, "--pm", self.pm, "--approve-pm", "--domain", "none", *argv)
        calls = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
        result = Run(done.returncode, done.stdout + done.stderr, calls)
        strange = [c for c in calls if c["agent"] in ("UNKNOWN", "NETWORK")]
        assert not strange, f"Yêu cầu LLM chưa biết hoặc cố mở mạng: {strange[0]['system']} {strange[0]['user'][:500]}"
        assert done.returncode == exit_code, result.output[-3000:]
        assert "Mã nguồn không bị thay đổi" in result.output or fake_options.get("kill_at")
        return result

    def verify(self) -> dict:
        report_dir = self.box / "harness"
        done = self.python("-m", "core.harness", "verify", self.course, "--report-dir", report_dir)
        report = json.loads((report_dir / "report.json").read_text(encoding="utf-8"))
        assert report["exit_code"] == done.returncode, done.stdout + done.stderr
        return report

    def files(self, folder: Path | None = None) -> dict[str, str]:
        """{đường dẫn tương đối: băm nội dung} của mọi tệp trong `folder` (mặc định: thư mục môn)."""
        root = to_long_path(folder or self.course)
        return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob("*") if p.is_file()}

    def data_files(self) -> dict[str, str]:
        """Mọi tệp mà lượt chạy có thể ghi: cả bản sao trừ mã nguồn, PM và tệp của chính kiểm thử."""
        skip = (*SOURCES, "harness")
        return {rel: digest for rel, digest in self.files(self.box).items()
                if rel.split("/")[0] not in skip and "/" in rel}


def errors_of(report: dict) -> list[str]:
    return [f"{r['path']}: {f['message']}" for r in report["results"] for f in r["findings"] if f["severity"] == "error"]


def stage_1_tree(course: Path) -> set[str]:
    """Mọi tệp trong các buổi (không chỉ thư mục đợt 1, để tệp lạc cũng lộ ra); tên ảnh theo tiêu đề nên gộp thành `*.png`."""
    root = to_long_path(course)
    return {re.sub(r"images/[^/]+\.png$", "images/*.png", p.relative_to(root).as_posix())
            for session in root.glob("Session*") for p in session.rglob("*") if p.is_file()}


def _lesson_files(session: str, number: int, lesson: str) -> set[str]:
    s = int(session[8:10])
    return {f"{session}/{lesson}/{rel}" for rel in (
        "Blueprint/lesson_blueprint.json", "reading/reading.html", "reading/reading.md", "reading/images/*.png",
        "reading_questions/reading_questions.md", "lesson_quiz/quiz.json", "lesson_quiz/quiz.md",
        f"lesson_quiz/lesson_quiz_s{s:02d}_l{number:02d}.xlsx")}


S1, S3 = "Session 01 - Core Ideas", "Session 03 - Going Further"
TREE_S1 = (_lesson_files(S1, 1, "Lesson 01 - First Steps") | _lesson_files(S1, 2, "Lesson 02 - Next Steps")
           | {f"{S1}/exit_quiz/exit_quiz.{ext}" for ext in ("md", "xlsx")})
TREE_S3 = (_lesson_files(S3, 1, "Lesson 01 - Combined Rules")
           | {f"{S3}/{kind}/{kind}.{ext}" for kind in ("entrance_quiz", "exit_quiz") for ext in ("md", "xlsx")})
EXPECTED_TREE = TREE_S1 | TREE_S3  # buổi thực hành không có tệp nào của đợt 1


def dashboard_rows(factory: Factory, unit: str = "") -> list[list[str]]:
    """Các dòng của trang rà soát, mỗi dòng là chữ trong từng ô, buổi và lesson gộp thành ô đầu; lọc theo phần đầu của ô đó."""
    page = (factory.course / "review_dashboard.html").read_text(encoding="utf-8")
    rows = [[re.sub(r"<[^>]+>|\s+", " ", cell).strip() for cell in re.findall(r"<td.*?</td>", row, re.S)]
            for row in re.findall(r"<tr.*?</tr>", page, re.S)]
    rows = [[f"{row[0]} {row[1]}".strip(), *row[2:]] for row in rows if row]
    return [row for row in rows if row[0].startswith(unit)]


@pytest.fixture(scope="module", params=[PYTHON, JAVASCRIPT, UML], ids=lambda s: s.name)
def stack(request, tmp_path_factory):
    """Môn đã chạy trọn một lượt; các kiểm thử dùng chung, kiểm thử nào làm thay đổi thì dùng `clone`."""
    if request.param is PYTHON:
        return request.getfixturevalue("python_course")
    factory = Factory.create(tmp_path_factory.mktemp(request.param.name) / "f", request.param)
    factory.first_run = factory.run(*PARTS)
    return factory


@pytest.fixture(scope="module")
def python_course(tmp_path_factory):
    factory = Factory.create(tmp_path_factory.mktemp("base") / "f", PYTHON)
    factory.first_run = factory.run(*PARTS)
    factory.first_dashboard = dashboard_rows(factory)
    return factory


# ---------------------------------------------------------------- một lượt chạy trọn môn


def test_course_tree(stack):
    course = stack.course
    assert stage_1_tree(course) == EXPECTED_TREE  # buổi 1: exit_quiz; buổi 2: không quiz; buổi 3: cả hai bộ
    assert find_retired_folders(course) == []
    assert {p.name for p in course.glob("Session*")} == {S1, S3}  # không tạo thư mục cho buổi bị bỏ qua


def test_every_lesson_is_published_without_retry(stack):
    """Câu trả lời đạt chuẩn phải đi thẳng qua mọi bộ kiểm: mỗi agent chỉ được gọi một lần cho mỗi lesson."""
    agents = stack.first_run.agents()
    for name in ("Reading_Creator_SSOT", "UX_Reviewer", "Quiz_Agent", "Sandbox_Agent", "Reading_Questions_Agent", "Blueprint_Creator"):
        assert agents[name] == 3, (name, agents)
    assert agents["Session_Quiz_Agent"] == 3 * 15  # ba bộ 45 câu, mỗi lần gọi 3 câu
    assert "Quiz_Repair_Agent" not in agents
    assert agents["PrerequisiteGuard_ConceptExtractor"] == agents["Course Title Translator"] == 1
    assert stack.first_run.output.count("- Status: PUBLISHED") == 3
    dashboard = (stack.course / "review_dashboard.html").read_text(encoding="utf-8")
    rows = re.findall(r"<tr.*?</tr>", dashboard, re.S)
    quiz_rows = [r for r in rows if re.search(r">\s*(?:<[^>]+>)?quiz<", r)]
    assert len(quiz_rows) == 3 and all("Đạt chuẩn" in r for r in quiz_rows)


def test_only_first_lesson_has_orientation(stack):
    pages = {p.parent.parent.name: p.read_text(encoding="utf-8") for p in to_long_path(stack.course).rglob("reading.html")}
    assert {name: 'id="course-orientation"' in page for name, page in pages.items()} == {
        "Lesson 01 - First Steps": True, "Lesson 02 - Next Steps": False, "Lesson 01 - Combined Rules": False}


def test_reading_title_is_the_lesson_title_of_the_pm(stack):
    titles = [title for _, lessons in stack.stack.sessions for title, _ in lessons]
    pages = sorted(to_long_path(stack.course).rglob("reading.html"))
    for page, title in zip(pages, titles, strict=True):
        assert title in re.search(r"<title>(.*?)</title>", page.read_text(encoding="utf-8"), re.S).group(1)


def test_harness_verify(stack):
    report = stack.verify()
    tools_available = shutil.which("node") is not None
    assert errors_of(report) == []
    assert report["exit_code"] in ({0} if tools_available else {0, 2})
    kinds = Counter(r["kind"] for r in report["results"] if r["kind"] in FOLDERS or r["kind"].startswith("quiz"))
    assert kinds == {"reading": 3, "reading_questions": 3, "quiz_lesson": 3, "quiz_session": 3}


# Tệp được phép đổi ở lượt chạy lại dù học liệu không đổi: báo cáo cấu trúc (có dấu thời gian) và cơ sở dữ liệu của hệ thống.
MAY_CHANGE = {"output/pms/KS26/structure_review_report.md", "output/pms/KS26/review_dashboard.html",
              "storage/knowledge_store.db", "storage/state_store_v2.db"}


def test_second_run_makes_no_llm_call_and_no_change(stack):
    before = stack.data_files()
    second = stack.run(*PARTS)
    after = stack.data_files()
    assert second.calls == []
    assert set(after) == set(before)
    assert {rel for rel in before if after[rel] != before[rel]} <= MAY_CHANGE


# ---------------------------------------------------------------- các cách chạy khác (môn Python)


def _prompts(run: Run, session: str) -> dict:
    """Lời nhắc của các agent cấp lesson trong một buổi, trừ Sandbox_Agent: lời nhắc của nó chứa quiz đã xáo phương án ngẫu nhiên."""
    return {(c["agent"], c["lesson"]): (c["system"], c["user"]) for c in run.calls
            if c["session"] == session and c["agent"] != "Sandbox_Agent"}


def test_one_session_alone_matches_the_full_run(python_course, tmp_path):
    alone = Factory.create(tmp_path / "f", PYTHON)
    run = alone.run(*PARTS, "--session", "Session 03")
    assert stage_1_tree(alone.course) == TREE_S3
    page = next(to_long_path(alone.course).rglob("reading.html")).read_text(encoding="utf-8")
    assert 'id="course-orientation"' not in page
    assert errors_of(alone.verify()) == []
    # Cùng lời nhắc thì cùng bài: buổi chạy riêng không được mất ngữ cảnh của cả môn.
    alone_prompts = _prompts(run, "Session 03")
    assert "Reading_Creator_SSOT" in {agent for agent, _ in alone_prompts}
    assert alone_prompts == _prompts(python_course.first_run, "Session 03")


def test_force_regenerates_without_leftovers(python_course, tmp_path):
    course = python_course.clone(tmp_path / "f")
    first = course.files()
    run = course.run(*PARTS, "--force")
    agents = run.agents()
    assert (agents["Reading_Creator_SSOT"], agents["Quiz_Agent"], agents["Reading_Questions_Agent"]) == (3, 3, 3)
    assert agents["Session_Quiz_Agent"] == 45
    assert stage_1_tree(course.course) == EXPECTED_TREE
    assert set(course.files()) == set(first)
    assert errors_of(course.verify()) == []


OLD_FILES = {
    "Session 04": ("Đề thi thực hành/de_thi_thuc_hanh.md", "Đề thi trắc nghiệm/de_thi_trac_nghiem.json",
                   "Đề thi trắc nghiệm/De_Thi_Trac_Nghiem_Session04.xlsx", "Câu hỏi vấn đáp/cau_hoi_van_dap.md"),
    "Session 05": ("Bài kiểm tra đầu giờ/bai_kiem_tra_01_cu.md", "Tài liệu đặc tả SRS/tai_lieu_dac_ta_yeu_cau_srs.md",
                   "Mini project/de_bai_mini_project.md", "Mini project/tieu_chi_cham_diem_ai.md"),
}
OLD_FILES["Session 06"] = OLD_FILES["Session 05"]


def test_stage_1_run_leaves_exam_hackathon_and_project_files_alone(python_course, tmp_path):
    """Bộ sinh thật của các buổi này ghi đè, xóa tệp cũ và gọi LLM; LLM giả không biết trả lời chúng nên cũng sẽ báo lỗi."""
    course = python_course.clone(tmp_path / "f")
    course.add_sessions(("Session 04", "Kiểm tra", "Thi giữa môn"), ("Session 05", "Hackathon", "Hackathon quản lý đơn hàng"),
                        ("Session 06", "Mini project", "Mini project quản lý đơn hàng"))
    for session, names in OLD_FILES.items():
        for name in names:
            path = to_long_path(course.course / f"{session} - Old Work" / name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes("# Bản cũ\n\n```\ndef f():\n\treturn 1\n```\n".encode())
    before = {rel: digest for rel, digest in course.files().items() if rel.startswith("Session")}
    folders = {p.relative_to(course.course) for p in course.course.glob("Session*/*")}
    run = course.run(*PARTS)
    assert {rel: digest for rel, digest in course.files().items() if rel.startswith("Session")} == before
    assert {p.relative_to(course.course) for p in course.course.glob("Session*/*")} == folders
    assert not [c["agent"] for c in run.calls if c["session"] in OLD_FILES]
    assert set(run.agents()) <= {"Course Title Translator", "PrerequisiteGuard_ConceptExtractor"}
    assert run.output.count("- Status: SKIPPED") == 4  # ba buổi này và buổi thực hành


# ---------------------------------------------------------------- môn chuyển từ tên cũ

OLD_NAMES = {f"/{FOLDERS[kind].new}/": f"/{FOLDERS[kind].old[0]}/" for kind in ("reading", "reading_questions", "lesson_quiz")}


def _to_old_layout(factory: Factory) -> None:
    """Đổi cây KS26 đã sinh về đúng tên mà bản trước đợt 1 ghi ra, và bỏ cơ sở dữ liệu của lượt đã chạy."""
    root = to_long_path(factory.course)
    for path in [p for p in root.rglob("*") if p.is_file()]:
        rel = path.relative_to(root).as_posix()
        new = rel
        for ks26, old in OLD_NAMES.items():
            new = new.replace(ks26, old)
        new = re.sub(r"lesson_quiz_s(\d+)_l(\d+)\.xlsx", r"Quizz_Session\1_Lesson\2.xlsx", new)
        new = re.sub(r"(Session (\d+) [^/]*)/exit_quiz/exit_quiz\.(md)", r"\1/Quizz session/quizz_cuoi_gio.md", new)
        new = re.sub(r"(Session (\d+) [^/]*)/entrance_quiz/entrance_quiz\.(md)", r"\1/Quizz session/quizz_dau_gio.md", new)
        new = re.sub(r"(Session (\d+) [^/]*)/exit_quiz/exit_quiz\.xlsx", r"\1/Quizz session/Session\2._Quizz_Cuoi_Gio_Mon.xlsx", new)
        new = re.sub(r"(Session (\d+) [^/]*)/entrance_quiz/entrance_quiz\.xlsx", r"\1/Quizz session/Session\2._Quizz_Dau_Gio_Mon.xlsx", new)
        if new != rel:
            target = root / new
            target.parent.mkdir(parents=True, exist_ok=True)
            path.rename(target)
    for folder in sorted((p for p in root.rglob("*") if p.is_dir()), reverse=True):
        if not any(folder.iterdir()) and folder.name in {f.new for f in FOLDERS.values()}:
            folder.rmdir()
    shutil.rmtree(factory.box / "storage")


def _migrated_course(python_course, box: Path) -> Factory:
    course = python_course.clone(box)
    _to_old_layout(course)
    assert find_retired_folders(course.course)
    done = course.python("scripts/migrate_course_to_ks26.py", course.course, "--apply")
    assert done.returncode == 0, done.stdout + done.stderr
    assert find_retired_folders(course.course) == []
    return course


def test_migrated_course_keeps_its_reading_and_quizzes(python_course, tmp_path):
    course = _migrated_course(python_course, tmp_path / "f")
    before = {rel: digest for rel, digest in course.files().items() if rel.startswith("Session")}
    run = course.run(*PARTS)
    assert run.calls == []
    after = {rel: digest for rel, digest in course.files().items() if rel.startswith("Session")}
    assert after == before


def test_checkpoint_from_before_the_migration_does_not_hide_missing_parts(python_course, tmp_path):
    """Điểm lưu cũ ghi mọi lesson đã PUBLISHED; phần thiếu trên đĩa vẫn phải được sinh, phần đang có vẫn được giữ."""
    course = _migrated_course(python_course, tmp_path / "f")
    lesson = course.course / S1 / "Lesson 02 - Next Steps"
    shutil.rmtree(to_long_path(lesson / "lesson_quiz"))
    reading = to_long_path(lesson / "reading" / "reading.html").read_bytes()
    seed = ("from core.persistence import save_checkpoint\n"
            "for s, l in (('01', '01'), ('01', '02'), ('03', '01')):\n"
            "    save_checkpoint(f'KS26_Session {s}_Lesson {l}', {'html_content': 'bản cũ', 'artifacts_status': "
            "{'html': 'Approved', 'quiz': 'Approved', 'session': 'PUBLISHED'}})\n")
    done = course.python("-c", seed)
    assert done.returncode == 0, done.stderr
    run = course.run(*PARTS)
    assert run.agents()["Quiz_Agent"] == 1 and "Reading_Creator_SSOT" not in run.agents()
    assert stage_1_tree(course.course) == EXPECTED_TREE
    assert to_long_path(lesson / "reading" / "reading.html").read_bytes() == reading


# ---------------------------------------------------------------- bài đọc không đạt


def test_failed_reading_is_not_reported_as_passed(tmp_path):
    """LLM luôn trả bài khoảng 2.000 từ: có bản nháp, trạng thái chờ duyệt tay, verify thoát 1."""
    course = Factory.create(tmp_path / "f", PYTHON)
    run = course.run(*PARTS, "--session", "Session 03", long_reading=True, exit_code=1)
    assert run.agents()["Reading_Creator_SSOT"] == 3
    draft = to_long_path(course.course / S3 / "Lesson 01 - Combined Rules" / "reading" / "reading.html")
    assert "Đoạn kể thêm số 69" in draft.read_text(encoding="utf-8")
    assert "- Status: PUBLISHED" not in run.output and "CHƯA ĐẠT kiểm duyệt" in run.output
    assert "Cần người rà lại" in (course.course / "review_dashboard.html").read_text(encoding="utf-8")
    report = course.verify()
    assert report["exit_code"] == 1
    assert any("reading.html" in line or "reading" in line for line in errors_of(report))
    # Lượt sau vẫn thử lại bài hỏng thay vì coi là xong.
    again = course.run(*PARTS, "--session", "Session 03")
    assert again.agents()["Reading_Creator_SSOT"] >= 1 and "- Status: PUBLISHED" in again.output
    assert errors_of(course.verify()) == []


def test_rejected_lesson_quiz_waits_for_a_person(tmp_path):
    """Quiz bị từ chối cả ba lần: giữ bản nháp, có tệp đánh dấu, không PUBLISHED, verify không cho qua."""
    course = Factory.create(tmp_path / "f", PYTHON)
    run = course.run(*PARTS, "--session", "Session 03", reject_quiz=True, exit_code=1)
    assert run.agents()["Sandbox_Agent"] == 3
    assert "PUBLISHED" not in summary_rows(run)["Session 03 - Lesson 01"][0]
    folder = to_long_path(course.course / S3 / "Lesson 01 - Combined Rules" / "lesson_quiz")
    marker = folder / "lesson_quiz_s03_l01.needs_review.json"
    assert {p.name for p in folder.iterdir()} == {"quiz.json", "quiz.md", "lesson_quiz_s03_l01.xlsx", marker.name}
    assert "hai phương án đúng" in marker.read_text(encoding="utf-8")
    report = course.verify()
    assert report["exit_code"] == 1 and any(marker.name in line for line in errors_of(report))
    # Lượt sau đạt: xuất bản và gỡ tệp đánh dấu.
    again = course.run(*PARTS, "--session", "Session 03")
    assert "- Status: PUBLISHED" in again.output and not marker.exists()
    assert errors_of(course.verify()) == []


# ---------------------------------------------------------------- bản đã có người sửa

EDIT = "<p>Câu do giảng viên thêm tay.</p>"


def _draft_waiting(tmp_path, **fake_options) -> tuple[Factory, Path]:
    course = Factory.create(tmp_path / "f", PYTHON)
    course.run(*PARTS, "--session", "Session 03", exit_code=1, **fake_options)
    return course, to_long_path(course.course / S3 / "Lesson 01 - Combined Rules")


def _edit(path: Path, old: str, new: str) -> bytes:
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    return path.read_bytes()


def test_hand_edited_draft_survives_the_next_runs(tmp_path):
    course, lesson = _draft_waiting(tmp_path, long_reading=True)
    page = lesson / "reading" / "reading.html"
    edited = _edit(page, "<p>Đoạn kể thêm số 0 ", EDIT + "<p>Đoạn kể thêm số 0 ")
    # Vẫn chưa đạt: giữ nguyên, chỉ kiểm lại, một dòng nói rõ.
    run = course.run(*PARTS, "--session", "Session 03", exit_code=1)
    assert page.read_bytes() == edited and "Reading_Creator_SSOT" not in run.agents()
    lines = [l for l in run.output.splitlines() if l.startswith("  [Giữ bản trên đĩa]") and "'html'" in l]
    assert len(lines) == 1 and "sửa tay" in lines[0] and "--force" in lines[0]
    # Người sửa bỏ phần thừa: kiểm lại đạt thì xuất bản đúng bản của người đó.
    text = page.read_text(encoding="utf-8")
    page.write_text(re.sub(r"<p>Đoạn kể thêm số \d+.*?</p>", "", text), encoding="utf-8")
    edited = page.read_bytes()
    run = course.run(*PARTS, "--session", "Session 03")
    assert page.read_bytes() == edited and "Reading_Creator_SSOT" not in run.agents()
    assert "- Status: PUBLISHED" in run.output
    assert "Câu do giảng viên thêm tay" in (page.parent / "reading.md").read_text(encoding="utf-8")
    assert not (lesson / "legacy").exists()


def test_untouched_draft_is_regenerated_and_the_old_one_kept_in_legacy(tmp_path):
    course, lesson = _draft_waiting(tmp_path, long_reading=True)
    draft = (lesson / "reading" / "reading.html").read_bytes()
    course.run(*PARTS, "--session", "Session 03", long_reading=True, exit_code=1)
    assert not (lesson / "legacy" / "reading").exists()  # sinh lại ra đúng nội dung cũ: không có gì để cất
    course.run(*PARTS, "--session", "Session 03")
    assert {p.name for p in (lesson / "legacy" / "reading").iterdir()} == {"reading.html", "reading.md"}
    assert (lesson / "legacy" / "reading" / "reading.html").read_bytes() == draft
    report = course.verify()
    assert errors_of(report) == [] and not [r for r in report["results"] if "legacy" in r["path"]]


def test_draft_of_an_older_checkpoint_counts_as_hand_edited(tmp_path):
    course, lesson = _draft_waiting(tmp_path, long_reading=True)
    before = (lesson / "reading" / "reading.html").read_bytes()
    seed = ("from core.persistence import load_checkpoint, save_checkpoint\n"
            "key = 'ks26_KS26_Session 03_Lesson 01'\nstate = load_checkpoint(key)\nassert state.pop('written_hashes')\nsave_checkpoint(key, state)\n")
    done = course.python("-c", seed)
    assert done.returncode == 0, done.stderr
    run = course.run(*PARTS, "--session", "Session 03", exit_code=1)
    assert (lesson / "reading" / "reading.html").read_bytes() == before and "Reading_Creator_SSOT" not in run.agents()
    run = course.run(*PARTS, "--session", "Session 03", "--force")
    assert run.agents()["Reading_Creator_SSOT"] == 1 and "- Status: PUBLISHED" in run.output


def test_hand_edited_quiz_survives_and_is_published_when_it_passes(tmp_path):
    course, lesson = _draft_waiting(tmp_path, reject_quiz=True)
    path = next((lesson / "lesson_quiz").glob("*.xlsx"))
    workbook = openpyxl.load_workbook(path)
    cell = workbook.worksheets[0].cell(row=2, column=1)
    cell.value = f"{cell.value} (giảng viên sửa)"
    workbook.save(path)
    files = {p.name: p.read_bytes() for p in path.parent.iterdir() if "needs_review" not in p.name}
    run = course.run(*PARTS, "--session", "Session 03", reject_quiz=True, exit_code=1)
    assert "Quiz_Agent" not in run.agents()
    sent = [c["user"] for c in run.calls if c["agent"] == "Sandbox_Agent"]
    assert len(sent) == 1 and "giảng viên sửa" in sent[0]
    run = course.run(*PARTS, "--session", "Session 03")
    assert "- Status: PUBLISHED" in run.output
    assert {p.name: p.read_bytes() for p in path.parent.iterdir()} == files  # tệp đánh dấu đã gỡ, bản sửa còn nguyên


# ---------------------------------------------------------------- dựng khung (--scaffold)


def test_scaffold_after_a_run_keeps_the_numbered_folders(python_course, tmp_path):
    course = python_course.clone(tmp_path / "f")
    folders = {p.relative_to(course.course).parts[:2] for p in course.course.glob("Session*/Lesson*")}
    before, sessions = course.files(), sorted(p.name for p in course.course.glob("Session *"))
    course.run("--scaffold")
    assert {p.relative_to(course.course).parts[:2] for p in course.course.glob("Session*/Lesson*")} == folders
    assert sorted(p.name for p in course.course.glob("Session *")) == sessions
    after = course.files()
    assert {name: after.get(name) for name in before} == before  # không đổi tệp nào đang có
    second = course.run(*PARTS)
    assert not second.agents()


def test_scaffold_refuses_a_course_with_the_old_layout(python_course, tmp_path):
    course = python_course.clone(tmp_path / "f")
    _to_old_layout(course)
    before = course.files()
    run = course.run("--scaffold", exit_code=1)
    assert "scripts/migrate_course_to_ks26.py" in run.output and "Traceback" not in run.output
    assert course.files() == before


def test_two_folders_of_one_session_are_reported_without_a_traceback(python_course, tmp_path):
    course = python_course.clone(tmp_path / "f")
    (course.course / "Session 01 - Bản sao").mkdir()
    run = course.run(*PARTS, exit_code=1)
    assert "Nhiều thư mục cùng là Session 01" in run.output and "Traceback" not in run.output


# ---------------------------------------------------------------- nơi ghi học liệu


@pytest.mark.parametrize("mode", [(), ("--parallel",)], ids=["tuan-tu", "song-song"])
def test_everything_lands_in_the_course_directory_of_the_cli(tmp_path, mode):
    """Chạy từ thư mục khác gốc repo, PM ở cây khác, đường dẫn lesson dài hơn 260 ký tự."""
    course = Factory.create(tmp_path / "f", PYTHON)
    elsewhere = tmp_path / "other"
    course.course = elsewhere / ("m" * max(1, 170 - len(str(elsewhere)))) / "pms" / ("KS26_" + "c" * 40)
    course.cwd, course.pm = tmp_path / "cwd", course.course / "KS26.xlsx"
    course.cwd.mkdir()
    to_long_path(course.course).mkdir(parents=True)
    shutil.copy2(course.box / "KS26.xlsx", to_long_path(course.pm))
    try:
        run = course.run(*PARTS, "--session", "Session 03", *mode)
        lesson = course.course / "Session 03 - Going Further" / "Lesson 01 - Combined Rules"
        assert len(str(lesson / "reading" / "reading.html")) > 260
        written = {name for name in course.files(lesson) if "/images/" not in name}
        assert {"reading/reading.html", "reading/reading.md", "reading_questions/reading_questions.md", "lesson_quiz/quiz.json"} <= written
        assert "[Write Disk Warning]" not in run.output
        for other in (course.box / "output", course.cwd):
            # dist/ là bản chép tạm của lượt chạy, không phải nơi giao học liệu.
            strays = [p.name for p in to_long_path(other).rglob("*") if p.is_file() and p.parent.name != "dist"]
            assert not [name for name in strays if name.endswith((".html", ".md", ".xlsx", ".png")) or name == "quiz.json"], strays
    finally:
        shutil.rmtree(to_long_path(elsewhere), ignore_errors=True)


@pytest.mark.skipif(os.name != "nt", reason="chỉ Windows không cho thay tệp đang mở")
def test_failed_write_is_a_failed_part(tmp_path):
    """Tệp Excel của bản nháp đang mở nên bộ quiz mới không ghi được: không được báo là đã xuất bản."""
    course = Factory.create(tmp_path / "f", PYTHON)
    course.run(*PARTS, "--session", "Session 03", reject_quiz=True, exit_code=1)
    quiz = course.course / "Session 03 - Going Further" / "Lesson 01 - Combined Rules" / "lesson_quiz"
    with open(to_long_path(quiz / "lesson_quiz_s03_l01.xlsx"), "rb"):
        run = course.run(*PARTS, "--session", "Session 03", exit_code=1)
    row = next(cells for name, cells in summary_rows(run).items() if name == "Session 03 - Lesson 01")
    assert any("FAILED" in cell for cell in row), row
    again = course.run(*PARTS, "--session", "Session 03")  # đóng tệp rồi chạy lại: hoàn tất, không bị coi là đã xuất bản
    assert "Reading_Creator_SSOT" not in again.agents()


# ---------------------------------------------------------------- công nghệ của môn


def test_unknown_technology_stops_before_any_llm_call(tmp_path):
    run = Factory.create(tmp_path / "f", replace(PYTHON, tech_stack="xyz")).run(*PARTS, exit_code=1)
    assert not run.agents()
    assert "Không nhận ra công nghệ 'xyz'" in run.output and "Traceback" not in run.output


# ---------------------------------------------------------------- tệp bị xóa sau khi xuất bản


@pytest.mark.parametrize("mode", [(), ("--parallel",)], ids=["tuan-tu", "song-song"])
def test_deleted_parts_of_a_published_lesson_are_regenerated(python_course, tmp_path, mode):
    course = python_course.clone(tmp_path / "f")
    first, second = (to_long_path(course.course / S1 / name) for name in ("Lesson 01 - First Steps", "Lesson 02 - Next Steps"))
    shutil.rmtree(first / "lesson_quiz")
    (second / "reading" / "reading.html").unlink()
    kept = {p: p.read_bytes() for p in (first / "reading" / "reading.html", second / "lesson_quiz" / "quiz.json",
                                        second / "reading_questions" / "reading_questions.md")}
    run = course.run(*PARTS, *mode)
    assert (run.agents()["Quiz_Agent"], run.agents()["Reading_Creator_SSOT"]) == (1, 1)
    assert run.agents()["Sandbox_Agent"] == 2  # quiz mới, và quiz cũ được kiểm lại với bài đọc mới
    assert "'quiz' được soạn theo bài đọc cũ" in run.output
    assert {p: p.read_bytes() for p in kept} == kept
    assert stage_1_tree(course.course) == EXPECTED_TREE
    assert errors_of(course.verify()) == []


def _interrupted_repair(course: Factory, tmp_path, folder: str, agent: str, mode: tuple) -> Path:
    """Lesson đã xuất bản bị mất `folder`; tiến trình sửa chết khi gọi `agent`, lúc bản nháp đã nằm trên đĩa."""
    lesson = to_long_path(course.course / S1 / "Lesson 02 - Next Steps")
    shutil.rmtree(lesson / folder)
    course.run(*PARTS, *mode, kill_at=f"Session 01/Lesson 02/{agent}", exit_code=9)
    assert any((lesson / folder).iterdir())
    return lesson


@pytest.mark.parametrize("mode", [(), ("--parallel",)], ids=["tuan-tu", "song-song"])
@pytest.mark.parametrize("folder, agent, generated", [
    ("reading", "UX_Reviewer", {}),  # bản nháp có sẵn được kiểm trước, đạt thì không sinh lại
    ("reading", "Sandbox_Agent", {}),  # bài đọc đã đạt, quiz cũ chưa kịp kiểm lại
    ("lesson_quiz", "Sandbox_Agent", {"Quiz_Agent": 1}),
])
def test_interrupted_repair_is_resumed(python_course, tmp_path, folder, agent, generated, mode):
    """Lesson đang sửa dở từng vẫn mang PUBLISHED: mọi lượt sau bỏ qua, bản nháp không bao giờ được duyệt."""
    course = python_course.clone(tmp_path / "f")
    lesson = _interrupted_repair(course, tmp_path, folder, agent, mode)
    kept = {p: p.read_bytes() for f in ("reading", "lesson_quiz", "reading_questions") if f != folder
            for p in (lesson / f).iterdir() if p.is_file()}
    run = course.run(*PARTS, *mode)
    creators = {k: v for k, v in run.agents().items() if k in ("Reading_Creator_SSOT", "Quiz_Agent", "Reading_Questions_Agent")}
    assert creators == generated
    assert run.agents()["Sandbox_Agent"] == 1  # quiz được kiểm đúng một lần
    assert {p: p.read_bytes() for p in kept} == kept
    assert errors_of(course.verify()) == []
    assert course.run(*PARTS, *mode).calls == []


@pytest.mark.parametrize("folder, agent", [("reading", "UX_Reviewer"), ("lesson_quiz", "Sandbox_Agent")])
def test_draft_edited_after_an_interrupted_repair_is_kept(python_course, tmp_path, folder, agent):
    course = python_course.clone(tmp_path / "f")
    lesson = _interrupted_repair(course, tmp_path, folder, agent, ())
    if folder == "reading":
        page = lesson / "reading" / "reading.html"
        text = page.read_text(encoding="utf-8")
        page.write_text(text.replace("</body>", "<!-- giảng viên sửa --></body>", 1), encoding="utf-8")
    else:
        page = lesson / "lesson_quiz" / "quiz.md"
        page.write_text(page.read_text(encoding="utf-8") + "\n<!-- giảng viên sửa -->\n", encoding="utf-8")
    edited = page.read_bytes()
    run = course.run(*PARTS)
    assert page.read_bytes() == edited and "sửa tay" in run.output
    assert not {"Reading_Creator_SSOT", "Quiz_Agent"} & set(run.agents())


def test_part_requested_after_publication_is_generated(tmp_path):
    course = Factory.create(tmp_path / "f", PYTHON)
    course.run("--parts", "html", "--session", "Session 03")
    run = course.run(*PARTS, "--session", "Session 03")
    assert run.agents()["Quiz_Agent"] == 1 and "Reading_Creator_SSOT" not in run.agents()


MODES = pytest.mark.parametrize("mode", [(), ("--parallel",)], ids=["tuan-tu", "song-song"])


def _content_calls(run: Run) -> list:
    """Lời gọi LLM ngoài việc dịch tiêu đề các buổi chưa có thư mục (chỉ xảy ra khi khóa mới chạy một buổi)."""
    return [name for name in run.agents() if name != "Course Title Translator"]


def _fewer_parts_then_all(course: Factory, session: str, unit: str, fewer: str, unfinished: str, mode: tuple) -> Run:
    """Chạy ít phần hơn: phần dở được nêu tên, không bị đụng tới, thoát 1. Rồi chạy đủ phần: được kiểm, PUBLISHED; lượt sau không gọi LLM."""
    folder = {"quiz": "lesson_quiz", "html": "reading"}[unfinished]
    files = [p for p in to_long_path(course.course).glob(f"{session}*/*/{folder}/*") if p.is_file()]
    before = {p: p.read_bytes() for p in files}
    run = course.run("--parts", fewer, "--session", session, *mode, exit_code=1)
    assert not set(run.agents()) & {"quiz": {"Quiz_Agent", "Sandbox_Agent"}, "html": {"Reading_Creator_SSOT", "UX_Reviewer"}}[unfinished]
    assert before and {p: p.read_bytes() for p in files} == before
    assert "PUBLISHED" not in summary_rows(run)[unit][0]
    warning = run.output.split("CẢNH BÁO: 1 đơn vị CHƯA ĐẠT", 1)[1]
    assert unit in warning and f"{unfinished}: " in warning
    assert [r for r in dashboard_rows(course, unit.replace(" - ", " ")) if unfinished in r and "Chưa hoàn tất" in "".join(r)]
    full = course.run(*PARTS, "--session", session, *mode)
    assert full.agents()["Sandbox_Agent" if unfinished == "quiz" else "UX_Reviewer"] == 1
    assert "- Status: PUBLISHED" in summary_rows(full)[unit][0]
    assert _content_calls(course.run(*PARTS, "--session", session, *mode)) == []
    return full


@MODES
@pytest.mark.parametrize("folders, agent, generated", [
    (("reading",), "UX_Reviewer", 0), (("reading",), "Sandbox_Agent", 0),
    (("lesson_quiz",), "Sandbox_Agent", 1), (("reading", "lesson_quiz"), "Sandbox_Agent", 1),
], ids=["bai-doc-chua-duyet", "quiz-cu-chua-kiem-lai", "quiz-moi-chua-duyet", "ca-hai-mat"])
def test_fewer_parts_do_not_publish_over_an_unfinished_part(python_course, tmp_path, folders, agent, generated, mode):
    """Lượt `--parts html` sau một lượt sửa bị ngắt từng ghi quiz là Skipped và PUBLISHED: quiz không bao giờ được kiểm nữa."""
    course = python_course.clone(tmp_path / "f")
    lesson = to_long_path(course.course / S1 / "Lesson 02 - Next Steps")
    for folder in folders:
        shutil.rmtree(lesson / folder)
    course.run(*PARTS, "--session", "Session 01", *mode, kill_at=f"Session 01/Lesson 02/{agent}", exit_code=9)
    full = _fewer_parts_then_all(course, "Session 01", "Session 01 - Lesson 02", "html", "quiz", mode)
    assert full.agents()["Quiz_Agent"] == generated  # quiz cũ chỉ được kiểm lại; bản nháp chưa duyệt theo quy tắc bản nháp
    assert errors_of(course.verify()) == []


@MODES
@pytest.mark.parametrize("agent, fewer, unfinished", [("Sandbox_Agent", "html", "quiz"), ("UX_Reviewer", "quiz", "html")])
def test_fewer_parts_after_an_interrupted_first_run(tmp_path, agent, fewer, unfinished, mode):
    course = Factory.create(tmp_path / "f", PYTHON)
    course.run(*PARTS, "--session", "Session 03", *mode, kill_at=f"Session 03/Lesson 01/{agent}", exit_code=9)
    _fewer_parts_then_all(course, "Session 03", "Session 03 - Lesson 01", fewer, unfinished, mode)


@MODES
def test_part_never_written_is_simply_not_requested(tmp_path, mode):
    """Bị ngắt trước khi có tệp quiz nào, hoặc chưa từng yêu cầu quiz: `--parts html` vẫn PUBLISHED và thoát 0."""
    course = Factory.create(tmp_path / "f", PYTHON)
    html = ("--parts", "html", *mode)
    course.run(*PARTS, "--session", "Session 03", *mode, kill_at="Session 03/Lesson 01/Quiz_Agent", exit_code=9)
    for session, units in (("Session 03", 1), ("Session 01", 2)):
        run = course.run(*html, "--session", session)
        assert [rows[0].strip() for rows in summary_rows(run).values()] == ["- Status: PUBLISHED"] * units
        assert not {"Quiz_Agent", "Sandbox_Agent"} & set(run.agents())
        assert _content_calls(course.run(*html, "--session", session)) == []
    assert course.run(*PARTS, "--session", "Session 03", *mode).agents()["Quiz_Agent"] == 1


def test_fewer_parts_on_a_migrated_course_stay_neutral(python_course, tmp_path):
    course = _migrated_course(python_course, tmp_path / "f")
    run = course.run("--parts", "html", "--session", "Session 01")
    assert not {"Quiz_Agent", "Sandbox_Agent", "Reading_Creator_SSOT"} & set(run.agents())
    assert "Không có tài nguyên nào cần xử lý" in run.output


# ---------------------------------------------------------------- buổi vi phạm tiên quyết


def summary_rows(run: Run) -> dict[str, list[str]]:
    """{"Session 01 - Lesson 01": các dòng của đơn vị đó trong báo cáo cuối}."""
    report = run.output.split("FINAL GENERATION REPORT:", 1)[1].split("CẢNH BÁO:", 1)[0]
    rows = {}
    for block in report.split("Unit: ")[1:]:
        head, *lines = [line for line in block.splitlines() if line.strip("= ")]
        session, lesson, *_ = head.split(" - ")
        if lesson.startswith("Lesson "):
            rows[f"{session} - {lesson}"] = lines
    return rows


BLOCKED_S1 = replace(PYTHON, known="Biến")  # dạy câu lệnh if mà cả môn không có toán tử so sánh
BLOCKED_S3 = replace(PYTHON, sessions=(*PYTHON.sessions[:2], ("Kế thừa lớp đơn hàng", PYTHON.sessions[2][1])))


@pytest.mark.parametrize("stack, argv, blocked, published", [
    pytest.param(BLOCKED_S3, (), ["Session 03 - Lesson 01"], ["Session 01 - Lesson 01", "Session 01 - Lesson 02"], id="buoi-3-mot-lesson"),
    pytest.param(BLOCKED_S1, ("--concurrency", "1"), ["Session 01 - Lesson 01", "Session 01 - Lesson 02"], ["Session 03 - Lesson 01"],
                 id="buoi-1-mot-luong"),
    pytest.param(BLOCKED_S1, (), ["Session 01 - Lesson 01", "Session 01 - Lesson 02"], ["Session 03 - Lesson 01"], id="buoi-1-nhieu-luong"),
])
def test_blocked_session_does_not_end_a_parallel_run(tmp_path, stack, argv, blocked, published):
    """Một lesson hỏng ở chế độ --parallel từng làm cả lượt chạy thoát bằng traceback, các buổi sau không được dựng."""
    course = Factory.create(tmp_path / "f", stack)
    parallel = course.run(*PARTS, "--parallel", *argv, exit_code=1)
    rows = summary_rows(parallel)
    assert sorted(rows) == sorted(blocked + published)
    for unit in published:
        assert "- Status: PUBLISHED" in rows[unit][0], rows[unit]
    for unit in blocked:
        assert "BLOCKED (" in rows[unit][0] and "HTML Reading: ERROR" in "".join(rows[unit]), rows[unit]
    assert f"CẢNH BÁO: {len(blocked)} đơn vị CHƯA ĐẠT" in parallel.output
    # Chế độ tuần tự báo cùng lesson hỏng bằng đúng những dòng đó.
    session = blocked[0].split(" - ")[0]
    run = course.run(*PARTS, "--session", session, exit_code=1)
    assert {unit: rows[unit] for unit in blocked} == summary_rows(run)
    # Buổi bị chặn không có tài nguyên cấp buổi nào, ở cả hai chế độ; trang rà soát ghi là bị chặn.
    for output in (parallel.output, run.output):
        assert output.count(f"{session}: buổi bị chặn nên không sinh tài nguyên cấp buổi") == 1
    assert not [c for c in parallel.calls + run.calls if c["session"] == session and c["agent"].startswith("Session_Quiz")]
    assert not list(to_long_path(course.course).glob(f"{session}*/e*_quiz/*"))
    assert all("Bị chặn" in "".join(r) for r in dashboard_rows(course, session))


# ---------------------------------------------------------------- mã thoát và trang rà soát ở mọi cách chạy


@pytest.mark.parametrize("mode", [(), ("--parallel",)], ids=["tuan-tu", "song-song"])
def test_failing_run_exits_1_after_finishing_the_other_units(tmp_path, mode):
    course = Factory.create(tmp_path / "f", PYTHON)
    run = course.run(*PARTS, *mode, raise_for="Session 01/Lesson 01", exit_code=1)
    rows = summary_rows(run)
    assert "PUBLISHED" not in rows["Session 01 - Lesson 01"][0]
    assert all("- Status: PUBLISHED" in rows[u][0] for u in ("Session 01 - Lesson 02", "Session 03 - Lesson 01"))
    units = {row[0] for row in dashboard_rows(course)}
    assert len([u for u in units if "Lesson" in u]) == 3
    assert "Hỏng" in str(dashboard_rows(course, "Session 01 Lesson 01"))


def test_results_file_lets_the_overnight_script_see_a_healed_lesson(tmp_path):
    """Lượt chính thoát 1 vì một lesson; sinh lại riêng lesson đó đạt thì buổi đã xong, còn hỏng thì chưa."""
    from scripts.run_course_overnight import SessionOutcome

    course, outcome, path = Factory.create(tmp_path / "f", PYTHON), SessionOutcome(), tmp_path / "rows.json"
    broken = "Session 01/Lesson 01"

    def step(lesson, code, *argv, **options):
        path.unlink(missing_ok=True)
        course.run(*PARTS, "--session", "Session 01", "--results-file", path, *argv, exit_code=code, **options)
        outcome.record(lesson, code, json.loads(path.read_text(encoding="utf-8")))
        return outcome.problems()

    assert any(p.startswith("Lesson 01") for p in step("", 1, raise_for=broken))
    regen = ("--lesson", "1", "--force")
    assert step("Lesson 01", 1, *regen, raise_for=broken)
    assert step("Lesson 01", 0, *regen) == []


L1_READING = {"reject_reading": "Session 01/Lesson 01"}
L1_QUIZ = {"empty_quiz": "Session 01/Lesson 01"}


@pytest.mark.parametrize("main, done", [({**L1_READING, **L1_QUIZ}, False), (L1_QUIZ, True)], ids=["bai-doc-cho-duyet", "chi-thieu-quiz"])
def test_overnight_quiz_run_does_not_hide_a_reading_awaiting_review(tmp_path, monkeypatch, main, done):
    """Bài đọc bị từ chối ba lần nhưng qua cổng máy: lượt sinh riêng quiz thành công từng làm cả buổi được ghi là xong."""
    from cli.curriculum_parser import parse_all_sessions

    course = Factory.create(tmp_path / "f", PYTHON)
    course.course.mkdir(parents=True)
    spec = importlib.util.spec_from_file_location("overnight_in_box", course.box / "scripts" / "run_course_overnight.py")
    overnight = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, "overnight_in_box", overnight)
    spec.loader.exec_module(overnight)
    monkeypatch.setattr(overnight, "THEORY_PARTS", "html,quiz")
    ran = []

    class IO(overnight.RealIO):
        def proxy_ok(self):
            return True

        def run(self, cmd, label, timeout):
            ran.append(label)
            config = course.box / "run.json"
            config.write_text(json.dumps({"answers": str(FIXTURES / "python.json"), "log": str(course.box / "llm.jsonl"),
                                          **(main if label.endswith("_main") else {})}), encoding="utf-8")
            return super().run([cmd[0], str(FIXTURES / "run_cli.py"), str(config), *cmd[2:]], label, timeout)

    cfg = overnight.Config(pm=course.pm, course_dir=str(course.course), python=sys.executable, runtime_checks=False, last=1)
    io = IO(cfg, "KS26")
    monkeypatch.setenv("STORAGE_DIR", str(course.box / "storage"))
    row = overnight.run_course(cfg, parse_all_sessions(str(course.box / course.pm)), io)["sessions"][0]
    assert ran == ["Session 01_main", "Session 01_quiz_1"] and "fail" not in row["status"], row
    assert (row["done"], row["needs_review"]) == (done, not done), row
    assert (io.completed(), io.awaiting_review()) == (({1}, set()) if done else (set(), {1}))
    assert ("Lesson 01 html" in row["note"]) is not done
    # Điểm lưu cũng còn nhớ bài đọc chưa đạt: lượt đủ phần kiểm lại nó, rồi mới xong.
    again = course.run("--parts", "html,quiz", "--session", "Session 01")
    assert (again.agents()["UX_Reviewer"] > 0) is not done
    assert "- Status: PUBLISHED" in summary_rows(again)["Session 01 - Lesson 01"][0]


@MODES
@pytest.mark.parametrize("options, fewer, part, status", [
    ({"reject_reading": "Session 03/Lesson 01"}, "quiz", "html", "Pending Human Review"), ({"reject_quiz": True}, "html", "quiz", "Pending Human Review")])
def test_forced_run_of_one_part_keeps_the_other_part_unfinished(tmp_path, options, fewer, part, status, mode):
    course = Factory.create(tmp_path / "f", PYTHON)
    where, unit = ("--session", "Session 03"), "Session 03 - Lesson 01"
    course.run(*PARTS, *where, *mode, exit_code=1, **options)
    for _ in range(2):  # lượt --force thứ hai cũng không quên
        run = course.run("--parts", fewer, *where, *mode, "--force", exit_code=1)
        assert summary_rows(run)[unit][0].strip() == f"- Status: {status}"
        assert f"{part}: {status}" in run.output.split("CẢNH BÁO:", 1)[1]
    assert "- Status: PUBLISHED" in summary_rows(course.run(*PARTS, *where, *mode))[unit][0]
    assert "- Status: PUBLISHED" in summary_rows(course.run("--parts", fewer, *where, *mode, "--force"))[unit][0]
    assert _content_calls(course.run(*PARTS, *where, *mode)) == []


def test_dashboard_has_every_unit_in_a_parallel_run(python_course, tmp_path):
    course = Factory.create(tmp_path / "f", PYTHON)
    course.run(*PARTS, "--parallel")
    assert sorted(dashboard_rows(course)) == sorted(python_course.first_dashboard)
    assert not [r for r in dashboard_rows(course) if "slide" in r]


@pytest.mark.parametrize("mode", [(), ("--parallel",)], ids=["tuan-tu", "song-song"])
def test_dashboard_of_a_migrated_course_says_kept(python_course, tmp_path, mode):
    course = _migrated_course(python_course, tmp_path / "f")
    run = course.run(*PARTS, *mode)
    rows = dashboard_rows(course)
    assert rows and [r for r in rows if "Giữ bản cũ" not in r[3] and "SKIPPED" not in r[3]] == []
    assert "Không có tài nguyên nào cần xử lý" in run.output
