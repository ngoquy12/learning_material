"""scripts/run_course_overnight.py: bộ điều phối chạy cả môn theo chính sách của runbook (thay agent LLM)."""
import importlib.util
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "run_course_overnight.py"


def load():
    spec = importlib.util.spec_from_file_location("run_course_overnight", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["run_course_overnight"] = mod  # dataclass tra cứu module theo tên
    spec.loader.exec_module(mod)
    return mod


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


def test_phan_loai_theo_dung_quy_tac_cua_pipeline():
    mod = load()
    assert mod.classify({"session_id": "Session 01", "title": "Vòng lặp", "session_type": "LT", "lessons": [1]}) == "theory"
    assert mod.classify({"session_id": "Session 01", "title": "Vòng lặp", "session_type": "Lý thuyết ", "lessons": [1]}) == "theory"
    assert mod.classify({"session_id": "Session 01", "title": "Vòng lặp", "session_type": "Lý thuyết + Thực hành", "lessons": [1]}) == "other"
