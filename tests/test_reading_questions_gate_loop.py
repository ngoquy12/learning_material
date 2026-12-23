"""Vòng sinh câu hỏi bài đọc: sinh -> cổng reading_questions -> trả lỗi cụ thể -> tối đa 3 lần -> cờ duyệt tay."""
from __future__ import annotations

import json

import pytest

from agents.creators import reading_questions_creator as rqc
from core.harness.reading_questions_rules import needs_review_path

HTML = """<article><pre><code class="language-python" data-original="total = 0
for price in prices:
    total += price
print(total)">total = 0</code></pre></article>"""


def _q(question: str, *hints: str) -> dict:
    return {"question": question, "explanation": "\n".join(hints)}


GOOD = {"questions": [
    _q("Trong đoạn mã trích từ bài đọc: `total += price` - dòng này làm gì?", "- Cộng giá vào tổng.", "- Tổng tăng sau mỗi vòng."),
    _q("Vẫn với đoạn mã trên, nếu `total` bắt đầu từ 10 thì in ra bao nhiêu?", "- Kết quả lớn hơn 10 đơn vị.", "- Phép cộng giữ nguyên."),
    _q("Nếu `prices` rỗng thì `print(total)` in ra gì và cần sửa gì?", "- In ra 0.", "- Không cần sửa, chỉ cần kiểm tra dữ liệu."),
]}
BAD = {"questions": [
    _q("Trong đoạn mã trích từ bài đọc: `while queue:` - dòng này làm gì?", "- Lặp trên hàng đợi.", "- Dừng khi rỗng."),
    GOOD["questions"][1], GOOD["questions"][2],
]}


@pytest.fixture
def lesson_dir(tmp_path, monkeypatch):
    d = tmp_path / "lesson"
    d.mkdir()
    monkeypatch.setattr(rqc, "get_lesson_dir", lambda state: d)
    monkeypatch.setattr(rqc, "log_agent_tokens", lambda *a, **k: None)
    return d


def _state():
    return {"session_id": "S", "lesson_id": "L", "tech_stack": "python", "html_content": HTML,
            "core_ssot": {"session_title": "T"}}


def _script(monkeypatch, replies):
    prompts = []

    def fake(system, prompt, **kw):
        prompts.append(prompt)
        return json.dumps(replies[min(len(prompts), len(replies)) - 1], ensure_ascii=False)

    monkeypatch.setattr(rqc, "call_llm", fake)
    return prompts


def test_pass_first_time_no_marker(lesson_dir, monkeypatch):
    marker = needs_review_path(lesson_dir / "reading_questions" / "reading_questions.md")
    marker.parent.mkdir()
    marker.write_text("{}", encoding="utf-8")  # tệp cũ phải bị xóa khi lần này đạt
    prompts = _script(monkeypatch, [GOOD])
    state = rqc.reading_questions_creator_agent(_state())
    assert len(prompts) == 1 and state["reading_questions_needs_review"] == []
    assert not marker.exists()
    assert state["reading_questions_markdown"].count("### Câu ") == 3


def test_retry_gets_concrete_errors_then_passes(lesson_dir, monkeypatch):
    prompts = _script(monkeypatch, [BAD, GOOD])
    state = rqc.reading_questions_creator_agent(_state())
    assert len(prompts) == 2
    assert "while queue:" in prompts[1] and "không có trong reading.html" in prompts[1]
    assert state["reading_questions_needs_review"] == []


def test_three_failures_flag_needs_review_and_keep_last(lesson_dir, monkeypatch):
    prompts = _script(monkeypatch, [BAD])
    state = rqc.reading_questions_creator_agent(_state())
    assert len(prompts) == rqc.READING_QUESTIONS_MAX_ATTEMPTS
    assert state["reading_questions_needs_review"]
    assert "while queue:" in state["reading_questions_markdown"]
    marker = lesson_dir / "reading_questions" / "reading_questions.needs_review.json"
    assert json.loads(marker.read_text(encoding="utf-8"))["needs_review"] is True


def test_feedback_lists_all_errors_not_only_the_first(lesson_dir, monkeypatch):
    many = {"questions": [
        _q("(Mức Thông hiểu) Câu không trích gì, theo slide", "- Không có dấu chấm"),
    ] * 3}
    prompts = _script(monkeypatch, [many, GOOD])
    rqc.reading_questions_creator_agent(_state())
    feedback = prompts[1].split("Lỗi của lần sinh trước", 1)[1]
    assert feedback.count("\n- ") >= 4


def test_cau_hoi_can_duyet_tay_khong_duoc_ghi_nhan_la_da_duyet(monkeypatch):
    import core.graph as graph
    from core.artifact_status import ArtifactStatus

    def fake_creator(state):
        state["reading_questions_needs_review"] = ["Câu 2: mã trích không có trong bài đọc"]
        return state

    monkeypatch.setattr("agents.creator_agents.reading_questions_creator_agent", fake_creator)
    monkeypatch.setattr(graph, "write_state_artifacts_to_disk", lambda state: None)
    monkeypatch.setattr(graph, "save_state_checkpoint", lambda state: None)
    monkeypatch.setattr(graph, "skip_part_for_session_kind", lambda state, part: False)
    monkeypatch.setattr(graph, "skip_if_locked", lambda state, part: False)
    state = graph.pipeline_reading_questions_production({"requested_parts": ["all"]})
    assert state["artifacts_status"]["reading_questions"] == ArtifactStatus.PENDING_HUMAN_REVIEW

    def clean_creator(state):
        state.pop("reading_questions_needs_review", None)
        return state

    monkeypatch.setattr("agents.creator_agents.reading_questions_creator_agent", clean_creator)
    state = graph.pipeline_reading_questions_production({"requested_parts": ["all"]})
    assert state["artifacts_status"]["reading_questions"] == ArtifactStatus.APPROVED


# ---------------------------------------------------------------- reading_questions.json của luồng cũ

def _write_questions(lesson):
    from core.artifact_writer import write_state_artifacts_to_disk

    written = write_state_artifacts_to_disk(
        {"reading_questions_markdown": "# Mới\n\nCâu mới?\n", "requested_parts": ["all"]}, lesson_dir=lesson)
    assert written["reading_questions"].endswith("reading_questions.md")


def test_json_cu_co_noi_dung_duoc_chuyen_vao_legacy_khong_xoa_khong_de(tmp_path):
    old = tmp_path / "reading_questions" / "reading_questions.json"
    legacy = tmp_path / "legacy" / "reading_questions"
    old.parent.mkdir()
    for n in (1, 2):
        old.write_text(f'[{{"question": "Cũ {n}?"}}]', encoding="utf-8")
        _write_questions(tmp_path)
        assert not old.exists()
    kept = sorted(p.read_text(encoding="utf-8") for p in legacy.iterdir())
    assert kept == ['[{"question": "Cũ 1?"}]', '[{"question": "Cũ 2?"}]']
    assert (legacy / "reading_questions.json").read_text(encoding="utf-8") == '[{"question": "Cũ 1?"}]'


@pytest.mark.parametrize("skeleton", ["", "[]\n", '{"questions": []}'])
def test_json_khung_rong_duoc_xoa(tmp_path, skeleton):
    old = tmp_path / "reading_questions" / "reading_questions.json"
    old.parent.mkdir()
    old.write_text(skeleton, encoding="utf-8")
    _write_questions(tmp_path)
    assert not old.exists() and not (tmp_path / "legacy").exists()


def test_khong_chuyen_duoc_json_cu_thi_bao_dung_loi_va_khong_de_lai_legacy_rong(tmp_path, monkeypatch, capsys):
    from pathlib import Path

    old = tmp_path / "reading_questions" / "reading_questions.json"
    old.parent.mkdir()
    old.write_text('[{"question": "Cũ?"}]', encoding="utf-8")

    def locked(self, target):
        raise PermissionError(13, "tệp đang mở", str(self))

    monkeypatch.setattr(Path, "rename", locked)
    _write_questions(tmp_path)
    out = capsys.readouterr().out
    assert old.exists() and not (tmp_path / "legacy").exists()
    assert "Không chuyển được reading_questions.json" in out and "Lỗi ghi câu hỏi" not in out
