"""G2 nhóm bài tập: khối PIPELINE-RULES, kiểm phạm vi và chữ ký trong vòng nghiệm thu, mã nền chung, bộ bài tập tuần tự theo nhóm.

Hermetic: LLM giả, thư mục tạm. Phần chạy pytest thật bỏ qua nếu máy thiếu pytest.
"""
import importlib.util
import json
from pathlib import Path
from unittest.mock import patch

import pytest

from agents.creators import exercise_package_creator as epc
from agents.creators.exercise_package_creator import (
    ExercisePackage,
    build_verified_package,
    forbidden_constructs,
    generate_exercise_package,
    render_brief,
    render_shared_base,
    shared_base_from_package,
    submission_folder_name,
    verify_exercise_package,
    write_exercise_package,
)
from core.harness.text_rules import BANNED_WORDS
from tests.test_exercise_package_creator import (
    COMMON,
    SOLUTION_OK,
    STARTER_STUB,
    TEST_SOURCE,
    fake_llm_factory,
    make_pkg,
    make_spec,
    payload,
)

HAS_PYTEST = importlib.util.find_spec("pytest") is not None
needs_pytest = pytest.mark.skipif(not HAS_PYTEST, reason="cần pytest để chạy gói bài tập")

SOLUTION_WITH_LAMBDA = SOLUTION_OK.replace(
    "    available = inventory.get(sku, 0)\n",
    "    check = lambda value: value\n    available = check(inventory.get(sku, 0))\n",
)


# ---------------------------------------------------------------- khối PIPELINE-RULES trong prompt

def test_prompt_cua_goi_bai_tap_mang_khoi_quy_tac_cua_skill():
    llm = fake_llm_factory(payload())
    generate_exercise_package(**COMMON, llm=llm)
    user = llm.calls[0][1]
    assert "QUY TẮC CỦA SKILL exercise_generator" in user
    assert "EXACTLY 5 headings of level 3" in user
    assert all(w in user for w in BANNED_WORDS)  # từ cấm lấy từ text_rules qua placeholder
    assert "five shapes" in user.lower() or "5 shapes" in user  # quy tắc Mermaid 5 hình
    assert "Python core and C" in user  # ma trận tech stack ngắn


def test_prompt_khong_chep_tay_quy_tac_da_co_trong_khoi():
    text = (Path(__file__).resolve().parent.parent / "templates" / "prompts" / "exercise_package.j2").read_text(encoding="utf-8")
    assert "CORE PRINCIPLES" not in text and "thần thánh" not in text and "30-45 điểm" not in text


def test_prompt_co_ten_thu_muc_nop_bai_va_ma_nen():
    llm = fake_llm_factory(payload())
    generate_exercise_package(**COMMON, llm=llm, shared_base={"bai_1/stock.py": SOLUTION_OK})
    user = llm.calls[0][1]
    assert "[Tên Lớp]_[Môn Học]_Session02_Ex07" in user
    assert "=== BASE CODE" in user and "def reserve_stock" in user and "bai_1/stock.py" in user
    llm2 = fake_llm_factory(payload())
    generate_exercise_package(**COMMON, llm=llm2)
    assert "=== BASE CODE" not in llm2.calls[0][1]


def test_submission_folder_name():
    assert submission_folder_name("Session 02", 7) == "[Tên Lớp]_[Môn Học]_Session02_Ex07"
    assert submission_folder_name("Buổi 11", 15).endswith("Session11_Ex15")
    assert submission_folder_name("", 1).endswith("SessionXX_Ex01")


def test_render_brief_them_ten_thu_muc_nop_bai_neu_model_quen():
    md = render_brief(make_spec(submission="Nộp lên GitHub.", submission_folder="[Tên Lớp]_[Môn Học]_Session02_Ex07"))
    assert "`[Tên Lớp]_[Môn Học]_Session02_Ex07`" in md
    md2 = render_brief(make_spec(submission="Nộp thư mục [Tên Lớp]_[Môn Học]_Session02_Ex07.",
                                 submission_folder="[Tên Lớp]_[Môn Học]_Session02_Ex07"))
    assert md2.count("Session02_Ex07") == 1


def test_render_shared_base_gioi_han_va_giu_tep_gan_nhat():
    base = {f"bai_{i}/m{i}.py": "x = 1\n" * 200 for i in range(1, 6)}
    out = render_shared_base(base, limit=2500)
    assert "bai_5/m5.py" in out and "bai_1/m1.py" not in out
    assert render_shared_base(None) == ""


# ---------------------------------------------------------------- phạm vi kiến thức

def test_forbidden_constructs_tru_cau_truc_allowed_scope_cho_phep():
    assert forbidden_constructs("class, lambda, decorator", "def, if, dict", "python") == ["class", "decorator", "lambda"]
    assert forbidden_constructs("class, lambda", "đã học lambda, def", "python") == ["class"]
    assert forbidden_constructs("", "", "python") == []
    assert forbidden_constructs(["closure"], "", "python") == ["closure"]


def _write_files(root: Path, files: dict) -> None:
    for rel, code in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(code, encoding="utf-8")


def test_scope_findings_bat_lambda_trong_starter_va_bo_qua_test_va_khoi_ma_nen(tmp_path):
    starter = tmp_path / "starter"
    _write_files(starter, {
        "stock.py": "def f(x):\n    return sorted(x, key=lambda v: v)\n",
        "tests/test_stock.py": "def test_a():\n    assert (lambda: 1)() == 1\n",
    })
    found = epc._scope_findings(starter, "starter", "python", ["lambda"])
    assert len(found) == 1 and "starter/stock.py" in found[0] and "lambda" in found[0]
    _write_files(starter, {"stock.py": ("# ===== Mã nền (có sẵn, KHÔNG sửa) =====\n"
                                       "def f(x):\n    return sorted(x, key=lambda v: v)\n"
                                       "# ===== HẾT MÃ NỀN =====\n# ===== BÀI LÀM: demo =====\n")})
    assert epc._scope_findings(starter, "starter", "python", ["lambda"]) == []


def test_signature_findings_chi_bao_lech_giua_ma_nen_va_bai_nay(tmp_path):
    sol = tmp_path / "bai_2"
    _write_files(sol, {"stock.py": "def reserve_stock(inventory, sku, quantity, note=''):\n    return 1\n"})
    base = {"bai_1/stock.py": "def reserve_stock(inventory, sku, quantity):\n    return 1\n"}
    found = epc._signature_findings(sol, base, "python")
    assert len(found) == 1 and "reserve_stock" in found[0] and "mã nền" in found[0]
    same = {"bai_1/stock.py": "def reserve_stock(inventory, sku, quantity, note=''):\n    return 1\n"}
    assert epc._signature_findings(sol, same, "python") == []
    assert epc._signature_findings(sol, None, "python") == []


@needs_pytest
def test_vong_nghiem_thu_tra_loi_pham_vi_cho_model():
    llm = fake_llm_factory(payload(SOLUTION_WITH_LAMBDA), payload(SOLUTION_OK))
    pkg = build_verified_package(**COMMON, llm=llm)  # forbidden_scope = "class, lambda, decorator"
    assert pkg.issues == [] and pkg.attempts == 2
    second_user = llm.calls[1][1]
    assert "KHÔNG ĐẠT CỔNG" in second_user and "lambda" in second_user and "dap_an_mau/stock.py" in second_user


@needs_pytest
def test_vong_nghiem_thu_cho_phep_cau_truc_neu_allowed_scope_da_nhac():
    llm = fake_llm_factory(payload(SOLUTION_WITH_LAMBDA))
    pkg = build_verified_package(**{**COMMON, "allowed_scope": "def, lambda, dict"}, llm=llm)
    assert pkg.issues == [] and len(llm.calls) == 1


@needs_pytest
def test_vong_nghiem_thu_bat_lech_chu_ky_so_voi_ma_nen():
    drifted = SOLUTION_OK.replace("quantity: int) -> int:", "quantity: int, note: str = \"\") -> int:")
    base = {"bai_1/stock.py": SOLUTION_OK}
    llm = fake_llm_factory(payload(drifted), payload(SOLUTION_OK))
    pkg = build_verified_package(**COMMON, llm=llm, shared_base=base)
    assert pkg.attempts == 2 and pkg.issues == []
    assert "lệch chữ ký" in llm.calls[1][1] and "reserve_stock" in llm.calls[1][1]


@needs_pytest
def test_verify_khong_co_pham_vi_thi_hanh_vi_cu_khong_doi(tmp_path):
    write_exercise_package(make_pkg(), tmp_path, "7_nang_cao_1_giu_hang")
    assert verify_exercise_package(tmp_path, "7_nang_cao_1_giu_hang") == []


def test_shared_base_from_package_chi_lay_ma_dap_an_khong_lay_test():
    pkg = make_pkg()
    base = shared_base_from_package(pkg)
    assert list(base) == ["bai_7/stock.py"] and "def reserve_stock" in base["bai_7/stock.py"]


# ---------------------------------------------------------------- bộ bài tập: nhóm phụ thuộc, hợp đồng chung, lệch chữ ký

def _suite_llm(record: list):
    def fake(*args, **kwargs):
        system_prompt = kwargs.get("system_prompt", args[0] if args else "")
        user_prompt = kwargs.get("user_prompt", args[1] if len(args) > 1 else "")
        if "ONE JSON object" in system_prompt:
            record.append(user_prompt)
            sample = {"input": "reserve_stock({'A': 1}, 'A', 2)", "buggy_output": "-1", "expected_output": "ValueError",
                      "failing_line": "return inventory[sku]", "note": "Không kiểm tra tồn kho"}
            return json.dumps(payload(sample_case=sample), ensure_ascii=False)
        return ""
    return fake


def test_generation_groups_theo_tang_bloom():
    from agents.creators.homework_creator import generation_groups

    assert generation_groups(15) == [[1], [2, 3], [4, 5, 6], [7, 8, 9], [10, 11, 12], [13, 14, 15]]
    assert generation_groups(2) == [[1], [2]]
    assert generation_groups(1) == [[1]]
    assert generation_groups(0) == []


@needs_pytest
def test_bo_bai_tap_sinh_theo_nhom_va_ghi_hop_dong_chung(tmp_path):
    from agents.creators.homework_creator import generate_session_homework_suite

    prompts: list = []
    session_dir = tmp_path / "Session 02"
    with patch("agents.creators.homework_creator.call_llm", side_effect=_suite_llm(prompts)):
        suite = generate_session_homework_suite(
            session_id="Session 02", session_title="Hàm và kiểm tra dữ liệu", tech_stack="python/core",
            previous_lessons_text="Hàm, điều kiện, dict", forbidden_scope="class, lambda",
            allowed_scope="def, if, dict", chosen_domain="Quản lý kho", session_dir_path=session_dir,
            total_exercises=5,
        )
    assert [e["idx"] for e in suite] == [1, 2, 3, 4, 5]
    assert len(prompts) == 5  # mỗi bài đúng 1 lần gọi khi đạt ngay; hợp đồng chung và kiểm lệch không tốn thêm lần gọi
    with_base = [p for p in prompts if "=== BASE CODE" in p]
    assert len(with_base) == 4  # bài 1 là bài mở đầu, không có mã nền; bốn bài còn lại nhận mã nền
    hw = session_dir / "Bài tập"
    contract = (hw / "HOP_DONG_CHUNG.md").read_text(encoding="utf-8")
    assert "reserve_stock" in contract and "Session 02" in contract and "class" in contract
    assert (hw / "tai_lieu_giang_vien" / "dap_an_mau" / "bai_5" / "stock.py").is_file()
    folders = sorted((d.name for d in hw.iterdir() if d.is_dir() and d.name[0].isdigit()), key=lambda n: int(n.split("_")[0]))
    assert folders[0].startswith("1_co_ban_1_") and folders[4].startswith("5_co_ban_5_")
    assert any(n.startswith("16_") for n in folders)


@needs_pytest
def test_bo_bai_tap_lech_chu_ky_giua_cac_bai_duoc_doi_ten_tat_dinh(tmp_path):
    from agents.creators import homework_creator as hc

    drifted = SOLUTION_OK.replace("quantity: int) -> int:", "quantity: int, note: str = \"\") -> int:")
    calls = {"n": 0}

    def fake(*args, **kwargs):
        system_prompt = kwargs.get("system_prompt", args[0] if args else "")
        if "ONE JSON object" not in system_prompt:
            return ""
        calls["n"] += 1
        sample = {"input": "x", "buggy_output": "y", "expected_output": "z", "failing_line": "l", "note": "n"}
        # Bài mở đầu dùng chữ ký gốc, bài sau lệch; bỏ mã nền để kiểm tra bước soát lệch cuối bộ.
        solution = SOLUTION_OK if calls["n"] == 1 else drifted
        return json.dumps(payload(solution, sample_case=sample), ensure_ascii=False)

    real = hc.build_verified_package

    def no_base(*a, **k):
        return real(*a, **{**k, "shared_base": None, "max_attempts": 1})

    session_dir = tmp_path / "Session 02"
    with patch("agents.creators.homework_creator.call_llm", side_effect=fake), \
            patch("agents.creators.homework_creator.build_verified_package", side_effect=no_base):
        hc.generate_session_homework_suite(
            session_id="Session 02", session_title="Hàm", tech_stack="python/core", previous_lessons_text="Hàm",
            chosen_domain="Quản lý kho", session_dir_path=session_dir, total_exercises=2,
        )
    teacher = session_dir / "Bài tập" / "tai_lieu_giang_vien"
    review = teacher / "can_duyet_tay.md"
    assert not review.exists() or "chữ ký" not in review.read_text(encoding="utf-8")
    assert "def reserve_stock(" in (teacher / "dap_an_mau" / "bai_1" / "stock.py").read_text(encoding="utf-8")
    renamed = (teacher / "dap_an_mau" / "bai_2" / "stock.py").read_text(encoding="utf-8")
    assert "def reserve_stock_by_" in renamed and "def reserve_stock(" not in renamed


def test_suite_signature_issues_gan_vao_bai_sau_khong_gan_vao_bai_goc():
    from agents.creators.homework_creator import suite_signature_issues

    base = make_pkg(idx=1)
    later = make_pkg(idx=3)
    later.solution_files["stock.py"] = SOLUTION_OK.replace("quantity: int) -> int:", "quantity: int, note: str = \"\") -> int:")
    issues = suite_signature_issues({1: base, 3: later}, "python")
    assert list(issues) == [3] and "reserve_stock" in issues[3][0]
    assert suite_signature_issues({1: base}, "python") == {}


def test_bai_16_dung_render_criteria_va_khoi_quy_tac_cua_skill():
    from agents.creators.homework_creator import generate_inclass_synthesis_exercise, inclass_criteria

    for non_code in (False, True):
        md = inclass_criteria(non_code)
        assert "#### **1. " in md and "Tổng điểm: 100 điểm" in md and "(Bonus) — 10 điểm" in md
        assert "| Tiêu chí |" not in md  # không còn bảng 40/30/30 cứng
    seen = {}

    def fake(*args, **kwargs):
        seen["user"] = kwargs.get("user_prompt", "")
        return ""

    with patch("agents.creators.homework_creator.call_llm", side_effect=fake):
        generate_inclass_synthesis_exercise("Session 02", "Cú pháp", "Python 3.12", "Biến", allowed_scope="biến, vòng lặp")
    assert "QUY TẮC CỦA SKILL session_inclass_exercise_generator" in seen["user"]
    assert all(w in seen["user"] for w in BANNED_WORDS) and "biến, vòng lặp" in seen["user"]


def test_bai_16_mac_dinh_dat_cong_rieng(tmp_path):
    from agents.creators.homework_creator import generate_inclass_synthesis_exercise, inclass_criteria
    from core.harness.gates.exercise import check_exercise
    from core.harness.options import VerifyOptions

    with patch("agents.creators.homework_creator.call_llm", return_value=""):
        text = generate_inclass_synthesis_exercise("Session 02", "Cú pháp", "Python 3.12", "Biến")
    folder = tmp_path / "16_tong_hop_demo_giang_vien_tren_lop"
    folder.mkdir()
    (folder / "de_bai_bai_tap.md").write_text(text, encoding="utf-8")
    (folder / "tieu_chi_cham_diem_ai.md").write_text(inclass_criteria(False), encoding="utf-8")
    result = check_exercise(folder, VerifyOptions())
    assert [f.message for f in result.findings if f.severity == "error"] == []


def test_tien_to_thu_muc_dung_dang_claude():
    from agents.creators.homework_creator import LEVEL_PREFIXES

    assert LEVEL_PREFIXES[1] == "1_co_ban_1" and LEVEL_PREFIXES[6] == "6_co_ban_6"
    assert LEVEL_PREFIXES[7] == "7_nang_cao_1" and LEVEL_PREFIXES[10] == "10_phan_tich_1" and LEVEL_PREFIXES[15] == "15_sang_tao_3"
    assert not any("van_dung" in v for v in LEVEL_PREFIXES.values())


def test_de_cu_va_tieu_chi_du_phong_dat_cong():
    """Đường cũ (mọi môn không có bộ chạy test): đề dự phòng đúng 5 tiêu đề và tiêu chí đúng 100 + Bonus."""
    from agents.creators.homework_creator import _fallback_de_bai, _fallback_tieu_chi
    from core.harness.gates.exercise import _split_prose, rubric_points

    for level in ("co_ban", "chuyen_sau", "phan_tich", "sang_tao"):
        for non_code in (False, True):
            _, h3 = _split_prose(_fallback_de_bai(level, "javascript/web", "Quản lý kho", 3, is_non_code=non_code))
            assert h3 == 5, (level, non_code, h3)
            main, bonus, readable = rubric_points(_fallback_tieu_chi(level, non_code))
            assert readable and bonus and sum(main) == 100, (level, non_code, main)


# ---------------------------------------------------------------- reviewer theo bố cục Claude

def _make_hw(root: Path, count: int, with_aggregate: bool = False, with_16: bool = True) -> Path:
    hw = root / "Bài tập"
    hw.mkdir(parents=True)
    names = [f"{i}_co_ban_{i}_bai" for i in range(1, count + 1)]
    if with_16:
        names.append("16_tong_hop_demo_giang_vien_tren_lop")
    for name in names:
        sub = hw / name
        sub.mkdir()
        (sub / "de_bai_bai_tap.md").write_text("# Đề " + "x" * 300, encoding="utf-8")
        (sub / "tieu_chi_cham_diem_ai.md").write_text("# Tiêu chí " + "x" * 300, encoding="utf-8")
    if with_aggregate:
        (hw / "tieu_chi_danh_gia.md").write_text("# Tiêu chí " + "x" * 400, encoding="utf-8")
    return hw


def test_reviewer_giu_hop_dong_chung_va_tep_hop_dong_nhac_den(tmp_path):
    from agents.reviewers.homework_reviewer import cleanup_redundant_homework_assets, review_session_homework

    hw = _make_hw(tmp_path, 15)
    (hw / "HOP_DONG_CHUNG.md").write_text("# Hợp đồng\n\nDùng `quy_uoc_ten.md` và `core/code_style.py`.\n" + "x" * 300, encoding="utf-8")
    (hw / "quy_uoc_ten.md").write_text("# Quy ước " + "x" * 300, encoding="utf-8")
    (hw / "tep_la.md").write_text("x" * 400, encoding="utf-8")
    (hw / "_shared").mkdir()
    (hw / "_shared" / "node-template.txt").write_text("x" * 10, encoding="utf-8")
    res = cleanup_redundant_homework_assets(hw)
    assert (hw / "HOP_DONG_CHUNG.md").is_file() and (hw / "quy_uoc_ten.md").is_file()
    assert not (hw / "tep_la.md").exists()
    assert (hw / "_shared" / "node-template.txt").is_file()
    assert "_shared" not in res["deleted_folders"]
    review = review_session_homework(hw, auto_cleanup=True)
    assert review["status"] == "PASSED", review["errors"]
    assert review["total_folders"] == 16


def test_reviewer_tieu_chi_danh_gia_la_tuy_chon(tmp_path):
    from agents.reviewers.homework_reviewer import review_session_homework

    hw = _make_hw(tmp_path, 15, with_aggregate=False)
    review = review_session_homework(hw, auto_cleanup=True)
    assert review["status"] == "PASSED", review["errors"]
    assert any("tieu_chi_danh_gia.md" in w for w in review["warnings"])


def test_reviewer_bo_it_hon_15_bai_khong_phai_loi(tmp_path):
    from agents.reviewers.homework_reviewer import review_session_homework

    hw = _make_hw(tmp_path, 6)
    review = review_session_homework(hw, auto_cleanup=True)
    assert review["status"] == "PASSED", review["errors"]
    assert any("ít hơn 15" in w for w in review["warnings"])


def test_reviewer_thieu_so_thu_tu_giua_chung_la_loi(tmp_path):
    import shutil

    from agents.reviewers.homework_reviewer import review_session_homework

    hw = _make_hw(tmp_path, 6)
    shutil.rmtree(hw / "3_co_ban_3_bai")
    review = review_session_homework(hw, auto_cleanup=True)
    assert review["status"] == "REJECTED" and any("số 3" in e for e in review["errors"])


def test_reviewer_ep_du_so_bai_khi_duoc_yeu_cau(tmp_path):
    from agents.reviewers.homework_reviewer import review_session_homework

    hw = _make_hw(tmp_path, 6)
    review = review_session_homework(hw, auto_cleanup=True, expected_exercises=8)
    assert review["status"] == "REJECTED" and any("số 7" in e for e in review["errors"]) and any("số 8" in e for e in review["errors"])


def test_reviewer_thieu_bai_16_van_la_loi(tmp_path):
    from agents.reviewers.homework_reviewer import review_session_homework

    review = review_session_homework(_make_hw(tmp_path, 6, with_16=False), auto_cleanup=True)
    assert review["status"] == "REJECTED" and any("tổng hợp trên lớp" in e for e in review["errors"])


# ---------------------------------------------------------------- practice_validator đã bị xóa cùng đăng ký

def test_practice_validator_da_xoa_khong_con_dang_ky():
    assert importlib.util.find_spec("core.validators.practice_validator") is None
    from core.validators.master_validator import VALIDATOR_REGISTRY, _ensure_validators_imported

    _ensure_validators_imported()
    assert "PRACTICE" not in VALIDATOR_REGISTRY and "HOMEWORK" not in VALIDATOR_REGISTRY


def test_reviewer_van_bao_dinh_danh_tieng_viet_trong_de_bai(tmp_path):
    """Thay cho test cũ của practice_validator: reviewer bài tập vẫn soát chuẩn mã nguồn trong đề."""
    from agents.reviewers.homework_reviewer import review_session_homework

    hw = _make_hw(tmp_path, 3)
    bad = "# Đề\n\n```python\ndef tinh_tong(danh_sach):\n    return 0\n```\n" + "x" * 300
    (hw / "2_co_ban_2_bai" / "de_bai_bai_tap.md").write_text(bad, encoding="utf-8")
    review = review_session_homework(hw, auto_cleanup=False)
    assert review["status"] == "REJECTED" and any("tiếng Việt" in e and "tinh_tong" in e for e in review["errors"])
