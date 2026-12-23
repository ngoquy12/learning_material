"""Kiểm tra một bài đọc reading.html: chạy bộ kiểm tra có sẵn của dự án và thêm các kiểm tra mà nó chưa có.

  python goi_ky_nang_hoc_lieu/skills/reading_generator/scripts/check_reading.py reading.html --tech-stack javascript
         [--course-name "NodeJS"] [--title "Tên bài"] [--orientation] [--first-lesson] [--no-budget]

Bộ kiểm tra của dự án (core/validators/reading_validator.py): id section-1..section-5, Mục 3 có mã và ít nhất
3 ví dụ, emoji, từ cấm (core/harness/text_rules.py), khối "Yêu cầu bài toán", ngân sách từ/phút/khung chạy và cấu trúc KS26
(2 câu tự kiểm tra, "Học cùng AI", khối định hướng, Mục 3 và 4), tương thích
Pyodide với môn Python, định danh tiếng Anh, liên kết tham khảo thật.
Kiểm tra thêm (core/validators/reading_checks.py, cũng chạy ở reviewer của pipeline): href="#", nút thiếu type,
ảnh thiếu chú thích, lớp dark:, tiêu đề/nút viết hoa toàn bộ, thẻ ngoặc vuông kiểu [NOTE], chỗ giữ chỗ chưa kết xuất.

Script KHÔNG chạy mã trong bài và không đánh giá chất lượng sư phạm: phải tự chạy mọi ví dụ và mở trang trên
trình duyệt. Mã thoát 1 nếu có LỖI.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List

HERE = Path(__file__).resolve().parent
_REPO = next((p for p in [HERE, *HERE.parents] if (p / "core" / "harness" / "text_rules.py").exists()), None)
if _REPO is not None and str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))


def find_repo_root() -> Path:
    for parent in [HERE, *HERE.parents]:
        if (parent / "core" / "validators" / "reading_validator.py").exists():
            return parent
    raise SystemExit("Không tìm thấy core/validators/reading_validator.py: chạy script bên trong kho dự án.")


def extra_checks(html: str) -> tuple[List[str], List[str]]:
    """Kiểm tra bổ sung dùng chung với validator của pipeline và cổng harness (core/validators/reading_checks.py)."""
    from core.validators.reading_checks import extra_checks as _extra

    return _extra(html)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("html")
    parser.add_argument("--tech-stack", required=True, help="Công nghệ của môn (javascript, python, sql, git...)")
    parser.add_argument("--course-name", default="")
    parser.add_argument("--title", default="")
    parser.add_argument("--orientation", action="store_true", help="Bài định hướng Session 01")
    parser.add_argument("--first-lesson", action="store_true",
                        help="Lesson đầu môn (tự nhận khi trang có khối course-orientation)")
    parser.add_argument("--no-budget", action="store_true", help="Bỏ kiểm ngân sách từ, phút và khung chạy")
    args = parser.parse_args()

    root = find_repo_root()
    sys.path.insert(0, str(root))
    from core.validators.reading_validator import validate_reading_material
    from core.reading_budget import budget_findings, measure_html, section_budget_warnings
    from bs4 import BeautifulSoup

    html = Path(args.html).read_text(encoding="utf-8")
    first_lesson = args.first_lesson or BeautifulSoup(html, "html.parser").find(id="course-orientation") is not None
    metadata = {
        "tech_stack": args.tech_stack,
        "course_name": args.course_name,
        "lesson_title": args.title or Path(args.html).parent.parent.name,
        "is_orientation": args.orientation,
        "is_first_lesson": first_lesson,
        "enforce_word_budget": not args.no_budget,
        "enforce_ks26": True,
        "enforce_code_style": True,
        "enforce_extra_checks": False,  # script tự chạy kiểm bổ sung ở dưới, tránh báo hai lần
    }
    ok, validator_errors = validate_reading_material(html, metadata)
    errors = list(validator_errors)
    warnings: List[str] = []

    measure = measure_html(html)
    print(f"Số từ không tính mã: {measure.words}; thời lượng {measure.minutes:.1f} phút; {measure.sandboxes} khung chạy")
    if not args.no_budget:
        warnings += budget_findings(measure, first_lesson)[1]

    e, w = extra_checks(html)
    errors += e
    warnings += w
    warnings += section_budget_warnings(html)

    for msg in warnings:
        print("CẢNH BÁO", msg)
    for msg in errors:
        print("LỖI", msg)
    print(f"{len(errors)} lỗi, {len(warnings)} cảnh báo")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
