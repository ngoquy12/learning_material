"""Chuyển thư mục một môn sang tên KS26.

    python scripts/migrate_course_to_ks26.py "<thư mục môn>" [--apply | --undo]

Không có cờ: chỉ in việc sẽ làm, không đổi gì. `--apply` thực hiện và ghi nhật ký
`.ks26_migration.json` trong thư mục môn; `--undo` trả mọi tệp về chỗ cũ theo nhật ký.
Mã thoát 0 đạt, 1 có xung đột hoặc lỗi.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.course_layout import to_long_path  # noqa: E402
from core.course_migration import (  # noqa: E402
    apply_migration,
    plan_migration,
    undo_migration,
)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("course_dir", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--undo", action="store_true")
    args = parser.parse_args(argv)
    course_dir = args.course_dir

    if not to_long_path(course_dir).is_dir():
        print(f"Lỗi: không có thư mục {course_dir}")
        return 1
    try:
        if args.undo:
            print(f"Đã trả {undo_migration(course_dir)} tệp về chỗ cũ.")
            return 0
        plan = plan_migration(course_dir)
        for move in plan.moves:
            print(f"{move.source.relative_to(course_dir).as_posix()} -> {move.target.relative_to(course_dir).as_posix()}")
        for note in plan.notes:
            print(f"Ghi chú: {note}")
        for conflict in plan.conflicts:
            print(f"Xung đột: {conflict}")
        if plan.conflicts:
            print(f"{len(plan.conflicts)} xung đột, chưa đổi gì. Hãy xử lý rồi chạy lại.")
            return 1
        if not args.apply:
            print(f"{len(plan.moves)} tệp sẽ được chuyển. Thêm --apply để thực hiện.")
            return 0
        journal = apply_migration(course_dir, plan)
        print(f"Đã chuyển {len(plan.moves)} tệp. Nhật ký: {journal}")
        return 0
    except (OSError, ValueError) as exc:
        print(f"Lỗi: {exc}")
        if args.apply:
            print("Nếu đã chuyển dở dang, chạy lại với --undo để trả về chỗ cũ.")
        return 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # console Windows mặc định không in được tiếng Việt
    sys.exit(main())
