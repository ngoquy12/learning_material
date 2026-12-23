"""Cổng câu hỏi bài đọc: đúng 3 câu, định dạng skill, mã trích có thật trong reading.html."""
from __future__ import annotations

from pathlib import Path

from core.harness.gates import GATES
from core.harness.gates.reading_questions import check_reading_questions
from core.harness.options import VerifyOptions
from core.harness.reading_questions_rules import (
    extract_quotes,
    normalize_for_match,
    parse_reading_questions,
    reading_corpus,
    validate_reading_questions_md,
)
from core.harness.registry import detect_kind
from core.harness.verify import verify_path

OPTS = VerifyOptions()

READING = """<html><body><article>
<h3>2.1. Phí giữ xe</h3>
<p>Đoạn mã dưới đây chọn mức phí.</p>
<pre><code class="language-python" data-original="booked_hours = 3
if booked_hours &gt; 2:
    parking_fee = 20000
else:
    parking_fee = 10000
print(parking_fee)"><span class="hljs-keyword">if</span> booked_hours &gt; 2:
    parking_fee = 20000</code></pre>
<p>Lệnh <code>git commit -m "thêm màn hình đặt phòng"</code> ghi lại thay đổi.</p>
<script>var hidden_value = 99;</script>
</article></body></html>"""

GOOD_MD = """# Bộ câu hỏi kiểm tra bài đọc (Reading Comprehension Questions)

### Câu 1: Trong đoạn code sau trích từ bài đọc: `if booked_hours > 2:` - điều kiện này quyết định điều gì?
> **Gợi ý trả lời & Định hướng đáp án:**
> - Điều kiện so sánh số giờ đã đặt với mốc 2 giờ để chọn mức phí.
> - Với `booked_hours = 3`, nhánh đầu chạy và `parking_fee` nhận 20000.

---

### Câu 2: Vẫn với đoạn code trên, nếu đổi `booked_hours` từ 3 thành 2 thì in ra bao nhiêu?
> **Gợi ý trả lời & Định hướng đáp án:**
> - `2 > 2` là sai nên chương trình rẽ sang nhánh `else`.
> - Kết quả in ra là 10000.

---

### Câu 3: Nếu `booked_hours` nhận giá trị âm, đoạn code trên xử lý ra sao và cần sửa thế nào?
> **Gợi ý trả lời & Định hướng đáp án:**
> - Code vẫn rơi vào nhánh `else` và tính phí 10000 cho số giờ vô nghĩa.
> - Cần kiểm tra `booked_hours` không âm trước khi tính phí.
"""


def errors_of(md: str, html: str | None = READING) -> list[str]:
    errors, _ = validate_reading_questions_md(md, html)
    return errors


# ---------------------------------------------------------------- phần tách và chuẩn hóa

def test_extract_quotes_inline_and_fenced():
    text = "Xem `a + b` và\n```python\nx = 1\n  y = 2\n```\nrồi ``tick ` trong`` nữa"
    fenced, inline = extract_quotes(text)
    assert fenced == ["x = 1\n  y = 2"]
    assert inline == ["a + b", "tick ` trong"]


def test_normalize_ignores_whitespace_quotes_and_nbsp():
    assert normalize_for_match("if a  >\n   b:") == normalize_for_match("if a > b:")
    assert normalize_for_match("print(“xin”)") == normalize_for_match('print("xin")')
    assert normalize_for_match("a = 1") == normalize_for_match("a=1")


def test_reading_corpus_has_original_code_and_text_but_not_scripts():
    corpus = reading_corpus(READING)
    assert normalize_for_match("booked_hours > 2:") in corpus
    assert normalize_for_match("else:\n    parking_fee = 10000") in corpus
    assert normalize_for_match('git commit -m "thêm màn hình đặt phòng"') in corpus
    assert normalize_for_match("hidden_value") not in corpus


def test_parse_splits_three_questions_even_with_fenced_code_in_title():
    md = GOOD_MD.replace(
        "### Câu 1: Trong đoạn code sau",
        "### Câu 1: Trong đoạn code sau:\n```python\n### Câu 9: không phải tiêu đề\n```\nTiếp",
    )
    parsed = parse_reading_questions(md)
    assert [q.number for q in parsed.questions] == [1, 2, 3]
    assert len(parsed.questions[0].bullets) == 2


# ---------------------------------------------------------------- hợp lệ

def test_good_file_passes():
    errors, warnings = validate_reading_questions_md(GOOD_MD, READING)
    assert errors == [] and warnings == []


# ---------------------------------------------------------------- lỗi từng loại

def test_two_questions_fails():
    md = GOOD_MD.split("---")[0] + "---\n\n" + GOOD_MD.split("---")[1]
    assert any("đúng 3 câu" in e for e in errors_of(md))


def test_four_questions_fails():
    extra = "\n---\n\n### Câu 4: Thêm `print(parking_fee)` làm gì?\n> **Gợi ý trả lời & Định hướng đáp án:**\n> - In ra phí.\n> - Kết quả là một số.\n"
    assert any("đúng 3 câu" in e for e in errors_of(GOOD_MD + extra))


def test_old_title_and_missing_hint_marker_fail():
    old = GOOD_MD.replace("# Bộ câu hỏi kiểm tra bài đọc (Reading Comprehension Questions)", "# Câu hỏi bài đọc - Lesson 01: Demo")
    assert any("tiêu đề" in e.lower() for e in errors_of(old))
    no_hint = GOOD_MD.replace("> **Gợi ý trả lời & Định hướng đáp án:**\n", "", 1)
    assert any("Câu 1" in e and "gợi ý" in e.lower() for e in errors_of(no_hint))


def test_hint_must_be_two_to_three_bullets_with_period():
    one = GOOD_MD.replace("> - Với `booked_hours = 3`, nhánh đầu chạy và `parking_fee` nhận 20000.\n", "")
    assert any("Câu 1" in e and "2-3" in e for e in errors_of(one))
    nodot = GOOD_MD.replace("nhận 20000.", "nhận 20000")
    assert any("Câu 1" in e and "dấu chấm" in e for e in errors_of(nodot))
    prose = GOOD_MD.replace("> - Kết quả in ra là 10000.", "> Kết quả in ra là 10000.")
    assert any("Câu 2" in e and "gạch đầu dòng" in e for e in errors_of(prose))


def test_level_labels_fail():
    md = GOOD_MD.replace("### Câu 1: Trong", "### Câu 1: (Mức Thông hiểu) Trong")
    assert any("nhãn" in e for e in errors_of(md))
    md = GOOD_MD.replace("### Câu 2: Vẫn", "### Câu 2: (Xung hướng - tính kết quả) Vẫn")
    assert any("nhãn" in e for e in errors_of(md))
    # Từ "phân tích" trong câu văn bình thường không phải nhãn
    ok = GOOD_MD.replace("cần sửa thế nào?", "cần sửa thế nào? Hãy phân tích nguyên nhân.")
    assert not any("nhãn" in e for e in errors_of(ok))


def test_banned_word_emoji_bracket_tag_and_all_caps():
    assert any("làm chủ" in e for e in errors_of(GOOD_MD.replace("quyết định điều gì", "giúp làm chủ phí")))
    assert any("emoji" in e.lower() for e in errors_of(GOOD_MD.replace("Kết quả in ra", "✅ Kết quả in ra")))
    assert any("[NOTE]" in e for e in errors_of(GOOD_MD.replace("Điều kiện so sánh", "[NOTE] Điều kiện so sánh")))
    assert any("IN HOA" in e for e in errors_of(GOOD_MD.replace("Điều kiện so sánh", "ĐIỀU KIỆN QUAN TRỌNG so sánh")))


def test_banned_words_inside_code_are_ignored():
    md = GOOD_MD.replace("`booked_hours = 3`", "`note = \"làm chủ\"`")
    assert not any("từ cấm" in e for e in errors_of(md, None))


def test_other_material_references_fail():
    for phrase in ("như trong slide", "theo video hướng dẫn", "ở bài thực hành", "theo bài giảng", "như bài trước"):
        md = GOOD_MD.replace("Điều kiện so sánh", f"Điều kiện, {phrase}, so sánh")
        assert any("tài liệu khác" in e for e in errors_of(md)), phrase
    # tham chiếu chính bài đọc là hợp lệ
    assert not any("tài liệu khác" in e for e in errors_of(GOOD_MD))


def test_vietnamese_identifiers_in_fence_and_inline_fail():
    fenced = GOOD_MD.replace("`if booked_hours > 2:`", "`if booked_hours > 2:`\n```python\ntong_tien = 1\n```\n")
    assert any("tiếng Việt" in e for e in errors_of(fenced, None))
    inline = GOOD_MD.replace("`booked_hours = 3`", "`danh_sach`")
    assert any("tiếng Việt" in e for e in errors_of(inline, None))


# ---------------------------------------------------------------- neo vào bài đọc thật

def test_question_without_any_quote_fails():
    md = GOOD_MD.replace("`if booked_hours > 2:`", "một điều kiện")
    assert any("Câu 1" in e and "trích" in e for e in errors_of(md))


def test_invented_quote_in_question_1_fails_but_modified_value_in_q2_q3_is_fine():
    invented = GOOD_MD.replace("`if booked_hours > 2:`", "`while remaining_seats > 0:`")
    errs = errors_of(invented)
    assert any("Câu 1" in e and "không có trong reading.html" in e for e in errs)
    changed = GOOD_MD.replace("nếu đổi `booked_hours` từ 3 thành 2", "nếu đổi `booked_hours` từ 3 thành 7 và đặt `limit = 5`")
    assert not errors_of(changed)


def test_quote_matches_despite_indentation_and_wrapping():
    md = GOOD_MD.replace(
        "`if booked_hours > 2:`",
        "\n```python\nif booked_hours > 2:\n        parking_fee = 20000\n```\n",
    )
    assert not any("không có trong" in e for e in errors_of(md))


def test_command_quote_from_text_row_matches():
    md = GOOD_MD.replace("`if booked_hours > 2:`", "`git commit -m \"thêm màn hình đặt phòng\"`")
    assert not any("Câu 1" in e and "reading.html" in e for e in errors_of(md))


def test_missing_reading_html_is_an_error_in_gate(tmp_path):
    p = tmp_path / "Lesson 01 - A" / "reading_questions" / "reading_questions.md"
    p.parent.mkdir(parents=True)
    p.write_text(GOOD_MD, encoding="utf-8")
    r = check_reading_questions(p, OPTS)
    assert r.status == "fail"
    assert any("reading.html" in f.message for f in r.findings)


# ---------------------------------------------------------------- cổng và đăng ký

def _lesson(tmp_path: Path, rq_dir: str, reading_dir: str, md: str = GOOD_MD) -> Path:
    lesson = tmp_path / "Lesson 01 - Demo"
    (lesson / reading_dir).mkdir(parents=True)
    (lesson / reading_dir / "reading.html").write_text(READING, encoding="utf-8")
    (lesson / rq_dir).mkdir(parents=True)
    path = lesson / rq_dir / "reading_questions.md"
    path.write_text(md, encoding="utf-8")
    return path


def test_registered_and_detected():
    assert GATES["reading_questions"] is check_reading_questions


def test_gate_pass_with_ks26_folder_names_any_case(tmp_path):
    for i, (rq, rd) in enumerate((("reading_questions", "reading"), ("Reading_Questions", "Reading"))):
        path = _lesson(tmp_path / str(i), rq, rd)
        assert detect_kind(path) == "reading_questions"
        r = check_reading_questions(path, OPTS)
        assert r.status == "pass", [f.message for f in r.findings]
        assert r.detail["questions"] == 3


def test_verify_path_on_lesson_folder_runs_the_gate(tmp_path):
    path = _lesson(tmp_path, "reading_questions", "reading", GOOD_MD.replace("`if booked_hours > 2:`", "`while x:`"))
    report = verify_path(path.parent.parent, OPTS)
    kinds = {r.kind: r for r in report.results}
    assert kinds["reading_questions"].status == "fail"


def test_old_format_file_fails_without_crashing(tmp_path):
    old = "# Câu hỏi bài đọc - Lesson 01: Demo\n\n## Câu 1\nNội dung dạng cũ.\n"
    path = _lesson(tmp_path, "reading_questions", "reading", old)
    r = check_reading_questions(path, OPTS)
    assert r.status == "fail" and r.findings


def test_empty_and_unreadable_file(tmp_path):
    path = _lesson(tmp_path, "reading_questions", "reading", "")
    assert check_reading_questions(path, OPTS).status == "fail"
    path.write_bytes(b"\xff\xfe\x00bad")
    assert check_reading_questions(path, OPTS).status == "fail"


def test_needs_review_marker_is_reported(tmp_path):
    path = _lesson(tmp_path, "reading_questions", "reading")
    marker = path.with_name("reading_questions.needs_review.json")
    marker.write_text('{"needs_review": true, "reasons": ["Câu 2 thiếu trích"]}', encoding="utf-8")
    r = check_reading_questions(path, OPTS)
    assert any(f.severity == "warning" and "duyệt tay" in f.message for f in r.findings)


def _lesson_with(tmp_path: Path, md: str, legacy_json: str | None) -> Path:
    lesson = tmp_path / "Lesson 01 - X"
    (lesson / "reading").mkdir(parents=True)
    (lesson / "reading" / "reading.html").write_text(READING, encoding="utf-8")
    q = lesson / "reading_questions"
    q.mkdir()
    (q / "reading_questions.md").write_text(md, encoding="utf-8")
    if legacy_json is not None:
        (q / "reading_questions.json").write_text(legacy_json, encoding="utf-8")
    return q / "reading_questions.md"


def test_json_cu_lech_md_la_loi(tmp_path):
    """reading_questions.json cũ hỏi nội dung khác md: người dùng hay công cụ upload đọc nhầm json là lấy câu hỏi lệch bài đọc."""
    import json

    stale = json.dumps([{"stt": 1, "question": "Hỏi về đơn nông sản 1kg/3kg?", "answer_guide": "x"}], ensure_ascii=False)
    md_path = _lesson_with(tmp_path, GOOD_MD, stale)
    messages = [f.message for f in check_reading_questions(md_path, OPTS).findings if f.severity == "error"]
    assert any("reading_questions.json" in m for m in messages)


def test_json_rong_hoac_khop_md_khong_loi(tmp_path):
    import json

    md_path = _lesson_with(tmp_path, GOOD_MD, "[]\n")
    assert not [f for f in check_reading_questions(md_path, OPTS).findings if "json" in f.message]
    same = json.dumps({"questions": [{"question": q.text}
                                     for q in parse_reading_questions(GOOD_MD).questions]}, ensure_ascii=False)
    md_path2 = _lesson_with(tmp_path / "b", GOOD_MD, same)
    assert not [f for f in check_reading_questions(md_path2, OPTS).findings if "json" in f.message]


def test_co_reading_md_thi_doi_chieu_voi_md(tmp_path):
    """reading.md là bản đưa lên LMS: đoạn trích chỉ có trong reading.html (md đã viết lại) là lỗi."""
    md_path = _lesson_with(tmp_path, GOOD_MD, None)
    reading_md = md_path.parent.parent / "reading" / "reading.md"
    reading_md.write_text("# Phí giữ xe\n\n```python\nhours = 3\nprint(hours)\n```\n", encoding="utf-8")
    errors = [f.message for f in check_reading_questions(md_path, OPTS).findings if f.severity == "error"]
    assert errors, "câu hỏi trích `if booked_hours > 2:` không có trong reading.md phải bị chặn"

    reading_md.write_text("# Phí giữ xe\n\n```python\nbooked_hours = 3\nif booked_hours > 2:\n    parking_fee = 20000\n"
                          "else:\n    parking_fee = 10000\nprint(parking_fee)\n```\n", encoding="utf-8")
    errors = [f.message for f in check_reading_questions(md_path, OPTS).findings if f.severity == "error"]
    assert errors == []
