"""Skill chỉ dành cho người vận hành được đánh dấu rõ; AGENTS.md có một bản chuẩn và theo skill/mã."""
import re
from pathlib import Path

import pytest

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


# ---------- Tài liệu vận hành nêu chuẩn KS26 cho mọi môn ----------

_PACKAGE = "goi_ky_nang_hoc_lieu"
STAGE_1_DOCS = (
    "docs/ks26/KS26_AI_FIRST.md", ".agents/AGENTS.md", f"{_PACKAGE}/chuan/AGENTS.md", "AGENTS.md", "CLAUDE.md",
    "docs/quy_chuan_chi_tiet.md", f"{_PACKAGE}/chuan/quy_chuan_chi_tiet.md",
    "docs/TIEU_CHUAN_BAI_DOC.md", f"{_PACKAGE}/chuan/TIEU_CHUAN_BAI_DOC.md",
    "docs/HUONG_DAN_SU_DUNG.md", f"{_PACKAGE}/chuan/HUONG_DAN_SU_DUNG.md",
    "README.md", "docs/architecture.md", "docs/harness.md", "docs/QUY_CHUAN_HOC_LIEU.md", f"{_PACKAGE}/README.md",
    f"{_PACKAGE}/skills/reading_generator/reference/directive_map.md",
    f"{_PACKAGE}/skills/lessons_learned/common.md",
)


@pytest.mark.parametrize("rel", STAGE_1_DOCS)
def test_tai_lieu_khong_con_chuan_cu(rel):
    text = read(rel)
    for old in ("1.500-2.000", "1.500 đến 2.000", "1,500-2,000", "240/720/520/280/240", "đúng 3 câu self-test",
                "Đúng 3 câu trắc nghiệm", "+ 3 câu tự kiểm tra", "Khi đặc tả môn ghi", "Quizz_Dau_Gio",
                "Quizz_Cuoi_Gio", "quizz_dau_gio", "quizz_cuoi_gio", "Excel 13 cột", "xlsx 13 cột",
                "Môn thuộc chương trình KS26 áp thêm", "Lesson>/Bài đọc/", "Lesson NN/Bài đọc/", "Bai doc/reading",
                "Cau hoi bai doc/reading", "trên 2.000 từ"):
        assert old not in text, old


def test_chuan_ks26_ap_cho_moi_mon():
    text = read("docs/ks26/KS26_AI_FIRST.md")
    assert "Áp dụng cho mọi môn" in text
    assert "Áp dụng khi đặc tả môn ghi" not in text and "giữ nguyên skill gốc" not in text


@pytest.mark.parametrize("rel", (".agents/AGENTS.md", "AGENTS.md"))
def test_agents_md_neu_chuan_dot_1(rel):
    text = read(rel)
    for required in ("1.000–1.300 từ", "scripts/migrate_course_to_ks26.py", "--apply", "--undo", "reading/",
                     "reading_questions/", "lesson_quiz/", "entrance_quiz/", "exit_quiz/", "#171719",
                     "Loại buổi ghi trong PM quyết định", "Học cùng AI", "đợt 2 và 3"):
        assert required in text, required


def test_tieu_chuan_bai_doc_neu_dang_loi_moi():
    for rel in ("docs/TIEU_CHUAN_BAI_DOC.md", f"{_PACKAGE}/chuan/TIEU_CHUAN_BAI_DOC.md"):
        text = read(rel)
        assert all(label in text for label in ("Tình huống:", "Chạy thử:", "Vì sao:", "Cách sửa:")), rel
