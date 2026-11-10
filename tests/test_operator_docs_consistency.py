"""Skill chỉ dành cho người vận hành được đánh dấu rõ; AGENTS.md có một bản chuẩn và theo skill/mã."""
import re
from pathlib import Path

from core.harness.text_rules import BANNED_PHRASES, BANNED_WORDS
from core.skills import load_pipeline_rules

ROOT = Path(__file__).resolve().parent.parent
OPERATOR_ONLY = ("effective_biz_generator", "obsidian_graph_view", "lessons_learned")


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def test_skill_van_hanh_duoc_danh_dau():
    for name in OPERATOR_ONLY:
        assert re.search(r"operator-only", read(f"goi_ky_nang_hoc_lieu/skills/{name}/SKILL.md"), re.I), name


def test_khong_ma_nao_nap_skill_chi_danh_cho_van_hanh_vao_prompt():
    for path in list(ROOT.glob("agents/**/*.py")) + list(ROOT.glob("core/**/*.py")) + list(ROOT.glob("cli/**/*.py")):
        text = path.read_text(encoding="utf-8")
        for name in OPERATOR_ONLY:
            assert f'load_skill_content("{name}")' not in text, f"{path.name} nạp {name}"
            assert f"load_skill_content('{name}')" not in text, f"{path.name} nạp {name}"


def test_effective_biz_theo_light_mode_va_khong_emoji():
    from core.harness.text_rules import find_emoji

    text = read("goi_ky_nang_hoc_lieu/skills/effective_biz_generator/SKILL.md")
    assert not find_emoji(text)
    assert "html.dark" not in text.replace("no `html.dark`", "")
    assert "BUSINESS ADMINISTRATION PROGRAM" not in text


def test_agents_md_mot_ban_chuan_va_theo_skill_va_ma():
    canonical = read(".agents/AGENTS.md")
    pointer = read("goi_ky_nang_hoc_lieu/chuan/AGENTS.md")
    # Bản trong gói là con trỏ một dòng hoặc bản chép y hệt bản chuẩn.
    is_pointer = len(pointer.strip().splitlines()) == 1 and ".agents/AGENTS.md" in pointer
    assert is_pointer or pointer.replace("\r\n", "\n") == canonical.replace("\r\n", "\n")
    assert "5 lớp cảnh" not in canonical
    assert "khung 3 phần" in canonical
    assert "nhãn `[NOTE]`" not in canonical
    assert "Cấm thẻ ngoặc vuông viết hoa" in canonical
    assert "core/harness/text_rules.py" in canonical and "core/code_style.py" in canonical
    assert "pipeline KHÔNG nạp nó vào prompt" in canonical
    # Danh sách từ cấm không còn được chép tay trong AGENTS.md.
    for word in ("bí kíp", "tất tần tật", "thần thánh", "gotcha", "anti-pattern"):
        assert word not in canonical


def test_khoi_quy_tac_video_co_mat_va_khong_chep_tay_danh_sach_tu_cam():
    skill = read("goi_ky_nang_hoc_lieu/skills/video_script_generator/SKILL.md")
    rules = load_pipeline_rules("video_script_generator")
    assert rules
    assert "{{BANNED_WORDS}}" in skill and "{{BANNED_PHRASES}}" in skill
    assert all(w in rules for w in BANNED_WORDS) and all(p in rules for p in BANNED_PHRASES)
    assert "Banned words:" not in skill
