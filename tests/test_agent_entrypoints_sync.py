"""AGENTS.md, CLAUDE.md, GEMINI.md, Copilot, Cursor và .claude/skills sinh từ nguồn: lệch thì test đỏ
(chạy `python scripts/sync_agent_entrypoints.py` để đồng bộ)."""
from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location("sync_agent_entrypoints", ROOT / "scripts" / "sync_agent_entrypoints.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_entrypoints_match_sources():
    problems = _load().find_differences()
    assert not problems, "Chạy `python scripts/sync_agent_entrypoints.py`:\n" + "\n".join(problems[:20])


def test_every_skill_is_listed_and_wrapped():
    mod = _load()
    names = [n for n, _ in mod.skills()]
    agents = mod.render_agents()
    for n in names:
        assert f"`goi_ky_nang_hoc_lieu/skills/{n}/SKILL.md`" in agents
        assert (ROOT / ".claude" / "skills" / mod.wrapper_name(n) / "SKILL.md").is_file()


def test_sync_detects_and_repairs_drift(tmp_path, monkeypatch):
    mod = _load()
    (tmp_path / ".agents").mkdir()
    (tmp_path / ".agents" / "AGENTS.md").write_text("# Quy tắc\n", encoding="utf-8")
    sk = tmp_path / "goi_ky_nang_hoc_lieu" / "skills"
    for n, d in (("a", "Mô tả A"), ("b", "Mô tả B | có gạch")):
        (sk / n).mkdir(parents=True)
        (sk / n / "SKILL.md").write_text(f"---\nname: {n}\ndescription: {d}\n---\n\nThân\n", encoding="utf-8")
    monkeypatch.setattr(mod, "ROOT", tmp_path)
    monkeypatch.setattr(mod, "RULES", tmp_path / ".agents" / "AGENTS.md")
    monkeypatch.setattr(mod, "SKILLS", sk)
    monkeypatch.setattr(mod, "CLAUDE_SKILLS", tmp_path / ".claude" / "skills")

    assert mod.main(["--check"]) == 1
    assert mod.main([]) == 0
    assert mod.find_differences() == []
    text = (tmp_path / "AGENTS.md").read_text(encoding="utf-8")
    assert "`goi_ky_nang_hoc_lieu/skills/a/SKILL.md`" in text and "Mô tả B / có gạch" in text and "# Quy tắc" in text
    assert "@AGENTS.md" in (tmp_path / "CLAUDE.md").read_text(encoding="utf-8")
    assert "alwaysApply: true" in (tmp_path / ".cursor" / "rules" / "hoc-lieu-rikkei.mdc").read_text(encoding="utf-8")

    # Xóa skill b: wrapper thừa phải bị phát hiện rồi dọn; wrapper người dùng tự viết thì không đụng.
    (sk / "b" / "SKILL.md").unlink()
    (sk / "b").rmdir()
    own = tmp_path / ".claude" / "skills" / "rieng" / "SKILL.md"
    own.parent.mkdir(parents=True)
    own.write_text("---\nname: rieng\ndescription: tự viết\n---\n", encoding="utf-8")
    assert any("thừa" in p and "/b/" in p for p in mod.find_differences())
    assert mod.main([]) == 0
    assert not (tmp_path / ".claude" / "skills" / "b").exists()
    assert own.is_file()
    assert mod.main(["--check"]) == 0
