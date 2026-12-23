"""Phân biệt bản nháp do pipeline ghi với bản đã có người sửa, để không bao giờ sinh đè công sức của người.

Mỗi lần ghi một phần, băm nội dung của các tệp phần đó được cất trong điểm lưu (`written_hashes`). Lượt sau: tệp khác băm là đã
sửa tay (giữ, chỉ kiểm lại); đúng băm là bản nháp của pipeline (được sinh lại, bản cũ chuyển vào `legacy/`); không có băm (điểm
lưu của bản trước) thì coi như đã sửa tay.
"""
from __future__ import annotations

import hashlib
import json
import shutil
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterator, List, Mapping

import openpyxl

from core.code_style import fence_language, normalize_code_fences
from core.course_layout import folder_name, to_long_path
from core.course_migration import LEGACY_DIR

LESSON_DRAFTS = ("html", "reading_questions", "quiz")
SESSION_DRAFTS = ("entrance_quiz", "exit_quiz")
_FOLDERS = {"html": ("reading",), "reading_questions": ("reading_questions",), "quiz": ("lesson_quiz", "practice_quiz"),
            "entrance_quiz": ("entrance_quiz",), "exit_quiz": ("exit_quiz",)}
_SUFFIXES = {"html": (".html", ".md"), "reading_questions": (".md",)}


def part_files(unit_dir: Path, part: str) -> Dict[str, Path]:
    """{đường dẫn tương đối: tệp} của một phần học liệu đang có trên đĩa; không gồm ảnh, tệp khóa của Excel và tệp đánh dấu."""
    suffixes = _SUFFIXES.get(part, (".json", ".md", ".xlsx"))
    found = {}
    for kind in _FOLDERS[part]:
        folder = to_long_path(Path(unit_dir) / folder_name(kind))
        for path in sorted(folder.iterdir()) if folder.is_dir() else ():
            if (path.is_file() and path.suffix in suffixes and not path.name.startswith("~$")
                    and not path.name.endswith(".needs_review.json") and path.name != "reading_questions.json"):
                found[f"{folder_name(kind)}/{path.name}"] = path
    return found


def _content(path: Path, tech_stack: str) -> bytes:
    """Nội dung để so: bỏ khác biệt mà chính pipeline tạo ra (xuống dòng, nhãn khối mã của bước chuẩn hóa, giờ lưu của xlsx)."""
    if path.suffix == ".xlsx":
        try:
            workbook = openpyxl.load_workbook(path)
            return json.dumps([[sheet.title, [[str(c.value), str(c.comment and c.comment.text), str(c.fill.fgColor.rgb), str(c.font.color and c.font.color.rgb)]
                                              for row in sheet.iter_rows() for c in row]] for sheet in workbook]).encode()
        except Exception:  # noqa: BLE001 - tệp lạ hoặc hỏng: so nguyên từng byte
            return path.read_bytes()
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8-sig").replace("\r\n", "\n")
    except UnicodeDecodeError:
        return raw
    if path.suffix == ".md":
        text = normalize_code_fences(text, fence_language(tech_stack))
    return text.encode()


def snapshot(unit_dir: Path, part: str, tech_stack: str) -> Dict[str, str]:
    return {rel: hashlib.sha256(_content(path, tech_stack)).hexdigest() for rel, path in part_files(unit_dir, part).items()}


def edited_files(unit_dir: Path, part: str, recorded: Mapping[str, str] | None, tech_stack: str) -> List[str]:
    """Các tệp khác với lần ghi cuối của pipeline; không có băm thì là mọi tệp đang có."""
    recorded = recorded or {}
    return [rel for rel, digest in snapshot(unit_dir, part, tech_stack).items() if recorded.get(rel) != digest]


@contextmanager
def replacing_draft(unit_dir: Path, part: str, recorded: Mapping[str, str] | None, tech_stack: str) -> Iterator[None]:
    """
    Bao quanh lệnh ghi bản mới. Bản đang có đúng là bản nháp `recorded` thì được chép vào `legacy/<thư mục>/` dưới tên chưa dùng;
    lệnh ghi hỏng (bản cũ còn nguyên tại chỗ) hoặc ghi lại đúng nội dung cũ thì bỏ bản chép.
    """
    copies: List[Path] = []
    before = snapshot(unit_dir, part, tech_stack) if recorded else {}
    if before and not edited_files(unit_dir, part, recorded, tech_stack):
        files = part_files(unit_dir, part)
        legacy, n = to_long_path(Path(unit_dir) / LEGACY_DIR), 1
        while any((legacy / _numbered(rel, n)).exists() for rel in files):
            n += 1
        for rel, path in files.items():
            target = legacy / _numbered(rel, n)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
            copies.append(target)
    try:
        yield
    except BaseException:
        _discard(copies)
        raise
    if copies and snapshot(unit_dir, part, tech_stack) == before:
        _discard(copies)
    elif copies:
        print(f"  [Bản nháp] Chuyển bản trước của {part} vào {copies[0].parent.relative_to(to_long_path(unit_dir)).as_posix()}/: "
              + ", ".join(c.name for c in copies))


def _numbered(rel: str, n: int) -> str:
    path = Path(rel)
    return rel if n == 1 else (path.parent / f"{path.stem}_{n}{path.suffix}").as_posix()


def _discard(copies: List[Path]) -> None:
    for copy in copies:
        copy.unlink()
    for folder in dict.fromkeys(p for c in copies for p in (c.parent, c.parent.parent)):
        if folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()


def edited_quiz_questions(unit_dir: Path, changed: List[str]) -> List[Dict[str, Any]]:
    """Câu hỏi của bộ quiz theo đúng tệp người dùng đã sửa (xlsx, rồi md, rồi json), để kiểm nội dung sẽ dùng thật."""
    from core.harness.gates.quiz import parse_quiz_md

    files = part_files(unit_dir, "quiz")
    for suffix in (".xlsx", ".md", ".json"):
        path = next((files[rel] for rel in changed if rel.endswith(suffix) and rel in files), None)
        if path is None:
            continue
        if suffix == ".xlsx":
            header, *rows = openpyxl.load_workbook(path, read_only=False).worksheets[0].iter_rows(values_only=True)
            return [{str(k): v for k, v in zip(header, row) if k and v not in (None, "")} for row in rows if any(row)]
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        if suffix == ".md":
            return [{"question": q.stem, "options": q.options, "correct_option": q.answer, "feedback": q.feedback} for q in parse_quiz_md(text)]
        return json.loads(text)
    return []
