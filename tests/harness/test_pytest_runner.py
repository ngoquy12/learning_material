"""Bộ chạy pytest cho bài tập Python (hermetic: dự án nhỏ dựng dưới tmp_path)."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from core.harness.gates.exercise import select_runner
from core.harness.runners import RunnerError
from core.harness.runners import pytest_runner

pytestmark = pytest.mark.skipif(importlib.util.find_spec("pytest") is None,
                                reason="Môi trường không có pytest để chạy bộ chạy Python")


def project(tmp_path: Path, tests: str, module: str = "def add(a, b):\n    return a + b\n") -> Path:
    proj = tmp_path / "proj"
    (proj / "tests").mkdir(parents=True)
    (proj / "calc.py").write_text(module, encoding="utf-8")
    (proj / "tests" / "test_calc.py").write_text(tests, encoding="utf-8")
    return proj


def test_all_pass(tmp_path):
    proj = project(tmp_path, "from calc import add\n\n\ndef test_a():\n    assert add(1, 2) == 3\n\n\n"
                             "def test_b():\n    assert add(0, 0) == 0\n")
    r = pytest_runner.run_pytest(proj)
    assert (r["passed"], r["failed"], r["total"]) == (2, 0, 2)
    assert r["ok"] is True and r["failed_tests"] == [] and r["suite_errors"] == []
    # không ghi gì vào dự án gốc
    assert not (proj / "result.xml").exists()
    assert not list(proj.rglob("__pycache__")) and not (proj / ".pytest_cache").exists()


def test_some_fail(tmp_path):
    proj = project(tmp_path, "from calc import add\n\n\ndef test_ok():\n    assert add(1, 2) == 3\n\n\n"
                             "def test_bad():\n    assert add(1, 2) == 4\n")
    r = pytest_runner.run_pytest(proj)
    assert (r["passed"], r["failed"], r["total"]) == (1, 1, 2)
    assert r["ok"] is False
    assert any("test_bad" in name for name in r["failed_tests"])


def test_import_error_is_suite_error(tmp_path):
    proj = project(tmp_path, "from khong_co_mo_dun import x\n\n\ndef test_a():\n    assert x\n")
    r = pytest_runner.run_pytest(proj)
    assert r["total"] == 0 and r["passed"] == 0
    assert r["failed_tests"] == []
    assert r["suite_errors"] and "test_calc" in r["suite_errors"][0]
    assert r["ok"] is False


def test_skipped_not_counted_as_passed(tmp_path):
    proj = project(tmp_path, "import pytest\n\n\ndef test_a():\n    assert True\n\n\n"
                             "@pytest.mark.skip(reason='x')\ndef test_s():\n    assert False\n")
    r = pytest_runner.run_pytest(proj)
    assert r["passed"] == 1 and r["failed"] == 0 and r["total"] == 2
    assert r["ok"] is False


def test_timeout_raises_runner_error(tmp_path, monkeypatch):
    proj = project(tmp_path, "import time\n\n\ndef test_slow():\n    time.sleep(30)\n")
    monkeypatch.setattr(pytest_runner, "PYTEST_TIMEOUT_S", 2)
    with pytest.raises(RunnerError):
        pytest_runner.run_pytest(proj)


def test_ignores_cache_dirs_when_copying(tmp_path):
    proj = project(tmp_path, "def test_a():\n    assert True\n")
    (proj / "__pycache__").mkdir()
    (proj / "__pycache__" / "junk.pyc").write_bytes(b"x")
    assert pytest_runner.run_pytest(proj)["passed"] == 1


def test_select_runner_python(tmp_path):
    assert select_runner(project(tmp_path, "def test_a():\n    pass\n")) == "pytest"


def test_select_runner_top_level_test_file(tmp_path):
    proj = tmp_path / "p"
    proj.mkdir()
    (proj / "test_top.py").write_text("def test_a():\n    pass\n", encoding="utf-8")
    assert select_runner(proj) == "pytest"


def test_select_runner_precedence(tmp_path):
    proj = project(tmp_path, "def test_a():\n    pass\n")
    (proj / "tests.html").write_text("<html></html>", encoding="utf-8")
    (proj / "harness.js").write_text("//", encoding="utf-8")
    assert select_runner(proj) == "browser"
    (proj / "package.json").write_text('{"devDependencies": {"vitest": "1"}}', encoding="utf-8")
    assert select_runner(proj) == "vitest"


def test_select_runner_none(tmp_path):
    proj = tmp_path / "p"
    proj.mkdir()
    (proj / "main.py").write_text("x = 1\n", encoding="utf-8")
    assert select_runner(proj) is None
