"""core/harness/mutation.py: bộ test yếu bị phát hiện bằng bản cài sai, bộ test mạnh thì đạt."""
import importlib.util

import pytest

from core.harness.mutation import generate_mutants, mutation_findings

HAS_PYTEST = importlib.util.find_spec("pytest") is not None

CODE = '''def clamp_score(score: int, low: int, high: int) -> int:
    """Kẹp điểm vào đoạn [low, high]."""
    if score < low:
        return low
    if score > high:
        return high
    return score


def total_above(scores: list, limit: int) -> int:
    """Tổng các điểm lớn hơn hoặc bằng limit."""
    total = 0
    for s in scores:
        if s >= limit and s != 0:
            total += s
    return total
'''

WEAK = '''from grade import clamp_score, total_above


def test_types():
    assert isinstance(clamp_score(5, 0, 10), int)
    assert isinstance(total_above([1, 2], 1), int)
'''

STRONG = '''from grade import clamp_score, total_above


def test_clamp_inside_and_edges():
    assert clamp_score(5, 0, 10) == 5
    assert clamp_score(0, 0, 10) == 0
    assert clamp_score(10, 0, 10) == 10
    assert clamp_score(-1, 0, 10) == 0
    assert clamp_score(11, 0, 10) == 10


def test_total_above_edges():
    assert total_above([1, 2, 3], 2) == 5
    assert total_above([2, 2], 2) == 4
    assert total_above([0, 5], 0) == 5
    assert total_above([], 1) == 0
    assert total_above([1], 2) == 0
    assert total_above([1, 3], 1) == 4
'''


def project(tmp_path, tests):
    (tmp_path / "grade.py").write_text(CODE, encoding="utf-8")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_grade.py").write_text(tests, encoding="utf-8")
    return tmp_path


def test_sinh_ban_cai_sai_khong_dung_vao_tep_test(tmp_path):
    mutants = generate_mutants(project(tmp_path, STRONG), max_mutants=6)
    assert 3 <= len(mutants) <= 6
    assert all(m.file == "grade.py" for m in mutants)
    assert len({m.source for m in mutants}) == len(mutants)


@pytest.mark.skipif(not HAS_PYTEST, reason="cần pytest")
def test_bo_test_yeu_bi_bao_bo_test_manh_thi_dat(tmp_path):
    weak_errors, weak = mutation_findings(project(tmp_path / "w", WEAK) if (tmp_path / "w").mkdir() is None else None)
    assert weak_errors and weak["killed"] < weak["total"] and "bản cài sai" in weak_errors[0]
    strong_errors, strong = mutation_findings(project(tmp_path / "s", STRONG) if (tmp_path / "s").mkdir() is None else None)
    assert strong_errors == [], strong
