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


# ---------- Cách viết khác của quy tắc cũ: bắt theo mẫu, trên mọi tài liệu vận hành ----------

# Tài liệu lịch sử hoặc phân tích: ghi lại hiện trạng của một thời điểm, không phải quy tắc đang áp.
# Thư mục con của docs/ (archive, specs, superpowers, reviews...) không nằm trong phạm vi quét.
HISTORICAL_DOCS = {
    "docs/PROJECT_STATE.md", "docs/SOLUTIONS_ARCHITECTURE_ANALYSIS.md", "docs/SYSTEM_OPTIMIZATION_PLAN.md",
    "docs/multi_agent_system_presentation.md", "docs/ks26/KHAC_BIET_TAI_LIEU_CHUNG.md",
}
_OPERATOR_GLOBS = (
    "*.md", ".agents/AGENTS.md", ".github/copilot-instructions.md", "docs/*.md", "docs/ks26/*.md",
    f"{_PACKAGE}/README.md", f"{_PACKAGE}/chuan/*.md", f"{_PACKAGE}/skills/lessons_learned/**/*.md",
    f"{_PACKAGE}/skills/reading_generator/reference/directive_map.md",
)
OPERATOR_DOCS = sorted({p.relative_to(ROOT).as_posix() for g in _OPERATOR_GLOBS for p in ROOT.glob(g)} - HISTORICAL_DOCS)

OLD_RULE_PATTERNS = {
    "mã được tính vào số từ": r"(?:[Ss]ố từ|[Đđ]ếm từ)[^.\n]*\((?:cả|gồm cả|tính cả|kể cả) (?:khối )?(?:mã|code)\b",
    "khung chạy ở Mục 2": (r"sandbox\W+(?:nằm |đặt )?trong\W+(?:Section|Mục) 2"
                           r"|yêu cầu bài toán\s*→\s*sandbox|trước (?:code|khối) sandbox"
                           r"|mục con \(2\.1[^.\n]*khối chạy thử"),
    "cặp so sánh ĐÚNG/SAI": r"ĐÚNG\s*/\s*SAI",
    "cấm mọi nền tối": r"Light Mode 100%[^\n]*không dùng nền tối",
    "mô phỏng có ô nhập hoặc thanh trượt": r"ô nhập hoặc thanh trượt",
}
# Lệnh và prompt để dán nằm trong khối ```; ở đó tên thư mục cũ sẽ được làm theo nguyên văn.
_RETIRED_IN_COMMANDS = r"Bài đọc[/\\]|Câu hỏi bài đọc[/\\]|Quizz lesson|Quizz session"


@pytest.mark.parametrize("rel", OPERATOR_DOCS)
def test_khong_con_quy_tac_cu_viet_cach_khac(rel):
    text = read(rel)
    for name, pattern in OLD_RULE_PATTERNS.items():
        found = re.search(pattern, text)
        assert not found, f"{name}: {found.group(0)!r}"
    for block in re.findall(r"^```[^\n]*\n(.*?)^```", text.replace("\r\n", "\n"), re.M | re.S):
        found = re.search(_RETIRED_IN_COMMANDS, block)
        assert not found, f"tên thư mục cũ trong lệnh hoặc prompt: {found.group(0)!r}"


_RUNBOOKS = ("docs/runbook_IT301_session01.md", "docs/runbook_IT301_full_course.md")


@pytest.mark.parametrize("rel", _RUNBOOKS)
def test_runbook_theo_chuan_dot_1(rel):
    text = read(rel)
    for old in ("1.500-2.000", "vượt 2.000 từ", "bài ĐỊNH HƯỚNG", "Bài đọc/reading.html"):
        assert old not in text, old
    head = "\n".join(text.splitlines()[:8])
    assert "đợt 2 và 3" in head and "bản sao" in head
