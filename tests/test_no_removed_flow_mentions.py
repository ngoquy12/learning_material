"""Chặn việc vô tình thêm lại luồng tài nguyên đã gỡ (từ khóa nằm trong mã, prompt, skill, tài liệu, tên tệp).

Các từ khóa được ghép từ nhiều mảnh ở runtime để chính tệp này không chứa nguyên cụm từ khóa.
"""
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

_A = "mi" + "nd"
_B = "ma" + "p"
_MARK = "mar" + "k"
_PARTS = [
    _A + r"[ _-]?" + _B,
    "s" + "o" + r"[ _]d" + "o" + r"[ _]t" + "u" + r"[ _]d" + "uy",
    "s" + "ơ" + " đ" + "ồ" + " t" + "ư" + " d" + "uy",
    "x" + _A,
    _MARK + _B,
]
FORBIDDEN = re.compile("|".join(_PARTS), re.IGNORECASE)
FILENAME_FORBIDDEN = re.compile("|".join([_A, "x" + _A, "tu_d" + "uy", "t" + "ư d" + "uy"]), re.IGNORECASE)

# Tệp nhị phân (mẫu PPTX, PDF, XLSX, DOCX) không thuộc phạm vi quét văn bản.
_TEXT_SUFFIXES = {
    ".py", ".md", ".j2", ".yaml", ".yml", ".json", ".txt", ".toml", ".cfg", ".ini", ".html", ".css", ".js",
    ".jsx", ".ts", ".tsx", ".csv", ".sh", ".bat", ".ps1",
}


def _tracked_files():
    try:
        out = subprocess.run(
            ["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        return None
    return [p for p in out.decode("utf-8").split("\0") if p]


class TestKhongConNhacLuongDaGo(unittest.TestCase):
    def setUp(self):
        self.files = _tracked_files()
        if self.files is None:
            self.skipTest("Không chạy được git ls-files")

    def test_ten_tep_khong_chua_tu_khoa(self):
        bad = [f for f in self.files if FILENAME_FORBIDDEN.search(f)]
        self.assertEqual(bad, [], f"Tên tệp còn chứa từ khóa của luồng đã gỡ: {bad}")

    def test_noi_dung_tep_khong_chua_tu_khoa(self):
        bad = []
        for rel in self.files:
            path = ROOT / rel
            if path.suffix.lower() not in _TEXT_SUFFIXES or not path.is_file():
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            m = FORBIDDEN.search(text)
            if m:
                line = text.count("\n", 0, m.start()) + 1
                bad.append(f"{rel}:{line}")
        self.assertEqual(bad, [], f"Nội dung còn nhắc luồng đã gỡ: {bad[:20]}")

    def test_khong_con_bai_tap_so_17(self):
        """Bộ bài tập của một buổi là 15 bài theo cấp độ + bài 16 tổng hợp trên lớp."""
        from agents.creators.homework_creator import LEVEL_PREFIXES

        self.assertEqual(max(LEVEL_PREFIXES), 16)
        self.assertNotIn(17, LEVEL_PREFIXES)


if __name__ == "__main__":
    unittest.main()
