"""Một công thức đo độ dài và thời lượng bài đọc, dùng chung cho script, bộ kiểm và cổng (KS26)."""
from __future__ import annotations

import importlib.util
import json
from dataclasses import astuple
from pathlib import Path

import pytest

from core import reading_budget as rb
from core.reading_budget import ReadingMeasure, budget_findings, measure_html, measure_markdown
from core.session_types import first_theory_lesson

SKILL = Path(__file__).resolve().parent.parent / "goi_ky_nang_hoc_lieu" / "skills" / "reading_generator"


def _script(name: str):
    spec = importlib.util.spec_from_file_location(f"skill_{name}", SKILL / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _words(n: int) -> str:
    return " ".join(["dữ"] * n)


MD_SMALL = _words(300) + "\n\n<!-- sandbox -->\n```python\n" + "x = 1\n\n" * 20 + "```\n"


def test_constants():
    assert rb.READING_WORD_BUDGET == (1000, 1300)
    assert (rb.READING_WORD_MIN, rb.READING_WORD_MAX) == (1000, 1300)
    assert (rb.READING_WORD_CAP, rb.READING_WORD_CAP_FIRST, rb.READING_WORD_FLOOR) == (1400, 1700, 600)
    assert (rb.READING_TARGET_MINUTES, rb.READING_MINUTES_FIRST) == (15, 16)
    assert (rb.MAX_SANDBOXES, rb.SELF_TEST_COUNT, rb.LEARN_WITH_AI_MAX_WORDS) == (3, 2, 80)
    assert rb.SECTION_WORD_SHARES == (0.11, 0.34, 0.24, 0.14, 0.17)


def test_formula():
    m = measure_markdown(MD_SMALL)
    assert (m.words, m.code_lines, m.sandboxes, m.has_simulator) == (300, 20, 1, False)
    assert m.minutes == pytest.approx(3.5)
    assert measure_markdown(MD_SMALL + "\n### 2.4. Mô phỏng\n").minutes > 5.5


def test_script_and_core_agree():
    dem = _script("dem_thoi_luong")
    result = dem.measure(MD_SMALL)
    assert len(result) == 5
    assert result == astuple(measure_markdown(MD_SMALL))


@pytest.mark.parametrize("words,first,code", [(1400, False, 0), (1401, False, 1), (1700, True, 0), (599, False, 1)])
def test_script_exit_code_follows_shared_limits(tmp_path, monkeypatch, capsys, words, first, code):
    path = tmp_path / "reading.md"
    path.write_text(_words(words), encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["dem_thoi_luong.py", str(path)] + (["--first"] if first else []))
    with pytest.raises(SystemExit) as exit_info:
        _script("dem_thoi_luong").main()
    assert exit_info.value.code == code


# ---------------------------------------------------------------- HTML dựng bằng bộ dựng thật

_PARA = ("Biến là tên gọi của một vùng nhớ, chương trình dùng tên đó để đọc lại giá trị đã lưu trước đó. "
         "Người học đặt tên biến theo nghĩa của dữ liệu để đồng đội hiểu ngay khi đọc mã nguồn.")


def _paras(n: int) -> str:
    return "\n\n".join([_PARA] * n)


def _build_reading(folder: Path) -> tuple[str, str]:
    md = f"""# Khai báo biến trong Python

## Định hướng môn học
<!-- layout=cards -->
### Lộ trình
Tóm tắt: các chặng của môn học.
{_paras(2)}
### Sản phẩm
Tóm tắt: sản phẩm cuối môn.
{_paras(2)}

## 1. Vấn đề
{_paras(2)}

Yêu cầu bài toán: lưu tên và tuổi của một sinh viên.

## 2. Khái niệm
### 2.1. Biến
{_paras(8)}

<!-- static title="Khai báo" -->
```python
ten = "An"
tuoi = 19

print(ten, tuoi)
```

```text
An 19
```

| Kiểu | Ví dụ |
|---|---|
| Số nguyên | 19 |
| Chuỗi | An |

$$
S = a + b
$$

### 2.4. Mô phỏng
Bấm nút để xem từng bước gán giá trị.

## 3. Ví dụ
{_paras(3)}

<!-- sandbox -->
```python
diem = 8
print(diem + 1)
```

```text
9
```

## 4. Lỗi thường gặp
{_paras(3)}

<!-- bad -->
```python
print(ho_ten)
ho_ten = "Bình"
```

## 5. Tổng kết
{_paras(2)}

**Học cùng AI (10 phút)**
- Hỏi trợ lý vì sao tên biến không được bắt đầu bằng chữ số.
- Nhờ trợ lý đặt ba câu hỏi ôn về phép gán.

**Câu 1.** Lệnh nào gán giá trị cho biến?
- A. x = 1
- B. x == 1

**Câu 2.** Tên biến nào hợp lệ?
- A. 1x
- B. x1

Tài liệu tham khảo
- Tài liệu Python: https://docs.python.org/3/
"""
    (folder / "reading.md").write_text(md, encoding="utf-8")
    (folder / "selftest.json").write_text(json.dumps(
        {f"q{n}": {"answer": "A", "explanation": _PARA} for n in (1, 2)}), encoding="utf-8")
    (folder / "sim.html").write_text(
        f'<div class="sim my-4"><p>{_PARA}</p><button type="button">Bước tiếp</button></div>', encoding="utf-8")
    out = _script("md_to_reading_html").Builder(folder).build()
    return md, out.read_text(encoding="utf-8")


def test_html_and_markdown_within_10_percent(tmp_path):
    md, page = _build_reading(tmp_path)
    m, h = measure_markdown(md), measure_html(page)
    assert m.words > 1000
    assert abs(h.words - m.words) / m.words <= 0.10
    assert h.code_lines == m.code_lines == 8
    assert h.sandboxes == m.sandboxes == 1
    assert h.has_simulator and m.has_simulator


def test_html_skips_chrome_output_and_simulator():
    page = """<h1>Một hai</h1>
<p>ngoài phạm vi</p>
<section id="section-1"><!-- ghi chú ẩn -->
<p>ba bốn https://example.com/trang</p>
<div class="sim">mô phỏng</div><div data-simulator="1">mô phỏng</div><div id="viz-ram">mô phỏng</div>
<pre><code class="language-python">a = 1

b = 2</code></pre>
<pre><code class="language-text">kết quả</code></pre>
<div data-output-block>ẩn</div><div id="container-sb-1">ẩn</div><div id="feedback-q1">ẩn</div>
<div id="q1-explanation">ẩn</div><style>p {}</style><script>var an;</script><svg><text>ẩn</text></svg>
<dialog><div class="ks-modal-head">ẩn</div><p>năm</p><div class="ks-modal-foot">ẩn</div></dialog>
<button type="button">ẩn</button><button type="button" class="ks-card">sáu</button>
<p>$$</p><p>x = 1</p><p>$$</p>
</section>"""
    m = measure_html(page)
    assert (m.words, m.code_lines, m.sandboxes, m.has_simulator) == (6, 3, 0, True)


def test_html_without_simulator():
    assert not measure_html('<section id="section-2"><p>chữ</p></section>').has_simulator


def test_visualizer_block_is_marked_as_simulator():
    from core.renderers.reading.visualizer_component import build_domain_adaptive_visualizer

    block = build_domain_adaptive_visualizer("Biến", "python", {"code_lines": ["x = 1", "y = 2"]})
    assert 'data-simulator="1"' in block
    assert measure_html(f'<section id="section-2">{block}</section>').has_simulator


# ---------------------------------------------------------------- đường dựng bài đọc thật của pipeline

_CODE3 = "a = 1\nb = 2\nc = a + b"


def _pipeline_page(tmp_path, monkeypatch, tech_stack: str, **fields) -> str:
    """generate_reading_html + bước dọn HTML của html_writer_agent; chỉ LLM và ảnh là giả."""
    from agents.creators import reading_creator
    from core.reading_html_sanitizer import sanitize_reading_html

    data = {"problem_html": "<p>Bài toán.</p>", "knowledge_html": "<p>Kiến thức.</p>",
            "example_html": "<p>Ví dụ.</p>", "notes_html": "<p>Ghi nhớ.</p>"} | fields
    monkeypatch.setattr(reading_creator, "call_llm", lambda *a, **k: json.dumps(data))
    monkeypatch.setattr("agents.creator_agents.get_lesson_dir", lambda state: tmp_path)
    monkeypatch.setattr("agents.creators.common_utils.generate_image_api", lambda *a, **k: False)
    page = reading_creator.generate_reading_html(
        session_id="Session 02", lesson_id="Lesson 01", lesson_title="Biến và phép gán", lesson_details="Biến",
        expected_output="", tech_stack=tech_stack,
        state={"session_id": "Session 02", "lesson_id": "Lesson 01", "session_kind": "THEORY"})
    return sanitize_reading_html(page)[0]


@pytest.mark.parametrize("section", ["knowledge_html", "example_html", "notes_html"])
@pytest.mark.parametrize("tech_stack,lines", [
    ("Go", 3), ("PHP", 3), ("Rust", 3), ("Python", 3), ("Java", 3), ("Agile Scrum", 0)])
def test_pipeline_code_lines(tmp_path, monkeypatch, tech_stack, lines, section):
    page = _pipeline_page(tmp_path, monkeypatch, tech_stack,
                          **{section: f"<p>Đoạn mã.</p><pre><code>{_CODE3}</code></pre>"})
    assert measure_html(page).code_lines == lines


def test_renderer_code_lines_kotlin():
    """resolve_domain_engine chưa đăng ký Kotlin nên không dựng được cả trang: đo từ bộ dựng khối mã và bước dọn."""
    from core.reading_html_sanitizer import sanitize_reading_html
    from core.renderers.reading.code_sandbox_renderer import convert_code_to_live_sandbox, resolve_language_info

    card = convert_code_to_live_sandbox(f"<pre><code>{_CODE3}</code></pre>", resolve_language_info("Kotlin"))
    page, _ = sanitize_reading_html(f'<html><head></head><body><section id="section-2">{card}</section></body></html>')
    assert measure_html(page).code_lines == 3


@pytest.mark.parametrize("output", [
    '<p>Kết quả:</p><pre><code>1\n2</code></pre>',
    '<p><strong>Output</strong>:</p><pre>1\n2</pre>',
    '<pre><code class="language-text">1\n2</code></pre>',
    '<div class="my-4 rounded-xl border bg-slate-50"><div class="px-4 py-2 bg-slate-100 text-xs">'
    '<span class="w-3 bg-red-500"></span>Console Output</div><div class="p-3 font-mono">1<br>2</div></div>',
], ids=["nhan", "nhan_dam", "lop_text", "the_the_gia"])
@pytest.mark.parametrize("tech_stack", ["Go", "Java"])
def test_pipeline_output_block_not_counted(tmp_path, monkeypatch, tech_stack, output):
    code = f'<p>Đoạn mã.</p><pre><code class="language-{tech_stack.lower()}">{_CODE3}</code></pre>'
    page = _pipeline_page(tmp_path, monkeypatch, tech_stack, example_html=code + output)
    assert measure_html(page).code_lines == 3


# ---------------------------------------------------------------- giới hạn


def _measure(words=1200, sandboxes=0, minutes=10.0) -> ReadingMeasure:
    return ReadingMeasure(words=words, code_lines=0, sandboxes=sandboxes, has_simulator=False, minutes=minutes)


@pytest.mark.parametrize("words,first,errors,warnings", [
    (599, False, 1, 0), (600, False, 0, 1), (999, False, 0, 1), (1000, False, 0, 0), (1300, False, 0, 0),
    (1301, False, 0, 1), (1400, False, 0, 1), (1401, False, 1, 0), (1700, True, 0, 0), (1701, True, 1, 0)])
def test_word_limits(words, first, errors, warnings):
    found = budget_findings(_measure(words=words), first)
    assert (len(found[0]), len(found[1])) == (errors, warnings)


def test_minutes_and_sandbox_limits():
    assert budget_findings(_measure(minutes=15.0), False) == ([], [])
    assert len(budget_findings(_measure(minutes=15.1), False)[0]) == 1
    assert budget_findings(_measure(minutes=16.0), True) == ([], [])
    assert len(budget_findings(_measure(minutes=16.1), True)[0]) == 1
    assert budget_findings(_measure(sandboxes=3), False) == ([], [])
    assert len(budget_findings(_measure(sandboxes=4), False)[0]) == 1


# ---------------------------------------------------------------- lesson đầu môn


def _session(number: int, title: str, kind: str = "Lý thuyết") -> dict:
    return {"session_id": f"Session {number:02d}", "title": title, "session_type": kind,
            "lessons": [{"lesson_id": "Lesson 01", "title": title}]}


def test_first_lesson_skips_orientation_and_ignores_filter():
    sessions = [_session(1, "Định hướng môn học"), _session(2, "Thực hành cài đặt", "Thực hành"),
                _session(3, "Biến và kiểu dữ liệu")]
    assert first_theory_lesson(sessions) == ("Session 03", "Lesson 01")


def test_first_lesson_skips_non_theory_and_empty_sessions():
    empty = _session(3, "Ôn lại") | {"lessons": []}
    sessions = [_session(1, "Thi giữa kỳ"), _session(2, "Mini Project"), empty, _session(4, "Hàm")]
    assert first_theory_lesson(sessions) == ("Session 04", "Lesson 01")
    assert first_theory_lesson([_session(1, "Định hướng môn học")]) is None
    assert first_theory_lesson([]) is None


@pytest.mark.parametrize("parallel", [False, True])
@pytest.mark.parametrize("selected,expected", [
    ("all", {"Session 01": False, "Session 02": True, "Session 03": False}),
    ("session 03", {"Session 03": False}),
])
@pytest.mark.parametrize("resume", [False, True])
def test_state_carries_is_first_lesson(tmp_path, monkeypatch, parallel, selected, expected, resume):
    """Tính trên toàn bộ PM, không trên phần đã lọc; chạy tiếp điểm lưu cũ không giữ giá trị cũ."""
    from cli.commands import workflow_cmd
    from tests.test_existing_content import _setup

    _, _, args = _setup(tmp_path, monkeypatch, "html")
    args.session, args.parallel = selected, parallel
    sessions = [_session(1, "Định hướng môn học"), _session(2, "Biến"), _session(3, "Hàm")]
    monkeypatch.setattr(workflow_cmd, "parse_all_sessions", lambda p: sessions)
    if resume:
        # Điểm lưu dở: giữ danh tính lesson, mang giá trị is_first_lesson cũ.
        monkeypatch.setattr("core.persistence.load_checkpoint", lambda key: {
            "session_id": next(s["session_id"] for s in sessions if s["session_id"] in key), "lesson_id": "Lesson 01",
            "is_first_lesson": None, "artifacts_status": {"session": "Pending"}})
    seen = {}

    class _Capture:
        def run(self, state):
            seen[state["session_id"]] = state["is_first_lesson"]
            return state

    monkeypatch.setattr(workflow_cmd, "compile_learning_content_workflow", _Capture)
    workflow_cmd.execute_course_workflow(args)

    assert seen == expected
