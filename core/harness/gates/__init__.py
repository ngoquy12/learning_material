"""Đăng ký các cổng kiểm chứng: GATES[kind] = check_<kind>(path, opts) -> GateResult."""
from __future__ import annotations

from typing import Callable

GATES: dict[str, Callable] = {}

from core.harness.gates.reading import check_reading  # noqa: E402

GATES["reading"] = check_reading

from core.harness.gates import quiz  # noqa: E402,F401  (dang ky quiz_lesson, quiz_session)
from core.harness.gates import lab, exercise  # noqa: E402,F401  (dang ky lab, exercise)

from core.harness.gates import slide_pptx, slide_html  # noqa: E402,F401  (dang ky slide_pptx, slide_html)

from core.harness.gates import reading_questions  # noqa: E402,F401  (dang ky reading_questions)

from core.harness.gates import mini_project  # noqa: E402,F401  (dang ky mini_project)
