"""Soát ảnh minh họa bài đọc của một session và sinh lại đúng những ảnh không đạt (có chữ, là biểu đồ, không phải cảnh).

    python scripts/regen_scene_images.py "<thư mục session>" [--check-only]

Cảnh lấy từ đoạn mở đầu Mục 1 của bài đọc. Ảnh cũ được chép vào storage/archive/anh_cu/ trước khi thay, và chỉ bị thay khi ảnh mới
đạt (core/image_check.py). `--check-only` chỉ báo ảnh nào không đạt.
"""
from __future__ import annotations

import argparse
import shutil
import sys
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))


def section1_scene(reading_html: str, max_chars: int = 500) -> str:
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(reading_html, "html.parser")
    heading = soup.find("h2")
    para = heading.find_next("p") if heading else soup.find("p")
    return (para.get_text(" ", strip=True) if para else "")[:max_chars]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("session_dir")
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args(argv)

    from dotenv import load_dotenv
    load_dotenv(REPO / ".env")
    from core.course_layout import folder_name
    from core.image_check import _default_inspector, generate_checked_image, image_problems

    session = Path(args.session_dir)
    archive = REPO / "storage" / "archive" / "anh_cu" / f"{session.name}_{datetime.now():%Y%m%d_%H%M%S}"
    bad = 0
    for lesson in sorted(session.glob("Lesson*")):
        reading = lesson / folder_name("reading") / "reading.html"
        images = sorted((lesson / folder_name("reading") / "images").glob("scene_*.png")) if reading.is_file() else []
        for image in images:
            problems = image_problems(_default_inspector(image))
            if not problems:
                print(f"{lesson.name[:9]} {image.name}: đạt")
                continue
            bad += 1
            print(f"{lesson.name[:9]} {image.name}: không đạt ({'; '.join(problems)})")
            if args.check_only:
                continue
            archive.mkdir(parents=True, exist_ok=True)
            shutil.copy(image, archive / f"{lesson.name[:9].replace(' ', '')}_{image.name}")
            result = generate_checked_image(section1_scene(reading.read_text(encoding="utf-8")), image)
            print(f"    sinh lại: {'đạt' if result['ok'] else 'chưa đạt'} sau {result['attempts']} lần {result['problems'] or ''}")
    print(f"Ảnh không đạt: {bad}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
