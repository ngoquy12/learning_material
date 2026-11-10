"""Kho lessons_learned tách theo công nghệ: bộ nạp trả phần chung + đúng mục khớp tech_stack."""
import importlib
import re
from pathlib import Path

from core.code_style import indent_width
from core.harness.text_rules import find_banned_words, find_bracket_tags, find_emoji
from core.lessons_learned_loader import load_lessons_learned, matched_sections, tech_tokens

ROOT = Path(__file__).resolve().parent.parent
LL = ROOT / "goi_ky_nang_hoc_lieu" / "skills" / "lessons_learned"


def test_tach_tu_nguyen_ven():
    assert {"javascript", "es6", "es6+"} <= tech_tokens("JavaScript (ES6+)")
    assert "nodejs" in tech_tokens("Node.js/Express")
    assert "c" in tech_tokens("C11 (GCC)") or "c11" in tech_tokens("C11 (GCC)")


def test_chi_nap_muc_khop_cong_nghe():
    assert matched_sections("python/core") == ["python"]
    assert matched_sections("python/fastapi") == ["python", "web_backend"]
    assert matched_sections("ReactJS") == ["react"]
    assert matched_sections("javascript/react") == ["javascript", "react"]
    assert matched_sections("nodejs/express/mysql") == ["nodejs"]
    assert matched_sections("git") == ["git"]


def test_c_khong_khop_javascript():
    assert matched_sections("javascript") == ["javascript"]
    assert "c" not in matched_sections("javascript")


def test_mon_khong_co_muc_rieng_chi_nhan_phan_chung():
    text = load_lessons_learned("agile/scrum")
    assert "Quy tắc chung cho mọi môn" in text
    assert "Quy tắc riêng" not in text
    assert load_lessons_learned("") == load_lessons_learned("agile/scrum")


def test_khong_ro_ri_quy_tac_cong_nghe_khac():
    python_text = load_lessons_learned("python/core")
    assert "def f(lst=[])" in python_text
    assert "React 18.3.1" not in python_text and "Express 4.21.2" not in python_text
    react_text = load_lessons_learned("ReactJS")
    assert "React 18.3.1" in react_text and "def f(lst=[])" not in react_text and "decimalNumbers" not in react_text


def test_khong_con_noi_dung_loi_thoi_hoac_tu_cam():
    everything = "\n".join(p.read_text(encoding="utf-8") for p in sorted(LL.rglob("*.md")))
    assert "Blueprint JSON" not in everything
    assert "Quy tắc bổ sung tự động" not in everything
    assert "```" + "mark" + "map" not in everything  # ghép chuỗi để chính tệp test không chứa từ khóa đã gỡ
    assert not find_emoji(everything)
    assert not find_bracket_tags(everything.replace("`[NOTE]`", ""))
    # Chỉ được nhắc từ cấm khi đang chỉ ra rằng chúng bị cấm; nội dung kho không dùng chúng làm lời văn.
    assert not find_banned_words(re.sub(r"`[^`]*`", "", everything))


def test_khong_hardcode_ma_boi_canh_nghiep_vu():
    assert not re.search(r"COFFEE_POS|GRAB_RIDE|HOTEL_BOOKING|SHOPEE_FOOD|EVENT_TICKETING", (LL / "common.md").read_text(encoding="utf-8"))


def test_thut_le_khop_code_style():
    js = (LL / "tech" / "javascript.md").read_text(encoding="utf-8")
    assert indent_width("javascript") == 2 and "2 khoảng trắng" in js
    py = (LL / "tech" / "python.md").read_text(encoding="utf-8")
    assert indent_width("python") == 4 and "4 khoảng trắng" in py
    assert indent_width("c") == 4 and "4 khoảng trắng" in (LL / "tech" / "c.md").read_text(encoding="utf-8")


def test_skill_cua_nhom_khong_day_4_khoang_trang_cho_javascript():
    for name in ("video_script_generator", "lessons_learned", "image_prompt_standard", "effective_biz_generator", "obsidian_graph_view"):
        for path in (ROOT / "goi_ky_nang_hoc_lieu" / "skills" / name).rglob("*.md"):
            for line in path.read_text(encoding="utf-8").splitlines():
                low = line.lower()
                if re.search(r"4 (spaces|khoảng trắng)", low) and re.search(r"javascript|typescript|\bjs\b|html|css", low):
                    if "không ghi" in low:
                        continue
                    raise AssertionError(f"{path.name}: {line}")


def test_loader_nhan_thu_muc_tuy_chon(tmp_path):
    (tmp_path / "tech").mkdir()
    (tmp_path / "common.md").write_text("## Chung\n\n- a\n", encoding="utf-8")
    (tmp_path / "tech" / "x.md").write_text("---\ntitle: X\nmatch: foo, bar\n---\n\n- rule x\n", encoding="utf-8")
    assert "rule x" in load_lessons_learned("Foo/1", skills_dir=tmp_path)
    assert "rule x" not in load_lessons_learned("baz", skills_dir=tmp_path)
    assert load_lessons_learned("foo", skills_dir=tmp_path / "missing") == ""


def test_skill_md_danh_dau_chi_cho_nguoi_van_hanh():
    text = (LL / "SKILL.md").read_text(encoding="utf-8")
    assert "Operator-only" in text and "KHÔNG được nạp nguyên văn vào prompt" in text


# ---------- common_utils và KMA ----------

def test_prompt_tao_noi_dung_dung_loader_va_khong_con_nhanh_nap_nguyen_skill(monkeypatch):
    from agents.creators import common_utils
    kma = importlib.import_module("agents.knowledge_memory_agent")

    def failing(**kw):
        raise RuntimeError("sqlite hỏng")

    monkeypatch.setattr(kma, "get_relevant_memories_for_creator", failing)
    text = common_utils.build_lessons_learned_prompt("python/core")
    assert "def f(lst=[])" in text and "React 18.3.1" not in text
    source = (ROOT / "agents" / "creators" / "common_utils.py").read_text(encoding="utf-8")
    assert 'load_skill_content("lessons_learned")' not in source


def test_prompt_tao_noi_dung_noi_them_quy_tac_hoc_duoc(monkeypatch):
    from agents.creators import common_utils
    kma = importlib.import_module("agents.knowledge_memory_agent")

    monkeypatch.setattr(kma, "get_relevant_memories_for_creator", lambda **kw: "QUY-TAC-HOC-DUOC")
    text = common_utils.build_lessons_learned_prompt("ReactJS")
    assert "React 18.3.1" in text and text.rstrip().endswith("QUY-TAC-HOC-DUOC")


def test_kma_khong_chen_emoji_va_khong_con_ham_chua_tu_cam():
    kma = importlib.import_module("agents.knowledge_memory_agent")

    text = kma.format_memories_for_prompt([
        {"severity": "CRITICAL", "error_category": "syntax_error", "rule_text": "Đóng thẻ.", "example_bad": "x", "example_good": "y"},
        {"severity": "MAJOR", "error_category": "layout", "rule_text": "Bọc bảng."},
    ])
    assert "Đóng thẻ." in text and "Bọc bảng." in text
    assert not find_emoji(text) and not find_bracket_tags(text) and not find_banned_words(text)
    assert not hasattr(kma, "extract_anti_patterns")
