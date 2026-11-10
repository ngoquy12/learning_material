"""Đường chạy kịch bản video: truyền dạng bài vào prompt, khối PIPELINE-RULES, vòng sinh -> kiểm -> sinh lại, không duyệt vô điều kiện."""
import re
from pathlib import Path

import pytest

from core import graph as graph_module
from core.artifact_status import ArtifactStatus
from core.harness.text_rules import BANNED_WORDS
from core.skills import load_pipeline_rules
from core.validators.video_script_validator import (
    CLOSING_LINE,
    VIDEO_IDEAL_MAX_MINUTES,
    VIDEO_MAX_MINUTES,
    VIDEO_MIN_MINUTES,
)
from tests.test_video_script_validator import make_script

ROOT = Path(__file__).resolve().parent.parent


def base_state(**extra):
    state = {
        "session_id": "Session 02",
        "lesson_id": "Lesson 01",
        "technology_stack": "python",
        "requested_parts": ["video_script"],
        "core_ssot": {"lesson_title": "Vòng lặp for", "lesson_details": "Duyệt danh sách"},
        "lesson_content": {"problem": "p", "analysis": "a", "solution": "s", "example": "e", "summary": "t"},
        "artifacts_status": {},
    }
    state.update(extra)
    return state


# ---------- creator: prompt ----------

def capture_prompts(monkeypatch, reply):
    from agents.creators import video_script_creator as vsc

    seen = {}

    def fake_llm(system_prompt, user_prompt, **kw):
        seen["system"], seen["user"] = system_prompt, user_prompt
        return reply

    monkeypatch.setattr(vsc, "call_llm", fake_llm)
    return vsc, seen


def test_dang_bai_duoc_dua_vao_prompt(monkeypatch):
    vsc, seen = capture_prompts(monkeypatch, make_script())
    state = base_state(core_ssot={"lesson_title": "Tổng quan môn học", "lesson_details": "Giới thiệu lộ trình"})
    vsc.video_script_creator_agent(state)
    assert "Giới thiệu" in seen["system"] and "Giới thiệu" in seen["user"]


def test_dang_bai_ly_thuyet_va_thuc_hanh():
    from agents.creators.video_script_creator import classify_video_lesson_type

    assert classify_video_lesson_type("Vòng lặp for", "Duyệt danh sách") == "Lý thuyết"
    assert classify_video_lesson_type("Thực hành quản lý đơn hàng", "") == "Thực hành"
    assert classify_video_lesson_type("Bất kỳ", "", session_kind="ORIENTATION") == "Giới thiệu"


def test_prompt_dung_khoi_quy_tac_va_khong_con_tu_cam_trong_vi_du(monkeypatch):
    vsc, seen = capture_prompts(monkeypatch, make_script())
    vsc.video_script_creator_agent(base_state())
    system = seen["system"]
    assert "QUY TẮC CỦA SKILL video_script_generator" in system
    assert system.count("QUY TẮC CỦA SKILL video_script_generator") == 1
    assert "{{BANNED_WORDS}}" not in system
    template = (ROOT / "templates/prompts/video_script_system.j2").read_text(encoding="utf-8").lower()
    for word in BANNED_WORDS:
        assert word not in template, word


def test_user_prompt_khong_con_khoang_thoi_luong_cu_va_khong_tieu_de_mac_dinh_cung(monkeypatch):
    vsc, seen = capture_prompts(monkeypatch, make_script())
    state = base_state(core_ssot={})
    vsc.video_script_creator_agent(state)
    assert "3-15" not in seen["user"] and "3-15" not in seen["system"]
    assert "Doanh Nghiệp" not in seen["user"]
    assert f"{VIDEO_MIN_MINUTES}-{VIDEO_IDEAL_MAX_MINUTES}" in seen["system"]
    assert str(VIDEO_MAX_MINUTES) in seen["system"]


def test_phan_hoi_sua_loi_duoc_dua_vao_prompt_sinh_lai(monkeypatch):
    from core.retry_feedback import set_retry_feedback

    vsc, seen = capture_prompts(monkeypatch, make_script())
    state = base_state()
    set_retry_feedback(state, "video_script", "Thiếu câu kết nguyên văn")
    vsc.video_script_creator_agent(state)
    assert "Thiếu câu kết nguyên văn" in seen["user"]


# ---------- skill: khối quy tắc, thời lượng, từ cấm ----------

def test_skill_co_khoi_pipeline_rules_va_cung_khoang_thoi_luong():
    rules = load_pipeline_rules("video_script_generator")
    assert rules
    assert CLOSING_LINE in rules and "PHẦN 1" in rules
    skill = (ROOT / "goi_ky_nang_hoc_lieu/skills/video_script_generator/SKILL.md").read_text(encoding="utf-8")
    assert "3–15" not in skill and "3-15" not in skill
    for text in (rules, skill):
        assert f"{VIDEO_MIN_MINUTES}-{VIDEO_IDEAL_MAX_MINUTES}" in text.replace("–", "-")
        assert f"{VIDEO_MAX_MINUTES} phút" in text


def test_skill_khong_con_tu_cam_trong_cau_mau():
    skill = (ROOT / "goi_ky_nang_hoc_lieu/skills/video_script_generator/SKILL.md").read_text(encoding="utf-8")
    low = skill.lower()
    assert "nhé" not in low
    assert "```{tech_stack}" not in skill.replace("\\`", "`")
    assert "{{ tech_stack }}" not in skill


# ---------- graph: vòng kiểm ----------

def run_pipeline(monkeypatch, scripts):
    """Chạy pipeline_video_script_production với creator giả trả lần lượt từng bản trong `scripts`."""
    calls = {"n": 0, "feedback": []}
    state = base_state()

    def fake_creator(st):
        from core.retry_feedback import get_retry_feedback

        calls["feedback"].append(get_retry_feedback(st, "video_script"))
        i = min(calls["n"], len(scripts) - 1)
        calls["n"] += 1
        st["video_script_markdown"] = scripts[i]
        return st

    import agents.creator_agents as creator_agents

    monkeypatch.setattr(creator_agents, "video_script_creator_agent", fake_creator)
    monkeypatch.setattr(graph_module, "write_state_artifacts_to_disk", lambda s: {})
    monkeypatch.setattr(graph_module, "save_state_checkpoint", lambda s: None)
    monkeypatch.setattr(graph_module, "skip_if_locked", lambda s, a: False)
    out = graph_module.pipeline_video_script_production(state)
    return out, calls


def test_ban_hop_le_duoc_duyet_ngay_lan_dau(monkeypatch):
    out, calls = run_pipeline(monkeypatch, [make_script()])
    assert out["artifacts_status"]["video_script"] == ArtifactStatus.APPROVED
    assert calls["n"] == 1


def test_ban_loi_roi_ban_dung_sinh_lai_voi_phan_hoi_cu_the(monkeypatch):
    bad = make_script(closing="Hẹn gặp lại.")
    out, calls = run_pipeline(monkeypatch, [bad, make_script()])
    assert out["artifacts_status"]["video_script"] == ArtifactStatus.APPROVED
    assert calls["n"] == 2
    assert "kết" in calls["feedback"][1]
    assert not out.get("retry_feedback", {}).get("video_script")


def test_het_luot_van_loi_khong_duyet_im_lang(monkeypatch):
    bad = make_script(extra_narration="Các em lưu ý nhé.")
    out, calls = run_pipeline(monkeypatch, [bad])
    assert calls["n"] == 3
    assert out["artifacts_status"]["video_script"] == ArtifactStatus.PENDING_HUMAN_REVIEW
    assert out["video_script_markdown"] == bad  # bản nháp vẫn nằm để người duyệt tay
    assert any("từ cấm" in str(log.get("feedback", "")).lower() for log in out.get("review_logs", []))


def test_creator_loi_sinh_het_luot_la_failed(monkeypatch):
    from core.exceptions import GenerationError
    import agents.creator_agents as creator_agents

    def boom(st):
        raise GenerationError("rỗng")

    monkeypatch.setattr(creator_agents, "video_script_creator_agent", boom)
    monkeypatch.setattr(graph_module, "write_state_artifacts_to_disk", lambda s: {})
    monkeypatch.setattr(graph_module, "save_state_checkpoint", lambda s: None)
    monkeypatch.setattr(graph_module, "skip_if_locked", lambda s, a: False)
    out = graph_module.pipeline_video_script_production(base_state())
    assert out["artifacts_status"]["video_script"] == ArtifactStatus.FAILED
