"""Bộ sinh gói bài tập chuẩn Claude: render tất định, ghi cây thư mục, vòng nghiệm thu bằng cổng harness.

Hermetic: LLM giả, thư mục tạm. Phần chạy pytest thật bỏ qua nếu máy thiếu pytest.
"""
import importlib.util
import json
from pathlib import Path
from unittest.mock import patch

import pytest

from agents.creators.exercise_package_creator import (
    ExercisePackage,
    UnsafePackagePath,
    UnsupportedStack,
    build_verified_package,
    generate_exercise_package,
    render_brief,
    render_criteria,
    verify_exercise_package,
    write_exercise_package,
    write_manual_review_file,
)
from core.harness.gates.exercise import check_exercise
from core.harness.options import VerifyOptions

HAS_PYTEST = importlib.util.find_spec("pytest") is not None

TEST_SOURCE = '''import pytest

from stock import reserve_stock


def test_reserve_reduces_inventory():
    inventory = {"SKU1": 10}
    assert reserve_stock(inventory, "SKU1", 3) == 7
    assert inventory["SKU1"] == 7


def test_rejects_non_positive_quantity():
    with pytest.raises(ValueError):
        reserve_stock({"SKU1": 5}, "SKU1", 0)


def test_rejects_over_reserve():
    with pytest.raises(ValueError):
        reserve_stock({"SKU1": 2}, "SKU1", 5)


def test_unknown_sku_is_rejected():
    with pytest.raises(ValueError):
        reserve_stock({}, "SKU9", 1)
'''

SOLUTION_OK = '''def reserve_stock(inventory: dict, sku: str, quantity: int) -> int:
    """Giữ hàng cho đơn và trả về số lượng còn lại của mã hàng."""
    if quantity <= 0:
        raise ValueError("Số lượng phải lớn hơn 0")
    available = inventory.get(sku, 0)
    if quantity > available:
        raise ValueError("Không đủ hàng trong kho")
    inventory[sku] = available - quantity
    return inventory[sku]
'''

# Thiếu kiểm tra tồn kho: hai test biên đỏ.
SOLUTION_WRONG = '''def reserve_stock(inventory: dict, sku: str, quantity: int) -> int:
    """Giữ hàng cho đơn và trả về số lượng còn lại của mã hàng."""
    if quantity <= 0:
        raise ValueError("Số lượng phải lớn hơn 0")
    inventory[sku] = inventory.get(sku, 0) - quantity
    return inventory[sku]
'''

STARTER_STUB = '''def reserve_stock(inventory: dict, sku: str, quantity: int) -> int:
    """Giữ hàng cho đơn và trả về số lượng còn lại của mã hàng."""
    raise NotImplementedError
'''


def payload(solution: str = SOLUTION_OK, **over) -> dict:
    data = {
        "title": "Giữ hàng cho đơn đặt trước trong kho trung tâm",
        "slug": "giu_hang_cho_don_dat_truoc",
        "objectives": ["Viết hàm kiểm tra dữ liệu đầu vào trước khi cập nhật tồn kho.",
                       "Chặn các trường hợp biên khi số lượng vượt tồn kho."],
        "context": "Kho trung tâm nhận đơn đặt trước liên tục. Nhân viên báo có mã hàng bị âm tồn sau khi giữ hàng.",
        "rules_or_legacy_code": "Chỉ giữ hàng khi số lượng dương và không vượt tồn kho; mã hàng lạ bị từ chối.",
        "requirements": ["Hiện thực hàm `reserve_stock` trong `stock.py`.",
                         "Viết báo cáo phân tích đầu vào và đầu ra ngắn gọn."],
        "submission": "Nộp thư mục `[Tên Lớp]_Python_Session02_Ex07` lên GitHub kèm ít nhất 3 commit.",
        "sample_case": None,
        "rubric_sections": [
            {"name": "Đúng chức năng (test tự động)", "points": 50, "items": ["Đạt đủ test pytest."]},
            {"name": "Xử lý dữ liệu biên", "points": 30, "items": ["Chặn số lượng không hợp lệ."]},
            {"name": "Chất lượng mã nguồn", "points": 10, "items": ["Đặt tên tiếng Anh, thụt lề 4 khoảng trắng."]},
            {"name": "Nộp bài và lịch sử commit", "points": 10, "items": ["Đúng tên thư mục."]},
            {"name": "Điểm cộng", "points": 10, "bonus": True, "items": ["Tự viết thêm test."]},
        ],
        "starter_files": {"stock.py": STARTER_STUB, "tests/test_stock.py": TEST_SOURCE},
        "solution_files": {"stock.py": solution, "tests/test_stock.py": TEST_SOURCE},
        "guide": "Chạy `python -m pytest` trong thư mục dự án. Đáp án mẫu đạt 4/4 test; starter đạt 0/4.",
    }
    data.update(over)
    return data


def fake_llm_factory(*payloads):
    """LLM giả trả lần lượt các payload (lần cuối lặp lại); ghi lại prompt đã nhận."""
    calls: list[tuple[str, str]] = []

    def llm(system_prompt: str, user_prompt: str) -> str:
        calls.append((system_prompt, user_prompt))
        data = payloads[min(len(calls), len(payloads)) - 1]
        return "```json\n" + json.dumps(data, ensure_ascii=False) + "\n```"

    llm.calls = calls
    return llm


COMMON = dict(
    session_id="Session 02", session_title="Hàm và kiểm tra dữ liệu", tech_stack="python/core",
    previous_lessons_text="Hàm, điều kiện, dict", idx=7, level_name="Mức độ 3: Nâng cao - Xây dựng tính năng mới",
    pdf_level="chuyen_sau", forbidden_scope="class, lambda, decorator", allowed_scope="def, if, dict",
    chosen_domain="Quản lý kho",
)


def make_spec(**over) -> dict:
    spec = {
        "title": "Giữ hàng cho đơn đặt trước", "level_label": "Nâng cao 1", "language": "python",
        "pdf_level": "chuyen_sau", "objectives": ["Mục tiêu một", "Mục tiêu hai"],
        "context": "Kho trung tâm cần giữ hàng cho đơn đặt trước.",
        "rules_or_legacy_code": "Quy tắc: số lượng phải dương.",
        "requirements": ["Hiện thực hàm.", "2. Viết báo cáo."],
        "submission": "Nộp lên GitHub.",
        "rubric_sections": payload()["rubric_sections"],
    }
    spec.update(over)
    return spec


def h3_lines(md: str) -> list[str]:
    return [ln for ln in md.splitlines() if ln.startswith("### ")]


# ---------------------------------------------------------------- render tất định

def test_render_brief_has_exactly_five_h3_and_title():
    md = render_brief(make_spec())
    assert md.startswith("## <center>[Nâng cao 1] Giữ hàng cho đơn đặt trước</center>")
    assert h3_lines(md) == [
        "### **1. Mục tiêu**", "### **2. Bối cảnh & Vấn đề**", "### **3. Quy tắc nghiệp vụ**",
        "### **4. Yêu cầu đầu ra**", "### **5. Yêu cầu nộp bài**",
    ]
    assert "1. Hiện thực hàm." in md and "2. Viết báo cáo." in md


def test_render_brief_flattens_headings_from_llm_text():
    md = render_brief(make_spec(context="### Tiêu đề lạ\nNội dung bối cảnh."))
    assert len(h3_lines(md)) == 5


def test_render_brief_basic_level_shows_legacy_code_and_sample_table():
    spec = make_spec(
        pdf_level="co_ban", level_label="Cơ bản 1",
        legacy_files={"stock.py": "def reserve_stock(inventory, sku, quantity):\n    return 0\n"},
        sample_case={"input": "reserve_stock({'A': 1}, 'A', 2)", "buggy_output": "-1",
                     "expected_output": "ValueError", "failing_line": "inventory[sku] -= quantity",
                     "note": "Không kiểm tra tồn kho"},
    )
    md = render_brief(spec)
    assert "### **3. Mã nguồn hiện tại**" in h3_lines(md)
    assert "\n\n```python\n" in md and "\n```\n\n" in md
    assert "Kết quả thực tế bị lỗi (Buggy Output)" in md
    rows = [ln for ln in md.splitlines() if ln.startswith("| 1 ") or ln.startswith("| 2 ") or ln.startswith("| 3 ")]
    assert len(rows) == 3 and "..." not in rows[0] and "..." in rows[1] and "..." in rows[2]
    assert len(h3_lines(md)) == 5


def test_render_brief_blank_lines_around_fences():
    md = render_brief(make_spec(rules_or_legacy_code="Ví dụ:\n```python\nx = 1\n```\nHết."))
    lines = md.splitlines()
    open_i = lines.index("```python")
    close_i = lines.index("```", open_i + 1)
    assert lines[open_i - 1] == "" and lines[close_i + 1] == ""


def test_render_criteria_sums_to_100_and_has_bonus():
    md = render_criteria(make_spec())
    assert "### **Tiêu chí chấm điểm (AI / Mentor)**" in md
    assert "Tổng điểm: 100 điểm" in md
    assert "#### **1. Đúng chức năng (test tự động) — 50 điểm**" in md
    assert "#### **Điểm cộng khuyến khích (Bonus) — 10 điểm**" in md


# ---------------------------------------------------------------- sinh gói từ LLM giả

def test_generate_parses_json_and_normalizes_tests():
    data = payload()
    data["starter_files"] = {"stock.py": STARTER_STUB}  # starter thiếu test: bộ sinh chép từ đáp án
    pkg = generate_exercise_package(**COMMON, llm=fake_llm_factory(data))
    assert isinstance(pkg, ExercisePackage)
    assert pkg.issues == []
    assert pkg.idx == 7 and pkg.pdf_level == "chuyen_sau"
    assert pkg.starter_files["tests/test_stock.py"] == pkg.solution_files["tests/test_stock.py"]
    assert len(h3_lines(pkg.brief_md)) == 5
    assert pkg.brief_md.startswith("## <center>[Nâng cao 1] ")
    assert "Tổng điểm: 100 điểm" in pkg.criteria_md
    assert pkg.guide_md.startswith("# ")


def test_generate_prompt_carries_code_style_and_scope():
    llm = fake_llm_factory(payload())
    generate_exercise_package(**COMMON, llm=llm)
    system, user = llm.calls[0]
    assert "CHUẨN MÃ NGUỒN" in user
    assert "class, lambda, decorator" in user and "def, if, dict" in user
    assert "pytest" in user


def test_generate_reports_invalid_json_and_incomplete_rubric():
    pkg = generate_exercise_package(**COMMON, llm=lambda s, u: "không phải JSON")
    assert pkg.issues and not pkg.starter_files
    bad = payload(rubric_sections=[{"name": "Một", "points": 60, "items": ["x"]}])
    pkg2 = generate_exercise_package(**COMMON, llm=fake_llm_factory(bad))
    assert any("100" in i for i in pkg2.issues)


def test_unsupported_stack_raises():
    for stack in ("javascript/web", "Java Core"):
        with pytest.raises(UnsupportedStack):
            generate_exercise_package(**{**COMMON, "tech_stack": stack}, llm=lambda s, u: "{}")


# ---------------------------------------------------------------- ghi tệp an toàn

def make_pkg(**over) -> ExercisePackage:
    data = payload()
    pkg = ExercisePackage(
        idx=7, level_name="Nâng cao", pdf_level="chuyen_sau", title=data["title"],
        brief_md=render_brief(make_spec()), criteria_md=render_criteria(make_spec()),
        starter_files=dict(data["starter_files"]), solution_files=dict(data["solution_files"]),
        guide_md="# Hướng dẫn giảng viên Bài 7\n\nChạy `python -m pytest`.\n", issues=[],
    )
    for k, v in over.items():
        setattr(pkg, k, v)
    return pkg


def test_write_package_creates_expected_tree(tmp_path):
    write_exercise_package(make_pkg(), tmp_path, "7_van_dung_nang_cao_1_giu_hang")
    folder = tmp_path / "7_van_dung_nang_cao_1_giu_hang"
    assert (folder / "de_bai_bai_tap.md").read_text(encoding="utf-8").startswith("## <center>")
    assert (folder / "tieu_chi_cham_diem_ai.md").is_file()
    assert (folder / "starter" / "stock.py").is_file()
    assert (folder / "starter" / "tests" / "test_stock.py").is_file()
    teacher = tmp_path / "tai_lieu_giang_vien"
    assert (teacher / "dap_an_mau" / "bai_7" / "stock.py").is_file()
    assert (teacher / "dap_an_mau" / "bai_7" / "tests" / "test_stock.py").is_file()
    assert (teacher / "huong_dan_bai_7.md").is_file()
    assert "Không tìm thấy" not in "".join(
        f.message for f in check_exercise(folder, VerifyOptions(runtime=False)).findings if f.severity == "error"
    )
    static = check_exercise(folder, VerifyOptions(runtime=False))
    assert [f for f in static.findings if f.severity == "error"] == []


@pytest.mark.parametrize("bad_path", ["../x.py", "a/../../x.py", "/etc/x.py", "C:/x.py", "..\\x.py",
                                      "run.exe", "tests/", "data.csv", ""])
def test_write_rejects_unsafe_paths(tmp_path, bad_path):
    pkg = make_pkg()
    pkg.starter_files[bad_path] = "x = 1\n"
    with pytest.raises(UnsafePackagePath):
        write_exercise_package(pkg, tmp_path, "7_van_dung_nang_cao_1_giu_hang")
    assert not (tmp_path / "7_van_dung_nang_cao_1_giu_hang").exists()


def test_write_rejects_empty_content_and_folder_mismatch(tmp_path):
    pkg = make_pkg()
    pkg.solution_files["extra.py"] = "   \n"
    with pytest.raises(UnsafePackagePath):
        write_exercise_package(pkg, tmp_path, "7_x")
    with pytest.raises(ValueError):
        write_exercise_package(make_pkg(), tmp_path, "8_khac_so")


def test_generate_drops_unsafe_files_and_reports(tmp_path):
    data = payload()
    data["solution_files"]["../evil.py"] = "x = 1\n"
    pkg = generate_exercise_package(**COMMON, llm=fake_llm_factory(data))
    assert "../evil.py" not in pkg.solution_files
    assert any("evil" in i for i in pkg.issues)


# ---------------------------------------------------------------- nghiệm thu bằng cổng thật

@pytest.mark.skipif(not HAS_PYTEST, reason="cần pytest để chạy gói bài tập")
def test_verify_passes_for_correct_package(tmp_path):
    write_exercise_package(make_pkg(), tmp_path, "7_van_dung_nang_cao_1_giu_hang")
    warnings: list[str] = []
    assert verify_exercise_package(tmp_path, "7_van_dung_nang_cao_1_giu_hang", warnings=warnings) == []


@pytest.mark.skipif(not HAS_PYTEST, reason="cần pytest để chạy gói bài tập")
def test_verification_loop_retries_with_failing_test_names():
    llm = fake_llm_factory(payload(SOLUTION_WRONG), payload(SOLUTION_OK))
    pkg = build_verified_package(**COMMON, llm=llm)
    assert pkg.issues == []
    assert pkg.attempts == 2
    assert len(llm.calls) == 2
    first_user, second_user = llm.calls[0][1], llm.calls[1][1]
    assert "KHÔNG ĐẠT CỔNG" not in first_user
    assert "KHÔNG ĐẠT CỔNG" in second_user
    assert "test_rejects_over_reserve" in second_user  # tên test hỏng được trả lại cho model
    assert "def reserve_stock" in second_user  # kèm bản JSON trước


@pytest.mark.skipif(not HAS_PYTEST, reason="cần pytest để chạy gói bài tập")
def test_exhausted_attempts_keep_last_and_write_manual_review(tmp_path):
    llm = fake_llm_factory(payload(SOLUTION_WRONG))
    pkg = build_verified_package(**COMMON, llm=llm)
    assert len(llm.calls) == 3 and pkg.attempts == 3
    assert pkg.issues and any("test_rejects_over_reserve" in i for i in pkg.issues)
    path = write_manual_review_file(tmp_path, [
        {"idx": pkg.idx, "title": pkg.title, "folder": "7_x", "issues": pkg.issues, "warnings": pkg.warnings}
    ])
    text = (tmp_path / "tai_lieu_giang_vien" / "can_duyet_tay.md").read_text(encoding="utf-8")
    assert path == tmp_path / "tai_lieu_giang_vien" / "can_duyet_tay.md"
    assert "Bài 7" in text and "test_rejects_over_reserve" in text


def test_manual_review_file_removed_when_nothing_to_review(tmp_path):
    teacher = tmp_path / "tai_lieu_giang_vien"
    teacher.mkdir()
    (teacher / "can_duyet_tay.md").write_text("cũ", encoding="utf-8")
    assert write_manual_review_file(tmp_path, []) is None
    assert not (teacher / "can_duyet_tay.md").exists()


def test_vietnamese_identifiers_in_solution_are_reported(tmp_path):
    bad = SOLUTION_OK.replace("reserve_stock", "tinh_tong").replace("available", "so_luong")
    pkg = make_pkg()
    pkg.solution_files["stock.py"] = bad
    write_exercise_package(pkg, tmp_path, "7_van_dung_nang_cao_1_giu_hang")
    errors = verify_exercise_package(tmp_path, "7_van_dung_nang_cao_1_giu_hang")
    assert any("tinh_tong" in e and "stock.py" in e for e in errors)


def test_spoiler_comment_in_starter_is_reported(tmp_path):
    pkg = make_pkg()
    pkg.starter_files["stock.py"] = STARTER_STUB + "\n# LOGIC ERROR: thiếu kiểm tra tồn kho\n"
    write_exercise_package(pkg, tmp_path, "7_van_dung_nang_cao_1_giu_hang")
    errors = verify_exercise_package(tmp_path, "7_van_dung_nang_cao_1_giu_hang")
    assert any("gợi lỗi" in e for e in errors)


def test_missing_runtime_tool_is_warning_not_error(tmp_path):
    from core.harness.runners import ToolUnavailable

    write_exercise_package(make_pkg(), tmp_path, "7_van_dung_nang_cao_1_giu_hang")
    with patch("core.harness.runners.pytest_runner.run_pytest", side_effect=ToolUnavailable("thiếu pytest")):
        warnings: list[str] = []
        errors = verify_exercise_package(tmp_path, "7_van_dung_nang_cao_1_giu_hang", warnings=warnings)
    assert errors == []
    assert any("chưa kiểm runtime" in w.lower() for w in warnings)


# ---------------------------------------------------------------- reviewer giữ starter và tài liệu giảng viên

def test_reviewer_keeps_starter_and_teacher_dir(tmp_path):
    from agents.reviewers.homework_reviewer import cleanup_redundant_homework_assets, review_session_homework

    hw = tmp_path / "Bài tập"
    hw.mkdir()
    (hw / "tieu_chi_danh_gia.md").write_text("# Tiêu chí " + "x" * 400, encoding="utf-8")
    names = []
    for i in range(1, 17):
        name = f"{i}_bai_{i}"
        names.append(name)
        sub = hw / name
        sub.mkdir()
        (sub / "de_bai_bai_tap.md").write_text("# Đề " + "x" * 300, encoding="utf-8")
        (sub / "tieu_chi_cham_diem_ai.md").write_text("# Tiêu chí " + "x" * 300, encoding="utf-8")
    write_exercise_package(make_pkg(idx=1), hw, "1_bai_1")
    (hw / "tai_lieu_giang_vien" / "can_duyet_tay.md").write_text("# Cần duyệt tay\n", encoding="utf-8")
    (hw / "1_bai_1" / "ghi_chu_la.md").write_text("x" * 400, encoding="utf-8")  # tệp lạ trong thư mục bài vẫn bị dọn

    result = cleanup_redundant_homework_assets(hw, valid_folder_names=names)
    assert "tai_lieu_giang_vien" not in result["deleted_folders"]
    assert (hw / "1_bai_1" / "starter" / "stock.py").is_file()
    assert (hw / "tai_lieu_giang_vien" / "dap_an_mau" / "bai_1" / "stock.py").is_file()
    assert (hw / "tai_lieu_giang_vien" / "huong_dan_bai_1.md").is_file()
    assert (hw / "tai_lieu_giang_vien" / "can_duyet_tay.md").is_file()
    assert not (hw / "1_bai_1" / "ghi_chu_la.md").exists()

    review = review_session_homework(hw, auto_cleanup=True)
    assert review["status"] == "PASSED", review["errors"]
    assert review["total_folders"] == 16
    assert (hw / "1_bai_1" / "starter").is_dir() and (hw / "tai_lieu_giang_vien").is_dir()


# ---------------------------------------------------------------- bộ bài tập cả buổi

def _suite_fake_call_llm(*args, **kwargs):
    system_prompt = kwargs.get("system_prompt", args[0] if args else "")
    if "ONE JSON object" in system_prompt:
        sample = {"input": "reserve_stock({'A': 1}, 'A', 2)", "buggy_output": "-1",
                  "expected_output": "ValueError", "failing_line": "return inventory[sku]",
                  "note": "Không kiểm tra tồn kho"}
        return json.dumps(payload(sample_case=sample), ensure_ascii=False)
    return ""  # bài 16 dùng nội dung dự phòng như hiện nay


@pytest.mark.skipif(not HAS_PYTEST, reason="cần pytest để chạy gói bài tập")
def test_session_suite_python_builds_15_packages_plus_16(tmp_path):
    from agents.creators.homework_creator import generate_session_homework_suite

    session_dir = tmp_path / "Session 02"
    with patch("agents.creators.homework_creator.call_llm", side_effect=_suite_fake_call_llm):
        suite = generate_session_homework_suite(
            session_id="Session 02", session_title="Hàm và kiểm tra dữ liệu", tech_stack="python/core",
            previous_lessons_text="Hàm, điều kiện, dict", forbidden_scope="class, lambda",
            chosen_domain="Quản lý kho", session_dir_path=session_dir,
        )
    assert [e["idx"] for e in suite] == list(range(1, 16))
    hw = session_dir / "Bài tập"
    folders = sorted((d for d in hw.iterdir() if d.is_dir() and d.name[0].isdigit()),
                     key=lambda d: int(d.name.split("_")[0]))
    assert [int(d.name.split("_")[0]) for d in folders] == list(range(1, 17))
    for folder in folders:
        res = check_exercise(folder, VerifyOptions(runtime=False))
        errors = [f.message for f in res.findings if f.severity == "error"]
        assert errors == [], f"{folder.name}: {errors}"
    for n in range(1, 16):
        assert (hw / "tai_lieu_giang_vien" / "dap_an_mau" / f"bai_{n}" / "stock.py").is_file()
        assert (hw / "tai_lieu_giang_vien" / f"huong_dan_bai_{n}.md").is_file()
    assert not (hw / "tai_lieu_giang_vien" / "can_duyet_tay.md").exists()
    assert (hw / "tieu_chi_danh_gia.md").is_file()


def test_session_suite_keeps_legacy_path_for_other_stacks(tmp_path):
    from agents.creators.homework_creator import generate_session_homework_suite

    session_dir = tmp_path / "Session 01"
    calls = []

    def fake(*args, **kwargs):
        calls.append(kwargs.get("system_prompt", ""))
        return ""

    with patch("agents.creators.homework_creator.call_llm", side_effect=fake):
        generate_session_homework_suite(
            session_id="Session 01", session_title="Biến và kiểu dữ liệu", tech_stack="javascript/web",
            previous_lessons_text="Biến", chosen_domain="Quản lý kho", session_dir_path=session_dir,
        )
    assert not any("ONE JSON object" in c for c in calls)
    hw = session_dir / "Bài tập"
    assert not (hw / "tai_lieu_giang_vien").exists()


def test_session_suite_python_falls_back_to_legacy_when_model_returns_nothing(tmp_path):
    from agents.creators.homework_creator import generate_session_homework_suite

    session_dir = tmp_path / "Session 02"
    with patch("agents.creators.homework_creator.call_llm", return_value=""):
        suite = generate_session_homework_suite(
            session_id="Session 02", session_title="Cú pháp cơ bản", tech_stack="Python 3.12",
            previous_lessons_text="Biến", total_exercises=2, session_dir_path=session_dir,
        )
    assert [e["idx"] for e in suite] == [1, 2]
    review = (session_dir / "Bài tập" / "tai_lieu_giang_vien" / "can_duyet_tay.md").read_text(encoding="utf-8")
    assert "Bài 1" in review and "Bài 2" in review


def test_tieu_de_viet_hoa_tung_chu_duoc_chuan_hoa_kieu_cau():
    from agents.creators.exercise_package_creator import sentence_case_title

    assert sentence_case_title("Phân Tích Giải Thuật Đệ Quy Ghép Khoản Tiền Mừng") == "Phân tích giải thuật đệ quy ghép khoản tiền mừng"
    assert sentence_case_title("Mở Rộng Mảng Động DynamicArray Và Kiểm Thử AI") == "Mở rộng mảng động DynamicArray và kiểm thử AI"
    assert sentence_case_title("Sửa lỗi hàm đệ quy trong tủ đồ Python") == "Sửa lỗi hàm đệ quy trong tủ đồ Python"
