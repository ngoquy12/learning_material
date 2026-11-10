"""Bộ chấm cũ nhường quyền cho cổng slide_pptx: không thể PASSED 100/100 khi deck có lỗi hoặc chưa đo được."""
import copy
import json
from pathlib import Path

from core.renderers.pptx.deck_engine import build_deck

REPO = Path(__file__).resolve().parent.parent
EXAMPLE = REPO / "goi_ky_nang_hoc_lieu" / "skills" / "slide_deck" / "reference" / "example_slides.json"


def build_deck_dir(tmp_path, mutate=None):
    slides = copy.deepcopy(json.loads(EXAMPLE.read_text(encoding="utf-8"))["slides"])
    if mutate:
        mutate(slides)
    folder = tmp_path / "Slide bài giảng"
    folder.mkdir()
    build_deck(slides_data=slides, output_pptx_path=folder / "Slide_Bai_Giang_Session_01.pptx")
    (folder / "outline_bai_giang.md").write_text("# Outline Bài Giảng: Thử\n" + "nội dung dài\n" * 40, encoding="utf-8")
    return folder


def test_bo_cham_dung_cong_khong_cho_passed_khi_deck_co_loi(tmp_path):
    from agents.reviewers.slide_deck_reviewer import review_session_slide_deck

    def banned(slides):
        slides[4]["notes"] = "Hãy cùng xem luồng này nhé. Câu hai. Câu ba. [~3 phút]"

    folder = build_deck_dir(tmp_path, banned)
    result = review_session_slide_deck(folder, render=False)
    assert result["status"] == "REJECTED" and result["score"] == 0
    assert any("nhé" in e for e in result["errors"])


def test_deck_mau_sach_qua_cong_duoc_passed(tmp_path):
    from agents.reviewers.slide_deck_reviewer import review_session_slide_deck

    result = review_session_slide_deck(build_deck_dir(tmp_path), render=False)
    assert result["status"] == "PASSED", result["errors"]
    assert result["score"] == 100 and result["total_slides"] == 15


def test_bo_cham_khong_bao_passed_khi_chua_do_duoc(tmp_path, monkeypatch):
    import importlib

    from core.harness.findings import GateResult

    reviewer = importlib.import_module("agents.reviewers.slide_deck_reviewer")  # `agents.reviewers` đã xuất bản thể hiện cùng tên

    folder = build_deck_dir(tmp_path)

    def skipped(path, opts):
        return GateResult(kind="slide_pptx", path=str(path), gate="slide_pptx", skipped_reason="Không có PowerPoint", detail={"slides": 15})

    monkeypatch.setattr(reviewer, "check_slide_pptx", skipped)
    result = reviewer.review_session_slide_deck(folder)
    assert result["status"] == "UNVERIFIED" and result["score"] is None
    assert any("PowerPoint" in w for w in result["warnings"])
