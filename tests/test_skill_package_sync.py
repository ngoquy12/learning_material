"""Gói goi_ky_nang_hoc_lieu/ là bản sao: lệch nguồn thì test đỏ (chạy scripts/sync_skill_package.py để đồng bộ)."""
from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location("sync_skill_package", ROOT / "scripts" / "sync_skill_package.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_package_matches_sources():
    problems = _load().find_differences()
    assert not problems, "Chạy `python scripts/sync_skill_package.py`:\n" + "\n".join(problems[:20])


def test_sync_detects_and_repairs_drift(tmp_path, monkeypatch):
    """Dựng cây giả: sửa một tệp, thêm tệp thừa, xóa tệp nguồn; kiểm tra phát hiện và sửa."""
    mod = _load()
    root = tmp_path
    (root / "skills" / "a").mkdir(parents=True)
    (root / "skills" / "a" / "SKILL.md").write_text("moi", encoding="utf-8")
    (root / ".agents").mkdir()
    (root / ".agents" / "AGENTS.md").write_text("chuan", encoding="utf-8")
    pkg = root / "goi_ky_nang_hoc_lieu"
    (pkg / "skills" / "a").mkdir(parents=True)
    (pkg / "skills" / "a" / "SKILL.md").write_text("cu", encoding="utf-8")
    (pkg / "skills" / "bi_xoa").mkdir()
    (pkg / "skills" / "bi_xoa" / "SKILL.md").write_text("thua", encoding="utf-8")
    monkeypatch.setattr(mod, "ROOT", root)
    monkeypatch.setattr(mod, "PACKAGE", pkg)
    monkeypatch.setattr(mod, "SKILLS_SRC", root / "skills")
    monkeypatch.setattr(mod, "SKILLS_DST", pkg / "skills")
    monkeypatch.setattr(mod, "FILE_PAIRS", ((root / ".agents" / "AGENTS.md", pkg / "chuan" / "AGENTS.md"),))
    monkeypatch.setattr(mod, "OBSOLETE", ())

    problems = mod.find_differences()
    assert any("lệch nguồn" in p for p in problems)
    assert any("gói thiếu" in p and "AGENTS.md" in p for p in problems)
    assert any("gói thừa" in p and "bi_xoa" in p for p in problems)
    assert mod.main(["--check"]) == 1

    assert mod.main([]) == 0
    assert mod.find_differences() == []
    assert (pkg / "skills" / "a" / "SKILL.md").read_text(encoding="utf-8") == "moi"
    assert (pkg / "chuan" / "AGENTS.md").read_text(encoding="utf-8") == "chuan"
    assert not (pkg / "skills" / "bi_xoa").exists()
    assert mod.main(["--check"]) == 0


def test_crlf_difference_is_not_drift(tmp_path):
    mod = _load()
    a, b = tmp_path / "a.md", tmp_path / "b.md"
    a.write_bytes(b"x\ny\n")
    b.write_bytes(b"x\r\ny\r\n")
    assert mod._same(a, b)


def test_package_has_no_obsolete_slide_template():
    assert not (ROOT / "goi_ky_nang_hoc_lieu" / "mau" / "slide_template.html").exists()
