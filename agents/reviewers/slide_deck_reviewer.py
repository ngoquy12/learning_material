"""
agents/reviewers/slide_deck_reviewer.py
Nghiệm thu thư mục "Slide bài giảng" bằng cổng harness `slide_pptx` (thẩm quyền duy nhất về chất lượng slide).

Bộ chấm cũ cho PASSED 100/100 chỉ cần có tệp và XML hợp lệ, bỏ qua từ cấm, emoji, ghi chú, chữ tràn. Bản này giữ phần
kiểm tệp (đề cương, pptx) và XML, rồi gọi cổng; trạng thái PASSED chỉ có khi cổng đạt và đã đo được.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional, Union

from core.harness.gates.slide_pptx import check_slide_pptx
from core.harness.options import VerifyOptions
from core.renderers.pptx.slide_validator import validate_pptx_file


class SlideDeckReviewerAgent:
    """Reviewer cho bộ slide (.pptx) và đề cương; kết quả lấy từ cổng slide_pptx."""

    def review_slide_deck(
        self,
        slide_deck_dir: Union[str, Path],
        session_title: Optional[str] = None,
        render: bool = True,
    ) -> Dict[str, Any]:
        dir_path = Path(slide_deck_dir)
        if not dir_path.exists() or not dir_path.is_dir():
            return {
                "status": "REJECTED",
                "score": 0,
                "feedback": f"Thư mục Slide bài giảng không tồn tại: {slide_deck_dir}",
                "errors": [f"Thư mục không tồn tại: {slide_deck_dir}"],
                "warnings": [],
            }

        errors: list[str] = []
        warnings: list[str] = []

        outline_file = dir_path / "outline_bai_giang.md"
        if not outline_file.exists():
            errors.append("Thiếu file đề cương bài giảng: outline_bai_giang.md")
        elif outline_file.stat().st_size < 300:
            errors.append("File outline_bai_giang.md quá ngắn hoặc rỗng")

        pptx_files = sorted(dir_path.glob("*.pptx"))
        target_pptx = pptx_files[0] if pptx_files else None
        if target_pptx is None:
            errors.append("Không tìm thấy file trình chiếu PowerPoint (.pptx) trong thư mục Slide bài giảng")
        elif target_pptx.stat().st_size < 10000:
            errors.append(f"File PPTX {target_pptx.name} có dung lượng bất thường (<10KB)")

        total_slides = 0
        skipped_reason = ""
        if target_pptx is not None:
            xml = validate_pptx_file(target_pptx)
            total_slides = xml.get("total_slides", 0)
            if not xml.get("passed", True):
                errors.extend(xml.get("errors", []))
            warnings.extend(xml.get("warnings", []))

            gate = check_slide_pptx(target_pptx, VerifyOptions(render=render))
            total_slides = gate.detail.get("slides", total_slides) or total_slides
            for finding in gate.findings:
                (errors if finding.severity == "error" else warnings).append(finding.message)
            skipped_reason = gate.skipped_reason

        if errors:
            status, score = "REJECTED", 0
            feedback = "Cần điều chỉnh các lỗi: " + "; ".join(errors)
        elif skipped_reason:
            status, score = "UNVERIFIED", None
            feedback = f"Chưa đo đầy đủ nên chưa thể coi là đạt: {skipped_reason}"
            warnings.append(skipped_reason)
        else:
            status, score = "PASSED", 100
            feedback = "Cổng slide_pptx đạt: không có lỗi."

        return {
            "status": status,
            "score": score,
            "total_slides": total_slides,
            "errors": errors,
            "warnings": warnings,
            "feedback": feedback,
        }


slide_deck_reviewer = SlideDeckReviewerAgent()


def review_session_slide_deck(
    slide_deck_dir: Union[str, Path],
    session_title: Optional[str] = None,
    render: bool = True,
) -> Dict[str, Any]:
    """Functional entrypoint for reviewing session slide deck."""
    return slide_deck_reviewer.review_slide_deck(
        slide_deck_dir=slide_deck_dir,
        session_title=session_title,
        render=render,
    )
