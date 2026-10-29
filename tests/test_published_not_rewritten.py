"""Lesson/session đã PUBLISHED nạp từ checkpoint không được ghi lại tài nguyên ra đĩa (bản sửa đúng chỗ trên đĩa phải còn)."""
import re
from pathlib import Path

SRC = (Path(__file__).resolve().parent.parent / "cli" / "commands" / "workflow_cmd.py").read_text(encoding="utf-8")


def test_moi_lan_nap_ban_da_xuat_ban_deu_bo_qua_ghi_dia():
    loads = SRC.count("is already PUBLISHED.")
    assert loads == 3
    assert SRC.count("loaded_published = True") + SRC.count("loaded_published = any(") == loads
    # mọi lời gọi ghi đĩa ngay sau khi nạp checkpoint đều nằm trong nhánh else của `if loaded_published`
    for m in re.finditer(r"\n(\s*)written = write_state_artifacts_to_disk\(final_state", SRC):
        before = SRC[: m.start()].rstrip().splitlines()[-1].strip()
        assert before == "else:", before
