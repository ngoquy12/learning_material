"""Bộ 5 gói bài tập của session thực hành: cùng khung và cổng với bài tập về nhà, domain trung tính, lưu trữ bộ cũ."""
import importlib.util

import pytest

from agents.creators import practice_package_creator as ppc
from tests.test_exercise_package_creator import SOLUTION_WRONG, fake_llm_factory, payload

HAS_PYTEST = importlib.util.find_spec("pytest") is not None


def factory(store):
    def make(idx):
        data = payload(starter_files={"stock.py": SOLUTION_WRONG, "tests/test_stock.py": payload()["starter_files"]["tests/test_stock.py"]},
                       sample_case={"input": "SKU1, 5", "buggy_output": "-3", "expected_output": "ValueError",
                                    "failing_line": "inventory[sku] = ...", "note": "Thiếu kiểm tra tồn kho"}) if idx == 1 else payload()
        llm = fake_llm_factory(data)
        store[idx] = llm
        return llm
    return make


@pytest.mark.skipif(not HAS_PYTEST, reason="cần pytest để chạy cổng runtime")
def test_sinh_du_5_goi_theo_muc_va_ghi_dung_cay_thu_muc(tmp_path):
    store = {}
    results = ppc.generate_practice_suite(
        "Session 02", "Luyện tập kiểm tra dữ liệu", tmp_path, "python/core", "Hàm, điều kiện, dict",
        forbidden_scope="class, lambda", allowed_scope="def, if, dict", chosen_domain="NONE", llm_factory=factory(store),
    )
    folders = sorted(p.name for p in (tmp_path / "Bài tập").iterdir() if p.is_dir() and p.name[0].isdigit())
    assert [f.split("_", 1)[0] for f in folders] == ["1", "2", "3", "4", "5"]
    assert any(f.startswith("3_nang_cao_1_") for f in folders) and any(f.startswith("5_sang_tao_1_") for f in folders)
    for f in folders:
        assert (tmp_path / "Bài tập" / f / "de_bai_bai_tap.md").is_file()
        assert (tmp_path / "Bài tập" / f / "starter" / "stock.py").is_file()
    assert (tmp_path / "Bài tập" / "tai_lieu_giang_vien" / "dap_an_mau" / "bai_5" / "stock.py").is_file()
    assert all(not r["issues"] for r in results), [r["issues"] for r in results]
    prompt = store[3].calls[0][1]
    assert "Practice Exercise" in prompt and "everyday scenario" in prompt and "NONE" not in prompt
    assert "Nâng cao 1" in prompt
    assert "BASE CODE" in store[2].calls[0][1]  # bài sau nhận mã nền của bài trước


def test_bo_bai_tap_dang_cu_duoc_chuyen_ra_kho_luu_tru(tmp_path):
    old = tmp_path / "Session 02 - A" / "Bài tập" / "1_bai_cu"
    old.mkdir(parents=True)
    (old / "de_bai_thuc_hanh.md").write_text("đề cũ", encoding="utf-8")
    target = ppc.archive_legacy_exercises(tmp_path / "Session 02 - A" / "Bài tập", tmp_path / "archive")
    assert target is not None and (target / "1_bai_cu" / "de_bai_thuc_hanh.md").is_file()
    assert not (tmp_path / "Session 02 - A" / "Bài tập").exists()


def test_stack_khong_co_bo_chay_test_thi_bao_loi(tmp_path):
    with pytest.raises(ValueError):
        ppc.generate_practice_suite("Session 02", "Luyện tập", tmp_path, "javascript/react")
