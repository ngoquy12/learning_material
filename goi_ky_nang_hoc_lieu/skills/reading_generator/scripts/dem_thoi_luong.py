"""Ước lượng thời gian đọc một bài đọc KS26 từ reading.md (docs/ks26/KS26_AI_FIRST.md mục 1A).

    python dem_thoi_luong.py <reading.md> [<reading.md> ...] [--first]

Cách đếm (chốt 2026-11-05):
  - Từ văn bản: mọi cụm có chữ hoặc số, KHÔNG tính khối mã (```...```), khối kết quả, chú thích HTML,
    đường dẫn URL và ký hiệu Markdown. Bảng, tiêu đề, câu tự kiểm tra, khối "Học cùng AI" có tính.
  - Dòng mã: dòng không trống trong các khối mã (khung chạy, mã tĩnh, mã sai, lệnh terminal, cấu hình,
    kết quả ghi lại); không tính khối kết quả `text`.
  - Dòng công thức (hồ sơ toan_du_lieu): mỗi dòng không trống trong khối công thức hiển thị `$$ ... $$`
    tính như một dòng mã; khối công thức không tính vào số từ văn bản.
  - Thời gian ước lượng (sinh viên trung bình):
        từ văn bản / 150  +  dòng mã / 20  +  0,5 phút × số khung chạy  +  2 phút mô phỏng
  - Tiêu chí chính: thời gian ước lượng ≤ 15 phút (lesson đầu môn, có khối định hướng: ≤ 16 phút).
  - Văn bản: mục tiêu 1.000-1.300 từ, trần 1.400 (lesson đầu môn: trần 1.700). Tối đa 3 khung chạy, 1 mô phỏng.
Công thức và giới hạn nằm ở core/reading_budget.py (dùng chung với validator và cổng harness). Dưới 1.000 từ
là cảnh báo, dưới 600 từ là lỗi. Thoát mã 1 nếu có bài vi phạm giới hạn.
"""
import sys
from dataclasses import astuple
from pathlib import Path

HERE = Path(__file__).resolve().parent
_REPO = next((p for p in [HERE, *HERE.parents] if (p / "core" / "reading_budget.py").exists()), None)
if _REPO is not None and str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from core.reading_budget import budget_findings, measure_markdown  # noqa: E402


def measure(md: str):
    """(từ văn bản, dòng mã, số khung chạy, có mô phỏng, phút ước lượng)."""
    return astuple(measure_markdown(md))


def main():
    if hasattr(sys.stdout, "reconfigure"):  # console Windows cp1252 không in được tiếng Việt
        sys.stdout.reconfigure(encoding="utf-8")
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    first = "--first" in sys.argv
    bad = 0
    for p in args:
        m = measure_markdown(Path(p).read_text(encoding="utf-8"))
        errors, warnings = budget_findings(m, first)
        bad += bool(errors)
        verdict = "VƯỢT: " + "; ".join(errors) if errors else "ĐẠT"
        if warnings:
            verdict += " (cảnh báo: " + "; ".join(warnings) + ")"
        print(f"{m.words:5d} từ | {m.code_lines:3d} dòng mã | {m.sandboxes} khung chạy | "
              f"mô phỏng {'có' if m.has_simulator else 'không'} | ~{m.minutes:4.1f} phút | {verdict} | {p}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
