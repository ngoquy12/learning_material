"""Script của skill bài đọc chạy được trên console Windows cp1252."""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "goi_ky_nang_hoc_lieu/skills/reading_generator/scripts"


def _run(script, *args):
    env = {k: v for k, v in os.environ.items() if k != "PYTHONUTF8"} | {"PYTHONIOENCODING": "cp1252"}
    return subprocess.run([sys.executable, str(SCRIPTS / script), *args], capture_output=True, env=env, cwd=ROOT)


def test_builder_help_prints_vietnamese():
    assert b"UnicodeEncodeError" not in _run("md_to_reading_html.py", "--help").stderr


def test_duration_report_prints_vietnamese(tmp_path):
    md = tmp_path / "reading.md"
    md.write_text("# Bài đọc\n\n## 1. Bài toán\n\nNội dung thử.\n", encoding="utf-8")
    assert b"UnicodeEncodeError" not in _run("dem_thoi_luong.py", str(md)).stderr
