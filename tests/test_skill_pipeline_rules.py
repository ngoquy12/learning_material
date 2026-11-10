"""Cơ chế một nguồn chuẩn: khối PIPELINE-RULES trong SKILL.md được nạp vào prompt; danh sách từ cấm chỉ có một bản."""
import re
from pathlib import Path

import pytest

from core import prompts as prompts_module
from core.harness.text_rules import BANNED_PHRASES, BANNED_WORDS
from core.skills import (
    RULES_BEGIN,
    RULES_END,
    load_pipeline_rules,
    with_pipeline_rules,
)

SKILLS = Path(__file__).resolve().parent.parent / "goi_ky_nang_hoc_lieu" / "skills"


def write_skill(root: Path, name: str, body: str) -> None:
    (root / name).mkdir(parents=True)
    (root / name / "SKILL.md").write_text(body, encoding="utf-8")


def test_nap_dung_khoi_quy_tac(tmp_path):
    write_skill(tmp_path, "demo", f"---\nname: demo\n---\n# Demo\n\nQuy trình cho người.\n\n{RULES_BEGIN}\n- Quy tắc 1\n- Quy tắc 2\n{RULES_END}\n\nPhần sau.\n")
    rules = load_pipeline_rules("demo", skills_dir=tmp_path)
    assert rules == "- Quy tắc 1\n- Quy tắc 2"
    assert "Quy trình cho người" not in rules and "Phần sau" not in rules


def test_thieu_khoi_hoac_thieu_skill_tra_chuoi_rong(tmp_path):
    write_skill(tmp_path, "khong_khoi", "# Không có khối\n")
    assert load_pipeline_rules("khong_khoi", skills_dir=tmp_path) == ""
    assert load_pipeline_rules("khong_ton_tai", skills_dir=tmp_path) == ""


def test_khoi_hong_thieu_dau_end_bi_bo_qua(tmp_path):
    write_skill(tmp_path, "hong", f"# X\n{RULES_BEGIN}\n- a\n")
    assert load_pipeline_rules("hong", skills_dir=tmp_path) == ""


def test_placeholder_danh_sach_tu_cam_duoc_thay_bang_danh_sach_chung(tmp_path):
    write_skill(tmp_path, "tu", f"{RULES_BEGIN}\nTừ cấm: {{{{BANNED_WORDS}}}}\n{RULES_END}\n")
    rules = load_pipeline_rules("tu", skills_dir=tmp_path)
    assert "{{" not in rules
    assert all(w in rules for w in BANNED_WORDS)


def test_with_pipeline_rules_gan_vao_cuoi_prompt(tmp_path):
    write_skill(tmp_path, "demo", f"{RULES_BEGIN}\n- Tối đa 3 ý\n{RULES_END}\n")
    out = with_pipeline_rules("PROMPT", "demo", skills_dir=tmp_path)
    assert out.startswith("PROMPT") and "QUY TẮC CỦA SKILL demo" in out and "- Tối đa 3 ý" in out
    assert with_pipeline_rules("PROMPT", "khong_ton_tai", skills_dir=tmp_path) == "PROMPT"


def test_render_prompt_gan_khoi_quy_tac_theo_anh_xa(monkeypatch):
    monkeypatch.setattr(prompts_module, "load_pipeline_rules", lambda name, **kw: f"- quy tắc của {name}")
    out = prompts_module.render_prompt("quiz_creator.j2", {"tech_stack": "python/core"})
    assert "- quy tắc của quiz_generator" in out
    other = prompts_module.render_prompt("pm_reviewer.j2", {"tech_stack": "python/core"})
    assert "quy tắc của" not in other


def test_danh_sach_tu_cam_chung_gom_du_ban_nghiem_nhat():
    for w in ("nhé", "thực chiến", "làm chủ", "hành trình", "chinh phục", "giải mã", "bẫy lỗi", "gotcha", "anti-pattern"):
        assert w in BANNED_WORDS


def test_skill_neu_danh_sach_tu_cam_thi_phai_bang_danh_sach_chung():
    """Chống lệch: dòng `Banned words:` trong SKILL.md (nếu có) phải trùng đúng danh sách mã."""
    for skill in sorted(SKILLS.glob("*/SKILL.md")):
        text = skill.read_text(encoding="utf-8")
        m = re.search(r"Banned words:\s*([^\n]+?)\.\s", text + " ")
        if not m or "{{" in m.group(1):
            continue
        listed = {w.strip().lower() for w in m.group(1).split(",") if w.strip()}
        missing = set(BANNED_WORDS) - listed
        extra = listed - set(BANNED_WORDS)
        assert not missing and not extra, f"{skill.parent.name}: thiếu {sorted(missing)}, thừa {sorted(extra)}"
        fluff = re.search(r'Banned fluff:\s*([^\n]+?)\.\s', text + " ")
        if fluff:
            phrases = {p.strip().strip('"').lower() for p in fluff.group(1).split('",') if p.strip()}
            assert phrases == set(BANNED_PHRASES), f"{skill.parent.name}: cụm sáo rỗng lệch {phrases ^ set(BANNED_PHRASES)}"


def test_moi_skill_duoc_anh_xa_deu_co_khoi_quy_tac():
    for skill in sorted(set(prompts_module.SKILL_RULES_FOR_PROMPT.values())):
        assert load_pipeline_rules(skill), f"goi_ky_nang_hoc_lieu/skills/{skill}/SKILL.md chưa có khối {RULES_BEGIN}"


def test_bang_prompt_chi_chua_tep_prompt_con_ton_tai():
    """Dòng chết trong CODE_PRODUCING_PROMPTS / SKILL_RULES_FOR_PROMPT (prompt đã xóa) không được quay lại."""
    prompt_dir = Path(prompts_module.TEMPLATES_PROMPT_DIR)
    for name in sorted(set(prompts_module.CODE_PRODUCING_PROMPTS) | set(prompts_module.SKILL_RULES_FOR_PROMPT)):
        assert (prompt_dir / name).is_file(), f"{name} có trong bảng của core/prompts.py nhưng không còn tệp"
