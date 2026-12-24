"""PM nhỏ dựng bằng openpyxl cho các test của `init --pm`, `next`, `review`."""
from __future__ import annotations

from pathlib import Path

import openpyxl
import yaml

HEADERS = ["Session", "Loại Session", "Mã Session", "Tên tiêu đề Session", "Tên Lesson", "Chi tiết", "Kết quả mong đợi",
           "Phạm vi CẤM", "Phạm vi ĐÃ HỌC", "Tech stack"]


def row(session, kind, title, lesson="", details="", out="", forbidden="", allowed="", tech="Python 3.12"):
    return [session, kind, "", title, lesson, details, out, forbidden, allowed, tech]


def theory(number, title, lessons=2, **over):
    rows = []
    for n in range(1, lessons + 1):
        cells = {"details": f"Chi tiết {number}.{n}", "out": f"Làm được {number}.{n}", "forbidden": f"Cấm {number}.{n}",
                 "allowed": f"Đã học {number}.{n}", **over}
        rows.append(row(f"Session {number:02d}" if n == 1 else "", "Lý thuyết" if n == 1 else "", title if n == 1 else "",
                        f"Lesson {n:02d}: Bài {number}.{n}", **cells))
    return rows


STANDARD = [row("Session 01", "Orientation", "Định hướng khóa học", "Lesson 01: Lộ trình", "Lộ trình", "Nắm lộ trình"),
            *theory(2, "Biến"), row("Session 03", "Thực hành", "Thực hành biến"), *theory(4, "Rẽ nhánh")]


def write_pm(path: Path, rows=STANDARD) -> Path:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "PM"
    ws.append(HEADERS)
    for r in rows:
        ws.append(r)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return path


def write_ptit_pm(path: Path) -> Path:
    wb = openpyxl.Workbook()
    wb.active.title = "Khung"
    ws = wb.create_sheet("Chương trình đào tạo chi tiết")
    ws.append(["Môn"])
    ws.append([])
    ws.append(["STT", "Hình thức học", "", "", "Tên session", "Lesson", "Tên lesson", "Ghi chú"])
    for r in ([1, "Lý thuyết", "", "", "Làm quen", 1, "Cài đặt"], ["", "", "", "", "", 2, "Chạy chương trình"],
              [2, "Thực hành", "", "", "Luyện tập"], [3, "Lý thuyết", "", "", "Biến", 1, "Khai báo biến"]):
        ws.append(r)
    wb.save(path)
    return path


def fill_titles(spec_path: Path) -> dict:
    """Điền title_en như agent làm ở bước đầu."""
    data = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
    for s in data["sessions"]:
        s["title_en"] = f"Topic {s['id'][-2:]}"
        for l in s.get("lessons", []):
            l["title_en"] = f"Part {l['id'][-2:]}"
    spec_path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return data
