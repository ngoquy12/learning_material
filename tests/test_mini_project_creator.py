"""Gói mini project: đề 6 mục, tiêu chí 100 điểm, starter + test công khai, đáp án + test ẩn, cổng chạy pytest thật."""
import copy
import importlib.util
import json

import pytest

from agents.creators import mini_project_creator as mpc
from core.harness.gates import mini_project as gate
from core.harness.options import VerifyOptions
from core.harness.registry import detect_kind

HAS_PYTEST = importlib.util.find_spec("pytest") is not None

QUEUE_OK = '''class TaskQueue:
    """Hàng đợi công việc theo thứ tự đến trước phục vụ trước."""

    def __init__(self):
        self._items = []
        self._head = 0

    def push(self, task: str) -> None:
        if not task:
            raise ValueError("Tên công việc không được rỗng")
        self._items.append(task)

    def pop(self) -> str:
        if self._head >= len(self._items):
            raise IndexError("Hàng đợi rỗng")
        task = self._items[self._head]
        self._head += 1
        return task

    def size(self) -> int:
        return len(self._items) - self._head
'''

QUEUE_STUB = '''class TaskQueue:
    """Hàng đợi công việc theo thứ tự đến trước phục vụ trước."""

    def __init__(self):
        raise NotImplementedError

    def push(self, task: str) -> None:
        raise NotImplementedError

    def pop(self) -> str:
        raise NotImplementedError

    def size(self) -> int:
        raise NotImplementedError
'''

PUBLIC = """import pytest

from task_queue import TaskQueue


def test_new_queue_is_empty():
    assert TaskQueue().size() == 0


def test_push_increases_size_one_by_one():
    q = TaskQueue()
    q.push("a")
    assert q.size() == 1
    q.push("b")
    assert q.size() == 2


def test_pop_returns_first_pushed():
    q = TaskQueue()
    q.push("a")
    q.push("b")
    assert q.pop() == "a"


def test_pop_decreases_size():
    q = TaskQueue()
    q.push("a")
    q.push("b")
    q.pop()
    assert q.size() == 1


def test_empty_task_rejected():
    with pytest.raises(ValueError):
        TaskQueue().push("")


def test_pop_empty_raises():
    with pytest.raises(IndexError):
        TaskQueue().pop()
"""
HIDDEN = """import pytest

from task_queue import TaskQueue


def test_fifo_order_three():
    q = TaskQueue()
    for t in ("x", "y", "z"):
        q.push(t)
    assert [q.pop(), q.pop(), q.pop()] == ["x", "y", "z"]


def test_size_zero_after_all_popped():
    q = TaskQueue()
    q.push("x")
    q.pop()
    assert q.size() == 0


def test_pop_after_empty_raises_again():
    q = TaskQueue()
    q.push("x")
    q.pop()
    with pytest.raises(IndexError):
        q.pop()


def test_interleaved_push_pop():
    q = TaskQueue()
    q.push("a")
    q.push("b")
    assert q.pop() == "a"
    q.push("c")
    assert q.pop() == "b"
    assert q.pop() == "c"


def test_size_after_interleaving():
    q = TaskQueue()
    q.push("a")
    q.push("b")
    q.pop()
    q.push("c")
    assert q.size() == 2


def test_none_task_rejected():
    with pytest.raises(ValueError):
        TaskQueue().push(None)


def test_many_items_keep_order():
    q = TaskQueue()
    for n in range(50):
        q.push(f"t{n}")
    assert q.pop() == "t0" and q.size() == 49


def test_single_item_roundtrip():
    q = TaskQueue()
    q.push("only")
    assert q.pop() == "only" and q.size() == 0
"""


def payload(**over):
    data = {
        "title": "Bảng điều phối công việc của nhóm trực kỹ thuật",
        "slug": "bang_dieu_phoi_cong_viec",
        "objectives": ["Chọn cấu trúc phù hợp cho từng phần của ứng dụng.", "Viết mã có kiểm thử tự động.",
                       "Giải thích độ phức tạp các thao tác chính."],
        "context": "Nhóm trực kỹ thuật nhận yêu cầu liên tục trong ca. Trưởng ca cần biết việc nào đến trước, việc nào đang chờ, "
                   "và cần hoàn tác thao tác giao việc nhầm. Danh sách hiện ghi tay nên hay sót việc.",
        "features": [{"id": f"F{i}", "name": f"Chức năng {i}", "module": "task_queue.py", "description": "Nhận và trả việc."}
                     for i in range(1, 5)],
        "constraints": ["Thao tác lấy việc kế tiếp chạy trong thời gian hằng số.", "Chỉ dùng thư viện chuẩn."],
        "data_structure_questions": ["Phần hàng đợi dùng cấu trúc nào, vì sao?", "Độ phức tạp của push và pop?",
                                     "Một cấu trúc khác đã cân nhắc và lý do không chọn?"],
        "milestones": [{"time": "0:00-1:00", "goal": "Hàng đợi", "deliverable": "Test công khai F1-F2 xanh"},
                       {"time": "1:00-2:30", "goal": "Hoàn tác", "deliverable": "Test F3-F4 xanh"},
                       {"time": "2:30-4:00", "goal": "README", "deliverable": "README trả lời mục 4"}],
        "submission": "Nộp thư mục `[Tên Lớp]_[Môn Học]_Session11_MiniProject` kèm README.md và ít nhất 5 commit.",
        "rubric_sections": [
            {"name": "Test tự động", "points": 45, "items": ["Đạt test công khai và test ẩn."]},
            {"name": "Lựa chọn cấu trúc dữ liệu và README", "points": 20, "items": ["Trả lời đủ mục 4."]},
            {"name": "Xử lý lỗi và trường hợp biên", "points": 15, "items": ["Báo lỗi đúng loại."]},
            {"name": "Chất lượng mã nguồn", "points": 10, "items": ["Tên tiếng Anh, chú thích tiếng Việt."]},
            {"name": "Nộp bài và lịch sử commit", "points": 10, "items": ["Đủ 5 commit theo mốc."]},
            {"name": "Điểm cộng", "points": 10, "bonus": True, "items": ["Tự viết thêm test."]},
        ],
        "starter_files": {"task_queue.py": QUEUE_STUB, "tests/test_public.py": PUBLIC},
        "solution_files": {"task_queue.py": QUEUE_OK, "tests/test_public.py": PUBLIC},
        "hidden_tests": {"tests/test_hidden.py": HIDDEN},
        "guide": "Chạy test công khai rồi test ẩn; đối chiếu README với câu hỏi mục 4.",
    }
    data.update(over)
    return data


def fake_llm(*payloads):
    calls = []

    def llm(system_prompt, user_prompt):
        calls.append(user_prompt)
        return json.dumps(payloads[min(len(calls), len(payloads)) - 1], ensure_ascii=False)

    llm.calls = calls
    return llm


ARGS = dict(session_id="Session 11", session_title="Mini Project 1: thư viện CTDL tuyến tính", tech_stack="python/core",
            previous_lessons_text="Mảng, danh sách liên kết, ngăn xếp, hàng đợi", forbidden_scope="lambda",
            allowed_scope="class và đối tượng cơ bản")


def test_de_co_dung_6_muc_theo_thu_tu_va_tieu_chi_100_diem():
    pkg = mpc._package_from_response(json.dumps(payload(), ensure_ascii=False), language="python", session_id="Session 11")
    heads = [l for l in pkg.brief_md.splitlines() if l.startswith("### ")]
    assert len(heads) == 6 and all(k in h.lower() for k, h in zip(gate.SECTIONS, heads))
    assert "Tổng điểm: 100 điểm" in pkg.criteria_md and not pkg.issues


@pytest.mark.skipif(not HAS_PYTEST, reason="cần pytest")
def test_goi_dung_dat_cong_ngay_lan_dau_va_ghi_dung_cay(tmp_path):
    llm = fake_llm(payload())
    pkg = mpc.generate_mini_project_package(ARGS["session_id"], ARGS["session_title"], tmp_path, ARGS["tech_stack"],
                                            ARGS["previous_lessons_text"], ARGS["forbidden_scope"], ARGS["allowed_scope"],
                                            chosen_domain="NONE", llm=llm)
    assert pkg.issues == [] and pkg.attempts == 1
    folder = tmp_path / "Mini project"
    assert detect_kind(folder) == "mini_project"
    assert (folder / "tai_lieu_giang_vien" / "test_an" / "tests" / "test_hidden.py").is_file()
    assert gate.check_mini_project(folder, VerifyOptions(runtime=True)).status == "pass"
    assert "everyday scenario" in llm.calls[0] and "NONE" not in llm.calls[0]
    assert "QUY TẮC CỦA SKILL mini_project_generator" in llm.calls[0]


@pytest.mark.skipif(not HAS_PYTEST, reason="cần pytest")
def test_dap_an_sai_test_an_thi_tra_loi_cu_the_va_sinh_lai(tmp_path):
    broken = QUEUE_OK.replace("task = self._items[self._head]", "task = self._items[-1]")  # lấy nhầm phần tử cuối: test ẩn đỏ
    llm = fake_llm(payload(solution_files={"task_queue.py": broken, "tests/test_public.py": PUBLIC}), payload())
    pkg = mpc.build_mini_project(**ARGS, llm=llm)
    assert pkg.attempts == 2 and pkg.issues == []
    assert "Đáp án mẫu chưa đạt" in llm.calls[1]


@pytest.mark.skipif(not HAS_PYTEST, reason="cần pytest")
def test_starter_da_xanh_het_va_dinh_danh_tieng_viet_bi_bat(tmp_path):
    vn = QUEUE_OK.replace("def size", "def kich_thuoc").replace("q.size()", "q.kich_thuoc()")
    data = payload(starter_files={"task_queue.py": QUEUE_OK, "tests/test_public.py": PUBLIC},
                   solution_files={"task_queue.py": vn + "\n    def size(self) -> int:\n        return self.kich_thuoc()\n",
                                   "tests/test_public.py": PUBLIC})
    pkg = mpc.build_mini_project(**ARGS, llm=fake_llm(data), max_attempts=1)
    text = "\n".join(pkg.issues)
    assert "Starter đã đạt hết test công khai" in text and "kich_thuoc" in text


def test_thieu_test_an_va_so_muc_sai_bi_bao(tmp_path):
    data = payload(hidden_tests={}, milestones=[])
    pkg = mpc.build_mini_project(**ARGS, llm=fake_llm(data), max_attempts=1)
    text = "\n".join(pkg.issues)
    assert "hidden_tests" in text and "`milestones` cần 3-5 mục" in text


def test_bo_mini_project_cu_duoc_chuyen_ra_kho_luu_tru(tmp_path):
    old = tmp_path / "Bài kiểm tra đầu giờ"
    old.mkdir()
    (old / "bai_kiem_tra_01").write_text("cũ", encoding="utf-8")
    mpc.generate_mini_project_package(ARGS["session_id"], ARGS["session_title"], tmp_path, ARGS["tech_stack"],
                                      llm=fake_llm(payload(hidden_tests={})), archive_root=tmp_path / "archive")
    assert not old.exists() and list((tmp_path / "archive").rglob("bai_kiem_tra_01"))


def test_prompt_mini_project_mang_yeu_cau_cua_pm():
    llm = fake_llm(payload(hidden_tests={}))
    mpc.build_mini_project(**ARGS, llm=llm, max_attempts=1, session_requirements="nộp nhật ký phản biện AI-2")
    assert "SESSION REQUIREMENTS FROM THE PM" in llm.calls[0] and "nhật ký phản biện AI-2" in llm.calls[0]


def test_session_khong_co_lesson_giu_noi_dung_chi_tiet_cua_pm():
    from pathlib import Path
    from cli.curriculum_parser import parse_all_sessions

    pm = Path("output/pms/Cấu_trúc_dữ_liệu_và_giải_thuật_I/PM_IT301_CTDL_GT_I.xlsx")
    if not pm.is_file():
        import pytest
        pytest.skip("không có PM mẫu trên máy này")
    sessions = {s["session_id"]: s for s in parse_all_sessions(str(pm))}
    assert "AI" in sessions["Session 02"]["details"] and sessions["Session 01"]["details"] == ""
