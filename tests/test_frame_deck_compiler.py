"""slides.html dựng trên khung đã duyệt của skill slide_html (slides_frame.html)."""
import re

import pytest
from bs4 import BeautifulSoup

from core.renderers.lecture.frame_deck_compiler import (
    compile_outline_to_frame_html,
    parse_blocks,
    strip_group_suffix,
)

OUTLINE = """# Outline Bài Giảng: Session 01 - Tổng quan

---

### Slide 1: [cover] Tổng quan

> 🎙️ **Speaker Notes:** Mở đầu. [~1 phut]

---

### Slide 2: [agenda]

- 1. Đếm số bước
- 2. Độ phức tạp không gian

---

### Slide 3: [objectives] Mục tiêu bài học

- [Mục tiêu] 1. Đếm số bước f(n).
- [Mục tiêu] 2. Phân biệt Best Case và Worst Case.

---

### Slide 4: [comparison_2col] Vai trò — 1/2
*Chọn thuật toán tốt.*

**Tuần tự**
- Duyệt từng phần tử.
- Chậm khi n lớn.
**Nhị phân**
- Chia đôi liên tục.
- Chỉ cần khoảng 20 bước.

> 🎙️ **Speaker Notes:** So sánh. [~2 phut]

---

### Slide 5: [code_trace_table] Đếm số bước — 2/2
*Số bước tăng theo n.*

**Code Demo:** Tính tổng điểm
```python
def total_score(scores):
    total = 0
    for score in scores:
        total += score
    return total
```
| Bước | Giá trị |
|---|---|
| Khởi tạo | 0 |
| Lặp 1 | 8 |

---

### Slide 6: [interactive] Thử thách: Big-O

**Kiểu:** quick_quiz
**Câu hỏi:** Hàm f(n) = 4n^2 + 50n có Big-O là gì?
- A. O(4n^2)
- B. O(n^2)
- C. O(n)
- D. O(1)
> 🔑 **Đáp án (giảng viên):** Đáp án B. Bỏ hệ số và số hạng bậc thấp.

---

### Slide 7: [code_right_card] Không gian — 1/2
*Tại chỗ tiết kiệm RAM.*

**Code Demo:** Cộng điểm tại chỗ
```python
def add_bonus(scores, bonus):
    for i in range(len(scores)):
        scores[i] += bonus
```
**Bộ nhớ phụ trợ**
- Chỉ tính RAM cấp thêm.
- Tại chỗ tốn O(1).

---

### Slide 8: [glossary_table] Thuật ngữ cần nhớ

| Thuật ngữ | Tiếng Anh | Định nghĩa |
|---|---|---|
| Thuật toán | Algorithm | Chuỗi chỉ dẫn hữu hạn. |
| Big-O | Big-O | Cận trên tốc độ tăng. |

---

### Slide 9: [exercises] Bài tập
*Luyện tập.*

**Bài tập thực hành:**
- 1. Tìm Big-O của hàm kiểm tra số nguyên tố.
**Tài liệu tham khảo:**
- Giáo trình môn học.

---

### Slide 10: [summary_2col] Tổng kết
*Nguyên tắc chính.*

**Thời gian**
- Bỏ hệ số hằng.
- Lấy trường hợp xấu nhất.
**Không gian**
- Ưu tiên tại chỗ khi cần tiết kiệm RAM.

---

### Slide 11: [closing] Cảm ơn các bạn!
*Hẹn gặp lại ở Session 02.*
"""


@pytest.fixture
def deck(tmp_path):
    outline = tmp_path / "outline_bai_giang.md"
    outline.write_text(OUTLINE, encoding="utf-8")
    out = tmp_path / "slides.html"
    count = compile_outline_to_frame_html(outline, out, module_name="python/core")
    return count, out, BeautifulSoup(out.read_text(encoding="utf-8"), "html.parser")


def test_strip_group_suffix():
    assert strip_group_suffix("Vai trò thuật toán — 1/2") == ("Vai trò thuật toán", (1, 2))
    assert strip_group_suffix("Mục tiêu bài học") == ("Mục tiêu bài học", None)


def test_parse_blocks_tach_nhom_ma_bang_va_dap_an():
    b = parse_blocks(
        ["**Tuần tự**", "- a", "- b", "```python", "x = 1", "```", "| H |", "|---|", "| v |", "- A. một", "> 🔑 **Đáp án (giảng viên):** Đáp án A. vì sao"]
    )
    assert b["groups"] == [{"title": "Tuần tự", "items": ["a", "b"]}]
    assert b["codes"][0]["text"] == "x = 1"
    assert b["table"] == {"head": ["H"], "rows": [["v"]]}
    assert b["options"] == [("A", "một")]
    assert b["answer"].startswith("Đáp án A")


def test_deck_dung_khung_slide_dung_mau(deck):
    count, out, soup = deck
    slides = soup.select("main.deck section.slide")
    assert count == len(slides)
    assert [s["id"] for s in slides] == [f"s{k}" for k in range(1, len(slides) + 1)]
    assert "active" in slides[0]["class"] and all("active" not in s["class"] for s in slides[1:])
    html = out.read_text(encoding="utf-8")
    assert "function go(n)" in html and "{{" not in html
    assert re.search(r">1 / %d</span>" % len(slides), html)
    # mục lục nằm ở bìa, không có slide mục lục riêng
    assert [s["data-type"] for s in slides][:2] == ["cover", "objectives"]


def test_bia_nhay_toi_slide_dau_cua_tung_bai(deck):
    _, _, soup = deck
    rows = soup.select("#s1 .map-row")
    targets = [int(re.search(r"go\((\d+)\)", r["onclick"]).group(1)) for r in rows]
    slides = soup.select("main.deck section.slide")
    assert len(rows) == 2
    assert "Vai trò" in slides[targets[0]].get_text() and "Không gian" in slides[targets[1]].get_text()


def test_ma_va_bang_nam_trong_tab_de_slide_vua_khung(deck):
    _, _, soup = deck
    trace = soup.select_one('section[data-type="code_trace_table"]')
    assert [b.get_text() for b in trace.select(".pane-tabs .pick")] == ["Mã nguồn", "Chạy từng bước"]
    assert trace.select_one('[data-pane="table"].hidden') is not None
    assert "def total_score" in trace.select_one('[data-pane="code"] pre').get_text()


def test_quiz_co_dap_an_dung_va_loi_giai(deck):
    _, _, soup = deck
    quiz = soup.select_one('section[data-type="interactive"]')
    assert quiz["data-correct"] == "B" and quiz["data-explain"].startswith("Bỏ hệ số")
    assert len(quiz.select(".pick.opt")) == 4
    assert f'quizPick(\'{quiz["id"]}\'' in quiz.select(".pick.opt")[0]["onclick"]
    assert quiz.select_one(f'#{quiz["id"]}-msg') is not None


def test_ghi_chu_giang_vien_nam_trong_thuoc_tinh(deck):
    _, _, soup = deck
    assert soup.select_one("#s1")["data-notes"] == "Mở đầu."


def test_deck_qua_cong_tinh_slide_html(deck):
    from core.harness.gates.slide_html import check_slide_html
    from core.harness.options import VerifyOptions

    _, out, _ = deck
    errors = [f.message for f in check_slide_html(out, VerifyOptions()).findings if f.severity == "error"]
    assert errors == []


def test_deck_qua_cong_chay_that_neu_co_trinh_duyet(deck):
    from core.harness.gates.slide_html import check_slide_html
    from core.harness.options import VerifyOptions

    _, out, _ = deck
    result = check_slide_html(out, VerifyOptions(runtime=True))
    messages = [f.message for f in result.findings]
    if any("Playwright" in m or "Chrome" in m or "không chạy được" in m.lower() for m in messages):
        pytest.skip("không có Playwright/Chrome")
    assert [f.message for f in result.findings if f.severity == "error"] == []


def test_suy_ra_chu_cai_dap_an_khi_dong_dap_an_chi_ghi_noi_dung():
    from core.renderers.lecture.frame_deck_compiler import infer_correct_letter

    options = [("A", "T(n) = 2 + 3n"), ("B", "T(n) = 5n"), ("C", "T(n) = 3 + 2n"), ("D", "T(n) = 2 * 3^n")]
    assert infer_correct_letter("T(n) = 2 + 3n. Vì có 2 thao tác ngoài vòng lặp", options) == "A"
    assert infer_correct_letter("Phương án C đúng vì ...", options) == "C"
    assert infer_correct_letter("Không khớp phương án nào", options) == ""


def test_cong_bat_slide_cau_hoi_khong_co_dap_an_dung():
    from core.harness.gates._skill_loader import load_skill_script

    mod = load_skill_script("slide_html", "check_slides_html")
    bad = ('<section id="s6" class="slide" data-correct=""><button onclick="quizPick(\'s6\',this,\'A\')">A</button>'
           '<button onclick="quizPick(\'s6\',this,\'B\')">B</button></section>')
    assert any("data-correct" in e for e in mod.quiz_answer_errors(bad))
    assert mod.quiz_answer_errors(bad.replace('data-correct=""', 'data-correct="B"')) == []
