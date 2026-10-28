"""Mã gộp bài đọc / slide theo buổi đã chết: đã xóa, và không còn nơi nào trong mã nguồn trỏ tới."""
from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

REMOVED_FILES = (
    "core/session_compilers.py",
    "core/validators/session_compiler_validator.py",
    "core/renderers/lecture/deck_renderer.py",
    "templates/html/slide_template.html",
)
DEAD_NAMES = (
    "compile_session_slides", "compile_session_html", "_build_session_reading_html",
    "deck_renderer", "slide_template.html", "sanitize_slide_text", "generate_session_deck_html",
    "session_compilers", "session_compiler_validator", "reading_all", "session_slides.html",
)
SCAN_DIRS = ("agents", "core", "cli", "app", "scripts", "templates", "skills")


@pytest.mark.parametrize("rel", REMOVED_FILES)
def test_dead_files_are_gone(rel):
    assert not (ROOT / rel).exists(), rel


def test_no_source_file_references_dead_names():
    hits = []
    for d in SCAN_DIRS:
        base = ROOT / d
        if not base.is_dir():
            continue
        for path in base.rglob("*"):
            if not path.is_file() or path.suffix not in {".py", ".j2", ".html", ".md", ".json", ".jinja2", ".ps1", ".js"}:
                continue
            if "__pycache__" in path.parts or "node_modules" in path.parts:
                continue
            if path.name == "sync_skill_package.py":  # liệt kê tệp mẫu cũ cần xóa khỏi gói
                continue
            if "session_reading_compiler" in path.parts:  # skill lưu trữ, chỉ để tham khảo cho người vận hành
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            for name in DEAD_NAMES:
                if re.search(re.escape(name), text):
                    hits.append(f"{path.relative_to(ROOT)}: {name}")
    assert not hits, hits


def test_lecture_package_still_imports_and_keeps_logo():
    from core.renderers import lecture

    assert lecture.LOGO_URL.startswith("https://")
    assert not hasattr(lecture, "generate_session_deck_html")
    assert not hasattr(lecture, "sanitize_slide_text")


def test_master_validator_registry_has_no_compiled_session():
    from core.validators.master_validator import VALIDATOR_REGISTRY, _ensure_validators_imported

    _ensure_validators_imported()
    assert "COMPILED_SESSION" not in VALIDATOR_REGISTRY
    assert "READING" in VALIDATOR_REGISTRY


def test_readme_no_longer_lists_session_reading_hub():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "reading_all" not in text
