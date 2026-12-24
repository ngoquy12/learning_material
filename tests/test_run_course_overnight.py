"""scripts/run_course_overnight.py: bộ điều phối chạy cả môn theo chính sách của runbook (thay agent LLM)."""
import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "run_course_overnight.py"


def load():
    spec = importlib.util.spec_from_file_location("run_course_overnight", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["run_course_overnight"] = mod  # dataclass tra cứu module theo tên
    spec.loader.exec_module(mod)
    return mod


def unit(session, lesson="", status="PUBLISHED", artifact="session"):
    """Một dòng trong tệp kết quả của main.py (core/run_results.py: write_results)."""
    return {"session_id": session, "lesson_id": lesson, "artifact": artifact, "status": status, "needs_action": status not in ("PUBLISHED", "APPROVED")}


def result(kind, path, errors=()):
    return {"kind": kind, "path": path, "skipped_reason": "", "findings": [{"severity": "error", "message": m} for m in errors]}


def test_lenh_buoi_ly_thuyet_co_parts_va_buoi_khac_khong_co():
    mod = load()
    cfg = mod.Config(pm="PM.xlsx", course_dir="C", python="py")
    theory = mod.build_main_command(cfg, 3, "theory")
    other = mod.build_main_command(cfg, 4, "other")
    assert theory[:4] == ["py", "main.py", "--pm", "PM.xlsx"]
    assert theory[theory.index("--session") + 1] == "Session 03"
    assert theory[theory.index("--parts") + 1] == "html,quiz,practical_lab,homework,slide"
    assert "--force" not in theory and "--approve-pm" in theory
    assert "--parts" not in other and other[other.index("--session") + 1] == "Session 04"
    assert other[other.index("--domain") + 1] == "none" and other[other.index("--tech-stack") + 1] == "python/core"


def test_lenh_sinh_lai_mot_lesson_co_force_va_lesson():
    mod = load()
    cmd = mod.build_regen_command(mod.Config(pm="PM.xlsx", course_dir="C", python="py"), 7, 2)
    assert cmd[cmd.index("--lesson") + 1] == "2" and "--force" in cmd
    assert cmd[cmd.index("--parts") + 1] == "html,quiz" and cmd[cmd.index("--session") + 1] == "Session 07"


def test_phan_loai_session_theo_pm():
    mod = load()
    assert mod.classify({"session_type": "Lý thuyết", "lessons": [1, 2]}) == "theory"
    assert mod.classify({"session_type": "Thực hành", "lessons": []}) == "other"
    assert mod.classify({"session_type": "Mini project", "lessons": []}) == "other"


def test_lesson_nao_rot_cong_cap_lesson():
    mod = load()
    results = [
        result("reading", r"X\Lesson 01 - a\reading\reading.html"),
        result("quiz_lesson", r"X\Lesson 01 - a\lesson_quiz", ["Câu 1: lỗi"]),  # quiz sai thì sửa theo câu, không tính vào sinh lại lesson
        result("reading", r"X\Lesson 03 - c\reading\reading.html", ["từ cấm"]),
        result("exercise", r"X\Bài tập\1_co_ban", ["lỗi bài tập"]),
        result("reading_questions", r"X\Lesson 02 - b\reading_questions\reading_questions.md"),
    ]
    assert mod.failing_lessons(results) == [3]


def test_so_lan_chet_lien_tiep_dung_toan_bo():
    mod = load()
    state = mod.CrashCounter(limit=5)
    for _ in range(4):
        assert state.record(crashed=True) is False
    assert state.record(crashed=True) is True
    state2 = mod.CrashCounter(limit=5)
    for _ in range(4):
        state2.record(crashed=True)
    state2.record(crashed=False)
    assert state2.record(crashed=True) is False


class FakeIO:
    def __init__(self, crash_sessions=(), failing=None, proxy=True):
        self.commands = []
        self.crash_sessions = set(crash_sessions)
        self.failing = failing or {}
        self.proxy = proxy
        self.logs = []

    def proxy_ok(self):
        return self.proxy

    def sleep(self, seconds):
        self.logs.append(("sleep", seconds))

    def run(self, cmd, log_path, timeout):
        self.commands.append(cmd)
        sess = int(cmd[cmd.index("--session") + 1].split()[1])
        crashed = sess in self.crash_sessions and "--lesson" not in cmd
        return (1 if crashed else 0), (not crashed)

    def results(self, label):
        """Kết quả mà lượt main.py mang nhãn `label` ghi lại; mặc định mọi đơn vị đều đạt."""
        session, number = re.match(r"(Session \d+)_(?:regen_|quiz_)?(\d+|main)", label).groups()
        return [unit(session, "" if number == "main" else f"Lesson {int(number):02d}")]

    def verify(self, directory, runtime):
        return self.failing.get(Path(directory).name, [])

    def write_log(self, line):
        self.logs.append(("log", line))

    def log_contains(self, label, needle):
        return False

    def session_done(self, n, row):
        self.logs.append(("done", n))
        self.finished = getattr(self, "finished", set()) | {n}

    def claim(self, n):
        taken = getattr(self, "claimed", set())
        if n in taken:
            return False
        self.claimed = taken | {n}
        return True

    def is_done(self, n):
        return n in getattr(self, "finished", set())

    def repair(self, directory):
        self.logs.append(("repair", Path(directory).name))

    def wait_pid(self, pid):
        self.logs.append(("wait", pid))


def test_dieu_phoi_chay_theo_thu_tu_va_sinh_lai_lesson_rot_mot_lan(tmp_path):
    mod = load()
    cfg = mod.Config(pm="PM.xlsx", course_dir=str(tmp_path), python="py", first=1, last=3)
    sessions = [
        {"session_id": "Session 01", "session_type": "Lý thuyết", "lessons": [1, 2]},
        {"session_id": "Session 02", "session_type": "Thực hành", "lessons": []},
        {"session_id": "Session 03", "session_type": "Lý thuyết", "lessons": [1]},
    ]
    for n, name in ((1, "Session 01 - A"), (2, "Session 02 - B"), (3, "Session 03 - C")):
        (tmp_path / name).mkdir()
    (tmp_path / "Session 01 - A" / "Lesson 02 - b" / "reading").mkdir(parents=True)
    (tmp_path / "Session 01 - A" / "Lesson 02 - b" / "reading" / "reading.html").write_text("x" * 600, encoding="utf-8")
    io = FakeIO(failing={"Lesson 02 - b": [result("reading", r"X\Lesson 02 - b\reading\reading.html", ["từ cấm"])]})
    summary = mod.run_course(cfg, sessions, io)
    mains = [c for c in io.commands if "--lesson" not in c]
    assert [c[c.index("--session") + 1] for c in mains] == ["Session 01", "Session 02", "Session 03"]
    regens = [c for c in io.commands if "--lesson" in c]
    assert len([c for c in regens if c[c.index("--session") + 1] == "Session 01"]) >= 1
    assert all(c[c.index("--lesson") + 1] == "2" for c in regens if c[c.index("--session") + 1] == "Session 01")
    assert summary["stopped"] is None and len(summary["sessions"]) == 3


def test_dung_khi_nam_session_lien_tiep_chet_va_khong_dung_vi_cong_rot(tmp_path):
    mod = load()
    cfg = mod.Config(pm="PM.xlsx", course_dir=str(tmp_path), python="py", first=1, last=8, crash_limit=5)
    sessions = [{"session_id": f"Session {n:02d}", "session_type": "Thực hành", "lessons": []} for n in range(1, 9)]
    for n in range(1, 9):
        (tmp_path / f"Session {n:02d} - S").mkdir()
    io = FakeIO(crash_sessions=range(1, 9))
    summary = mod.run_course(cfg, sessions, io)
    assert summary["stopped"] and "5 session liên tiếp" in summary["stopped"]
    assert len([c for c in io.commands if "--lesson" not in c]) == 5


def test_proxy_mat_qua_han_thi_dung(tmp_path):
    mod = load()
    cfg = mod.Config(pm="PM.xlsx", course_dir=str(tmp_path), python="py", first=1, last=2, proxy_wait_s=600, proxy_poll_s=300)
    sessions = [{"session_id": "Session 01", "session_type": "Thực hành", "lessons": []}]
    (tmp_path / "Session 01 - S").mkdir()
    io = FakeIO(proxy=False)
    summary = mod.run_course(cfg, sessions, io)
    assert summary["stopped"] and "proxy" in summary["stopped"].lower()
    assert io.commands == []
    assert [s for s in io.logs if s[0] == "sleep"] == [("sleep", 300), ("sleep", 300)]


def test_hai_luong_khong_chay_trung_session_da_nhan(tmp_path):
    mod = load()
    sessions = [{"session_id": f"Session {n:02d}", "session_type": "Thực hành", "lessons": []} for n in range(1, 5)]
    for n in range(1, 5):
        (tmp_path / f"Session {n:02d} - S").mkdir()
    io = FakeIO()
    io.claim(2)  # luồng khác đã nhận Session 02
    cfg = mod.Config(pm="PM.xlsx", course_dir=str(tmp_path), python="py", first=1, last=4)
    mod.run_course(cfg, sessions, io)
    ran = [c[c.index("--session") + 1] for c in io.commands]
    assert ran == ["Session 01", "Session 03", "Session 04"]


def test_session_nhan_nuoi_cho_tien_trinh_cu_roi_chi_chay_phan_sau(tmp_path):
    mod = load()
    sessions = [{"session_id": "Session 03", "session_type": "Lý thuyết", "lessons": [1]}]
    (tmp_path / "Session 03 - C" / "Lesson 01 - a").mkdir(parents=True)
    cfg = mod.Config(pm="PM.xlsx", course_dir=str(tmp_path), python="py", first=3, last=3, adopt={3: 4242})
    io = FakeIO()
    summary = mod.run_course(cfg, sessions, io)
    assert ("wait", 4242) in io.logs
    assert [c for c in io.commands if "--lesson" not in c] == []  # không chạy main.py lại
    assert summary["sessions"][0]["session"] == "Session 03" and summary["sessions"][0]["returncode"] == 0


def test_quiz_lesson_loi_thi_sua_theo_cau_roi_kiem_lai_khong_sinh_lai_lesson(tmp_path):
    mod = load()
    sdir = tmp_path / "Session 01 - A"
    (sdir / "Lesson 01 - a" / "lesson_quiz").mkdir(parents=True)
    sessions = [{"session_id": "Session 01", "session_type": "Lý thuyết", "lessons": [1]}]
    state = {"fixed": False}

    class IO(FakeIO):
        def verify(self, directory, runtime):
            errors = [] if state["fixed"] else ["Câu 1: viện dẫn nguồn 'Mục N'"]
            return [result("quiz_lesson", str(sdir / "Lesson 01 - a" / "lesson_quiz"), errors)]

        def repair(self, directory):
            state["fixed"] = True
            super().repair(directory)

    io = IO()
    summary = mod.run_course(mod.Config(pm="PM.xlsx", course_dir=str(tmp_path), python="py", first=1, last=1), sessions, io)
    assert [l for l in io.logs if l[0] == "repair"] == [("repair", "Session 01 - A")]
    assert [c for c in io.commands if "--lesson" in c] == []
    assert "quiz_lesson=pass" in summary["sessions"][0]["status"]


def test_lesson_khong_co_quiz_thi_sinh_lai_rieng_quiz(tmp_path):
    mod = load()
    sdir = tmp_path / "Session 01 - A"
    (sdir / "Lesson 02 - b" / "lesson_quiz").mkdir(parents=True)
    sessions = [{"session_id": "Session 01", "session_type": "Lý thuyết", "lessons": [1, 2]}]
    state = {"made": False}

    class IO(FakeIO):
        def verify(self, directory, runtime):
            errors = [] if state["made"] else ["Quiz phải có đúng 5 câu, hiện có 0"]
            return [result("quiz_lesson", str(sdir / "Lesson 02 - b" / "lesson_quiz"), errors)]

        def run(self, cmd, log_path, timeout):
            if "--lesson" in cmd:
                state["made"] = True
            return super().run(cmd, log_path, timeout)

    io = IO()
    summary = mod.run_course(mod.Config(pm="PM.xlsx", course_dir=str(tmp_path), python="py", first=1, last=1), sessions, io)
    quiz_only = [c for c in io.commands if "--lesson" in c]
    assert len(quiz_only) == 1 and quiz_only[0][quiz_only[0].index("--parts") + 1] == "quiz"
    assert quiz_only[0][quiz_only[0].index("--lesson") + 1] == "2" and "--force" in quiz_only[0]
    assert "quiz_lesson=pass" in summary["sessions"][0]["status"]


# ---------------------------------------------------------------- mã thoát 1: còn đơn vị cần người xử lý


class ReviewIO(FakeIO):
    """main.py chạy hết, in báo cáo cuối nhưng thoát 1 và không ghi tệp mới nào."""

    def run(self, cmd, log_path, timeout):
        self.commands.append(cmd)
        return 1, False

    def results(self, label):
        return [unit(label.split("_")[0], status="PENDING_HUMAN_REVIEW")]

    def log_contains(self, label, needle):
        return needle == "FINAL GENERATION REPORT"


def test_session_cho_duyet_khong_bi_coi_la_chet(tmp_path):
    mod = load()
    cfg = mod.Config(pm="PM.xlsx", course_dir=str(tmp_path), python="py", crash_limit=2)
    sessions = [{"session_id": f"Session {n:02d}", "session_type": "Thực hành", "lessons": []} for n in (1, 2, 3)]
    summary = mod.run_course(cfg, sessions, ReviewIO())
    assert summary["stopped"] is None
    assert [r["needs_review"] for r in summary["sessions"]] == [True] * 3
    assert all("cần duyệt tay" in r["note"] for r in summary["sessions"])


def test_session_cho_duyet_khong_ghi_la_xong_va_khong_chay_lai_mai(tmp_path, monkeypatch):
    mod = load()
    monkeypatch.setattr(mod, "REPO", tmp_path)
    io = mod.RealIO(mod.Config(pm="PM.xlsx", course_dir=str(tmp_path)), "KS26")
    io.session_done(1, {"returncode": 0, "status": "reading=pass", "needs_review": False})
    io.session_done(2, {"returncode": 1, "status": "reading=pass", "needs_review": True})
    io.session_done(3, {"returncode": 1, "status": "không kiểm được", "needs_review": False})
    assert io.completed() == {1} and io.awaiting_review() == {2}
    assert [io.is_settled(n) for n in (1, 2, 3)] == [True, True, False]
    io.session_done(2, {"returncode": 0, "status": "reading=pass", "needs_review": False})
    assert io.completed() == {1, 2} and io.awaiting_review() == set()


# ---------------------------------------------------------------- xong hay chưa: theo trạng thái cuối, không theo một mã thoát


BAD = ["Thiếu mục"]


class StateIO(FakeIO):
    """`runs`: {nhãn lệnh: (mã thoát, các dòng kết quả hoặc None, lỗi cổng bài đọc sau lệnh đó, None nếu không đổi)}."""

    def __init__(self, lesson, runs, gate=()):
        super().__init__()
        self.lesson, self.runs, self.gate, self.labels = lesson, runs, list(gate), []

    def run(self, cmd, label, timeout):
        self.commands.append(cmd)
        self.labels.append(label)
        rc, _, gate = self.runs[label]
        self.gate = self.gate if gate is None else list(gate)
        return rc, True

    def results(self, label):
        return self.runs[label][1]

    def verify(self, directory, runtime):
        return [result("reading", str(self.lesson / "reading" / "reading.html"), self.gate)]

    def session_done(self, n, row):
        super().session_done(n, row)
        self.row = row


MAIN, REGEN, S01, L1, L2 = "Session 01_main", "Session 01_regen_2", "Session 01", "Lesson 01", "Lesson 02"
OK = [unit(S01, L1), unit(S01, L2)]


def _run(tmp_path, runs, gate=(), reading=False, **config):
    mod = load()
    lesson = tmp_path / "Session 01 - A" / "Lesson 02 - b"
    (lesson / "reading").mkdir(parents=True)
    if reading:  # có nội dung từ lượt trước: vòng kiểm trước main.py mới xét
        (lesson / "reading" / "reading.html").write_text("x" * 600, encoding="utf-8")
    io = StateIO(lesson, runs, gate)
    cfg = mod.Config(pm="PM.xlsx", course_dir=str(tmp_path), python="py", first=1, last=1, **config)
    mod.run_course(cfg, [{"session_id": S01, "session_type": "Lý thuyết", "lessons": [1, 2]}], io)
    return io


def _verdict(row):
    return "xong" if row.get("done", row["returncode"] == 0 and not row["needs_review"]) else "duyệt tay" if row["needs_review"] else "chưa xong"


@pytest.mark.parametrize("runs, gate, reading, verdict", [
    pytest.param({MAIN: (0, OK, BAD), REGEN: (1, [unit(S01, L2, "PENDING_HUMAN_REVIEW")], ())}, (), False, "duyệt tay", id="sinh-lai-con-cho-duyet"),
    pytest.param({MAIN: (0, OK, BAD), REGEN: (0, [unit(S01, L2)], None)}, (), False, "duyệt tay", id="cong-van-rot"),
    pytest.param({MAIN: (0, OK, BAD), REGEN: (0, [unit(S01, L2)], ())}, (), False, "xong", id="sinh-lai-dat"),
    pytest.param({MAIN: (1, [unit(S01, L1), unit(S01, L2, "FAILED")], BAD), REGEN: (0, [unit(S01, L2)], ())}, (), False, "xong",
                 id="main-hong-sinh-lai-chua-duoc"),
    pytest.param({MAIN: (1, [unit(S01, L1, "FAILED"), unit(S01, L2, "FAILED")], BAD), REGEN: (0, [unit(S01, L2)], ())}, (), False,
                 "duyệt tay", id="lesson-khac-van-hong"),
    pytest.param({MAIN: (1, [*OK, unit(S01, "", "FAILED (lỗi)", "Bài tập về nhà")], BAD), REGEN: (0, [unit(S01, L2)], ())}, (), False,
                 "duyệt tay", id="tai-nguyen-buoi-van-hong"),
    pytest.param({MAIN: (0, OK, BAD), REGEN: (124, None, ())}, (), False, "duyệt tay", id="sinh-lai-qua-gio"),
    pytest.param({MAIN: (0, OK, BAD), REGEN: (1, [unit(S01, L2)], ())}, (), False, "duyệt tay", id="ma-thoat-trai-ket-qua"),
    pytest.param({MAIN: (0, None, ())}, (), False, "duyệt tay", id="main-khong-co-ket-qua"),
    pytest.param({MAIN: (0, [], ())}, (), False, "duyệt tay", id="main-khong-bao-don-vi-nao"),
    pytest.param({REGEN: (1, [unit(S01, L2, "FAILED")], ()), MAIN: (0, [unit(S01, L1)], ())}, BAD, True, "duyệt tay", id="truoc-main-hong"),
    pytest.param({REGEN: (124, None, ()), MAIN: (0, [unit(S01, L1)], ())}, BAD, True, "duyệt tay", id="truoc-main-qua-gio"),
    pytest.param({REGEN: (1, [unit(S01, L2, "FAILED")], ()), MAIN: (0, OK, ())}, BAD, True, "xong", id="truoc-main-hong-main-chua-duoc"),
    pytest.param({REGEN: (0, [unit(S01, L2)], None), MAIN: (0, OK, None)}, BAD, True, "duyệt tay", id="truoc-main-cong-van-rot"),
])
def test_xong_hay_can_duyet_theo_trang_thai_cuoi(tmp_path, runs, gate, reading, verdict):
    io = _run(tmp_path, runs, gate, reading)
    assert _verdict(io.row) == verdict, io.row
    assert ("cần duyệt tay" in io.row["note"]) is (verdict == "duyệt tay")
    assert io.labels == list(runs)  # mỗi lesson sinh lại nhiều nhất một lần


@pytest.mark.parametrize("rc, rows, verdict", [
    (0, [unit(S01, L2)], "xong"), (1, [unit(S01, L2, "PENDING_HUMAN_REVIEW")], "duyệt tay"), (124, None, "duyệt tay")])
def test_ket_qua_sinh_lai_rieng_quiz_cung_duoc_tinh(tmp_path, monkeypatch, rc, rows, verdict):
    def verify(io, directory, runtime):
        made = "Session 01_quiz_2" in io.labels
        return [result("quiz_lesson", str(io.lesson / "lesson_quiz"), [] if made else ["Quiz phải có đúng 5 câu, hiện có 0"])]

    monkeypatch.setattr(StateIO, "verify", verify)
    io = _run(tmp_path, {MAIN: (0, OK, None), "Session 01_quiz_2": (rc, rows, None)})
    assert _verdict(io.row) == verdict, io.row


@pytest.mark.parametrize("results", [[], [result("unknown", "X", ["Không duyệt được đường dẫn"])], [result("exercise", "X", BAD)]],
                         ids=["khong-co-cong", "loi-duyet-cay", "cong-cap-buoi-rot"])
def test_cong_khong_dat_hoac_khong_kiem_duoc_thi_can_duyet_tay(tmp_path, monkeypatch, results):
    monkeypatch.setattr(StateIO, "verify", lambda *a: results)
    assert _verdict(_run(tmp_path, {MAIN: (0, OK, None)}).row) == "duyệt tay"


def test_session_nhan_nuoi_khong_co_bao_cao_ket_qua_thi_can_duyet_tay(tmp_path):
    io = _run(tmp_path, {}, adopt={1: 4242})
    assert io.row["returncode"] == 0 and _verdict(io.row) == "duyệt tay" and io.labels == []


def test_main_chet_van_tinh_la_chet_khong_phai_cho_duyet(tmp_path):
    mod = load()
    (tmp_path / "Session 01 - A").mkdir()
    io = FakeIO(crash_sessions=[1])
    summary = mod.run_course(mod.Config(pm="P", course_dir=str(tmp_path), last=1), [{"session_id": S01, "session_type": "Lý thuyết", "lessons": [1]}], io)
    assert _verdict(summary["sessions"][0]) == "chưa xong"


def test_session_duoc_chua_duoc_ghi_la_xong(tmp_path, monkeypatch):
    mod = load()
    monkeypatch.setattr(mod, "REPO", tmp_path)
    io = mod.RealIO(mod.Config(pm="PM.xlsx", course_dir=str(tmp_path)), "KS26")
    io.session_done(1, {"returncode": 1, "status": "reading=pass", "needs_review": False, "done": True})
    io.session_done(2, {"returncode": 0, "status": "reading=fail", "needs_review": True, "done": False})
    assert io.completed() == {1} and io.awaiting_review() == {2}


def test_lenh_that_ghi_va_doc_tep_ket_qua(tmp_path, monkeypatch):
    """RealIO truyền --results-file cho main.py và đọc lại đúng tệp của lượt đó; tiến trình quá giờ thì không có kết quả."""
    from core.run_results import unit_row, write_results

    mod = load()
    monkeypatch.setattr(mod, "REPO", tmp_path)
    io = mod.RealIO(mod.Config(pm="PM.xlsx", course_dir=str(tmp_path)), "KS26")
    write_results([unit_row(S01, L1, "A", "PUBLISHED"), unit_row(S01, L2, "B", "APPROVED", parts={"quiz": "PENDING_HUMAN_REVIEW"})],
                  tmp_path / "rows.json")
    copy = "import shutil, sys; shutil.copy('rows.json', sys.argv[sys.argv.index('--results-file') + 1])"
    assert io.run([sys.executable, "-c", copy], MAIN, 60)[0] == 0
    assert [(r["lesson_id"], r["needs_action"]) for r in io.results(MAIN)] == [(L1, False), (L2, True)]
    assert io.run([sys.executable, "-c", "import time; time.sleep(30)"], REGEN, 1)[0] == 124
    assert io.results(REGEN) is None and io.results("chưa chạy") is None


def test_phan_loai_theo_dung_quy_tac_cua_pipeline():
    mod = load()
    assert mod.classify({"session_id": "Session 01", "title": "Vòng lặp", "session_type": "LT", "lessons": [1]}) == "theory"
    assert mod.classify({"session_id": "Session 01", "title": "Vòng lặp", "session_type": "Lý thuyết ", "lessons": [1]}) == "theory"
    assert mod.classify({"session_id": "Session 01", "title": "Vòng lặp", "session_type": "Lý thuyết + Thực hành", "lessons": [1]}) == "other"


# ---------------------------------------------------------------- từng phần: một lượt chỉ thay kết quả của phần nó chạy


def lesson_unit(lesson, covered, **parts):
    """Dòng kết quả của một lesson kèm trạng thái từng phần và các phần mà lượt đó chạy."""
    bad = {p for p, status in parts.items() if status not in ("Approved", "Skipped")}
    return {**unit(S01, lesson), "needs_action": bool(bad), "status": "Pending Human Review" if bad else "PUBLISHED", "covered": list(covered),
            "parts": {p: {"status": status, "needs_action": p in bad} for p, status in parts.items()}}


BOTH, QUIZ = ("html", "reading_questions", "quiz"), ("reading_questions", "quiz")
QUIZ_OK = lesson_unit(L1, QUIZ, quiz="Approved", reading_questions="Approved")
ALL_OK = lesson_unit(L1, BOTH, html="Approved", quiz="Approved", reading_questions="Approved")
WAITING = "Pending Human Review"


@pytest.mark.parametrize("steps, left", [
    pytest.param([(BOTH, 1, [lesson_unit(L1, BOTH, html=WAITING, quiz="FAILED")]), (QUIZ, 0, [QUIZ_OK])], ["Lesson 01 html"], id="bai-doc-con-cho"),
    pytest.param([(BOTH, 1, [lesson_unit(L1, BOTH, html="Approved", quiz="FAILED")]), (QUIZ, 0, [QUIZ_OK])], [], id="quiz-da-chua"),
    pytest.param([(BOTH, 124, None), (QUIZ, 0, [QUIZ_OK])], ["Lesson 01 html"], id="khong-ro-chi-xoa-phan-da-chay"),
    pytest.param([(BOTH, 124, None), (BOTH, 0, [ALL_OK])], [], id="khong-ro-roi-chay-du"),
    pytest.param([(BOTH, 1, [unit(S01, L1, "FAILED (hết lượt)")]), (QUIZ, 0, [QUIZ_OK])], ["Lesson 01 session: FAILED"], id="ngoai-le-roi-quiz-dat"),
    pytest.param([(BOTH, 1, [unit(S01, L1, "FAILED (hết lượt)")]), (BOTH, 0, [ALL_OK])], [], id="ngoai-le-roi-chay-du"),
    pytest.param([(BOTH, 0, [ALL_OK]), (QUIZ, 1, [lesson_unit(L1, QUIZ, quiz="Approved", html=WAITING)])], ["Lesson 01 html"], id="lan-sau-moi-lo-ra"),
    pytest.param([(QUIZ, 0, [QUIZ_OK, unit(S01, L1, "FAILED (ghi tệp)")])], ["Lesson 01 session: FAILED"], id="hai-dong-cung-lesson"),
])
def test_a_run_replaces_only_the_parts_it_covered(steps, left):
    outcome = load().SessionOutcome()
    for parts, rc, rows in steps:
        outcome.record(L1, rc, rows, parts)
    problems = outcome.problems()
    assert len(problems) == len(left) and all(p.startswith(text) for p, text in zip(problems, left)), problems


def test_sinh_lai_qua_gio_roi_sinh_rieng_quiz_van_can_duyet(tmp_path, monkeypatch):
    """Lượt sinh lại cả lesson quá giờ (không rõ kết quả); lượt sinh riêng quiz sau đó đạt không xác nhận được bài đọc."""
    def verify(io, directory, runtime):
        missing = [] if "Session 01_quiz_2" in io.labels else ["Quiz phải có đúng 5 câu, hiện có 0"]
        return [result("reading", str(io.lesson / "reading" / "reading.html"), io.gate), result("quiz_lesson", str(io.lesson / "lesson_quiz"), missing)]

    monkeypatch.setattr(StateIO, "verify", verify)
    quiz = [lesson_unit(L2, QUIZ, quiz="Approved", reading_questions="Approved")]
    io = _run(tmp_path, {MAIN: (0, OK, BAD), REGEN: (124, None, ()), "Session 01_quiz_2": (0, quiz, None)})
    assert _verdict(io.row) == "duyệt tay" and "Lesson 02 html" in io.row["note"]


def test_tep_ket_qua_mang_trang_thai_tung_phan(tmp_path):
    from core.run_results import stopped_row, unit_row, write_results

    write_results([unit_row(S01, L1, "A", "Pending", requested=["quiz"], parts={"quiz": "Approved", "html": WAITING}),
                   stopped_row(S01, L2, "B", "lỗi"), unit_row(S01, "", "Quiz", "Approved", artifact="session_quiz", parts={"exit_quiz": "Approved"})],
                  tmp_path / "rows.json", ["quiz", "homework"])
    first, second, third = json.loads((tmp_path / "rows.json").read_text(encoding="utf-8"))
    assert first["covered"] == second["covered"] == ["quiz", "reading_questions"] and third["covered"] == ["exit_quiz", "session_quiz"]
    assert first["parts"] == {"quiz": {"status": "Approved", "needs_action": False}, "html": {"status": WAITING, "needs_action": True}}
    assert (second["parts"], second["needs_action"]) == ({}, True)
