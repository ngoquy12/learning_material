"""slides.html của "Bài giảng trên lớp" phải là bộ slide dựng từ outline, không phải dashboard Visualizer."""
from pathlib import Path

from bs4 import BeautifulSoup

from core.harness.text_rules import EMOJI_RE

OUTLINE = """# Outline Bài Giảng: Session 01 - Tổng quan

**Tổng số slide:** 4

---

### Slide 1: [cover] Tổng quan

> 🎙️ **Speaker Notes:** Mở đầu buổi học. [~1 phut]

---

### Slide 2: [agenda]

- 1. Đếm số bước
- 2. Ký hiệu Big-O

> 🎙️ **Speaker Notes:** Nội dung buổi học. [~1 phut]

---

### Slide 3: [comparison_2col] Best Case và Worst Case

- [Trái] Best Case: phần tử cần tìm ở vị trí đầu tiên.
- [Phải] Worst Case: phần tử cần tìm ở vị trí cuối cùng.

> 🎙️ **Speaker Notes:** So sánh hai trường hợp. [~2 phut]

---

### Slide 4: [closing] Cảm ơn các bạn đã theo dõi!
"""


def test_bo_bien_dich_outline_khong_sinh_emoji(tmp_path):
    from core.renderers.lecture.frame_deck_compiler import compile_outline_to_frame_html

    outline = tmp_path / "outline_bai_giang.md"
    outline.write_text(OUTLINE, encoding="utf-8")
    out = tmp_path / "slides.html"
    compile_outline_to_frame_html(outline, out, module_name="python/core")
    html = out.read_text(encoding="utf-8")
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style"]):
        tag.decompose()
    assert len(soup.find_all("section")) == 3  # bìa (kèm mục lục), so sánh, kết thúc
    assert EMOJI_RE.findall(soup.get_text(" ")) == []


def test_bai_giang_tren_lop_dung_outline_khi_co(tmp_path, monkeypatch):
    from agents.classroom_lecture_generator_agent import ClassroomLectureGeneratorAgent

    agent = ClassroomLectureGeneratorAgent()
    monkeypatch.setattr(agent, "generate_interactive_visualizer_html", lambda **kw: "<html><body>DASHBOARD</body></html>")
    (tmp_path / "Slide bài giảng").mkdir()
    (tmp_path / "Slide bài giảng" / "outline_bai_giang.md").write_text(OUTLINE, encoding="utf-8")

    agent.generate_lecture("Session 01", "Tổng quan", str(tmp_path), "python/core", "", lessons_data=[{"lesson_id": "Lesson 01", "lesson_title": "A", "summary_text": ""}])

    html = (tmp_path / "Bài giảng trên lớp" / "slides.html").read_text(encoding="utf-8")
    assert "DASHBOARD" not in html and html.count("<section") == 3  # bìa, so sánh, kết thúc; mục lục nằm ở bìa


def test_thieu_outline_thi_bao_loi_ro_va_khong_ghi_dashboard_thanh_slides(tmp_path, monkeypatch, capsys):
    import pytest

    from agents.classroom_lecture_generator_agent import ClassroomLectureGeneratorAgent, MissingSlideOutlineError

    agent = ClassroomLectureGeneratorAgent()
    monkeypatch.setattr(agent, "generate_interactive_visualizer_html", lambda **kw: "<html><body>DASHBOARD</body></html>")

    with pytest.raises(MissingSlideOutlineError, match="KHÔNG phải bộ slide"):
        agent.generate_lecture("Session 01", "Tổng quan", str(tmp_path), "python/core", "", lessons_data=[{"lesson_id": "Lesson 01", "lesson_title": "A", "summary_text": ""}])

    assert "KHÔNG phải bộ slide" in capsys.readouterr().out
    assert not (tmp_path / "Bài giảng trên lớp" / "slides.html").exists()
    assert "DASHBOARD" in (tmp_path / "Visualizer" / "index.html").read_text(encoding="utf-8")


def test_slides_html_vua_dung_xong_duoc_cong_slide_html_kiem_va_ghi_bao_cao(tmp_path, monkeypatch):
    from agents.classroom_lecture_generator_agent import ClassroomLectureGeneratorAgent
    from core.harness.options import VerifyOptions

    agent = ClassroomLectureGeneratorAgent()
    monkeypatch.setattr(agent, "generate_interactive_visualizer_html", lambda **kw: "<html><body>DASHBOARD</body></html>")
    seen = {}
    from core.harness.gates import slide_html as gate

    real = gate.check_slide_html

    def spy(path, opts: VerifyOptions):
        seen["opts"] = opts
        return real(path, VerifyOptions(runtime=False))  # không mở trình duyệt trong test

    monkeypatch.setattr(gate, "check_slide_html", spy)
    (tmp_path / "Slide bài giảng").mkdir()
    (tmp_path / "Slide bài giảng" / "outline_bai_giang.md").write_text(OUTLINE, encoding="utf-8")

    agent.generate_lecture("Session 01", "Tổng quan", str(tmp_path), "python/core", "", lessons_data=[{"lesson_id": "Lesson 01", "lesson_title": "A", "summary_text": ""}])

    assert agent.last_slides_gate is not None and agent.last_slides_gate.kind == "slide_html"
    report = tmp_path / "Bài giảng trên lớp" / "slide_html_report.md"
    assert report.exists() and "slide_html" in report.read_text(encoding="utf-8")
    assert (tmp_path / "Bài giảng trên lớp" / "slide_html_report.json").exists()
    import importlib.util
    assert seen["opts"].runtime is (importlib.util.find_spec("playwright") is not None)


def test_workflow_sinh_slide_bai_giang_truoc_bai_giang_tren_lop():
    """Outline do bước Slide bài giảng tạo ra là đầu vào của slides.html, nên bước đó phải chạy trước."""
    source = (Path(__file__).resolve().parent.parent / "cli" / "commands" / "workflow_cmd.py").read_text(encoding="utf-8")
    first_branch = source.split("# Session with no sub-lessons")[0]
    slide = first_branch.index("generate_session_slide_deck,")
    lecture = first_branch.index("classroom_lecture_generator_agent.generate_lecture,")
    assert slide < lecture


def test_slides_bien_dich_qua_cong_slide_html_tinh(tmp_path):
    from core.harness.gates.slide_html import check_slide_html
    from core.harness.options import VerifyOptions
    from core.renderers.lecture.frame_deck_compiler import compile_outline_to_frame_html

    outline = tmp_path / "outline_bai_giang.md"
    outline.write_text(OUTLINE, encoding="utf-8")
    out = tmp_path / "slides.html"
    compile_outline_to_frame_html(outline, out, module_name="python/core")
    result = check_slide_html(out, VerifyOptions())
    assert [f.message for f in result.findings if f.severity == "error"] == []
