"""Đồng bộ gói kỹ năng `goi_ky_nang_hoc_lieu/` từ nguồn thật của dự án.

Gói chỉ là BẢN SAO để mang đi dùng riêng; nguồn thật là:
  skills/                                 -> goi_ky_nang_hoc_lieu/skills/     (cả cây thư mục, bản sao y hệt)
  .agents/AGENTS.md                       -> goi_ky_nang_hoc_lieu/chuan/AGENTS.md
  docs/{TIEU_CHUAN_BAI_DOC,HUONG_DAN_SU_DUNG,quy_chuan_chi_tiet}.md -> goi_ky_nang_hoc_lieu/chuan/
  templates/html/{reading.html,reading_master.html.j2,classroom_lecture.html.j2} -> goi_ky_nang_hoc_lieu/mau/

Dùng:
  python scripts/sync_skill_package.py          chép nguồn đè lên gói, xóa tệp thừa trong gói
  python scripts/sync_skill_package.py --check  chỉ so sánh; thoát 1 nếu gói lệch nguồn

Test `tests/test_skill_package_sync.py` gọi `find_differences()` nên gói lệch nguồn sẽ làm test đỏ.
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "goi_ky_nang_hoc_lieu"

SKILLS_SRC = ROOT / "skills"
SKILLS_DST = PACKAGE / "skills"

# (nguồn, đích) từng tệp lẻ.
FILE_PAIRS: tuple[tuple[Path, Path], ...] = (
    (ROOT / ".agents" / "AGENTS.md", PACKAGE / "chuan" / "AGENTS.md"),
    *((ROOT / "docs" / name, PACKAGE / "chuan" / name)
      for name in ("TIEU_CHUAN_BAI_DOC.md", "HUONG_DAN_SU_DUNG.md", "quy_chuan_chi_tiet.md")),
    *((ROOT / "templates" / "html" / name, PACKAGE / "mau" / name)
      for name in ("reading.html", "reading_master.html.j2", "classroom_lecture.html.j2")),
)
# Tệp mẫu đã bị xóa khỏi nguồn: gói không được giữ lại.
OBSOLETE: tuple[Path, ...] = (PACKAGE / "mau" / "slide_template.html",)

_SKIP_PARTS = {"__pycache__", ".pytest_cache"}


def _tree(base: Path) -> dict[str, Path]:
    if not base.is_dir():
        return {}
    return {
        p.relative_to(base).as_posix(): p
        for p in sorted(base.rglob("*"))
        if p.is_file() and not (_SKIP_PARTS & set(p.relative_to(base).parts)) and p.suffix != ".pyc"
    }


def _same(a: Path, b: Path) -> bool:
    """Giống nhau theo nội dung, bỏ qua khác biệt CRLF/LF do cấu hình git của từng máy."""
    return a.read_bytes().replace(b"\r\n", b"\n") == b.read_bytes().replace(b"\r\n", b"\n")


def planned_pairs() -> list[tuple[Path, Path]]:
    pairs = [(src, SKILLS_DST / rel) for rel, src in _tree(SKILLS_SRC).items()]
    pairs += list(FILE_PAIRS)
    return pairs


def find_differences() -> list[str]:
    """Danh sách mô tả chỗ gói lệch nguồn (rỗng nghĩa là gói đã đồng bộ)."""
    problems: list[str] = []
    for src, dst in planned_pairs():
        shown = dst.relative_to(ROOT).as_posix()
        if not src.is_file():
            problems.append(f"thiếu nguồn: {src.relative_to(ROOT).as_posix()}")
        elif not dst.is_file():
            problems.append(f"gói thiếu: {shown}")
        elif not _same(src, dst):
            problems.append(f"gói lệch nguồn: {shown}")
    wanted = {rel for rel in _tree(SKILLS_SRC)}
    for rel in _tree(SKILLS_DST):
        if rel not in wanted:
            problems.append(f"gói thừa (nguồn không còn): goi_ky_nang_hoc_lieu/skills/{rel}")
    for path in OBSOLETE:
        if path.exists():
            problems.append(f"gói thừa (nguồn không còn): {path.relative_to(ROOT).as_posix()}")
    return problems


def sync() -> list[str]:
    """Chép nguồn đè lên gói, xóa tệp thừa; trả danh sách việc đã làm."""
    done: list[str] = []
    for src, dst in planned_pairs():
        if not src.is_file():
            continue
        if dst.is_file() and _same(src, dst):
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        done.append(f"chép {dst.relative_to(ROOT).as_posix()}")
    wanted = set(_tree(SKILLS_SRC))
    for rel, path in _tree(SKILLS_DST).items():
        if rel not in wanted:
            path.unlink()
            done.append(f"xóa {path.relative_to(ROOT).as_posix()}")
    for path in OBSOLETE:
        if path.exists():
            path.unlink()
            done.append(f"xóa {path.relative_to(ROOT).as_posix()}")
    # Dọn thư mục rỗng sót lại trong gói skills.
    for d in sorted((p for p in SKILLS_DST.rglob("*") if p.is_dir()), reverse=True):
        if not any(d.iterdir()):
            d.rmdir()
    return done


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Đồng bộ gói goi_ky_nang_hoc_lieu từ skills/ và các tài liệu chuẩn.")
    parser.add_argument("--check", action="store_true", help="chỉ kiểm tra, không ghi; thoát 1 nếu gói lệch nguồn")
    args = parser.parse_args(argv)
    if args.check:
        problems = find_differences()
        for line in problems:
            print(line)
        print("Gói đã đồng bộ." if not problems else f"Gói lệch nguồn: {len(problems)} mục.")
        return 1 if problems else 0
    done = sync()
    for line in done:
        print(line)
    print(f"Đã đồng bộ gói ({len(done)} thay đổi).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
