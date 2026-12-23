"""Sinh các tệp "cửa vào" để MỌI IDE và model dùng được skill của dự án.

Nguồn thật duy nhất:
  .agents/AGENTS.md        quy tắc chung của dự án
  goi_ky_nang_hoc_lieu/skills/*/SKILL.md   từng skill (frontmatter `name`, `description` làm danh mục)

Tệp sinh ra (không sửa tay, sửa nguồn rồi chạy lại script):
  AGENTS.md                                  Codex, Cursor, GitHub Copilot, Windsurf, Zed, Jules... đọc tệp này ở gốc repo
  CLAUDE.md                                  Claude Code (nạp AGENTS.md bằng cú pháp @import)
  GEMINI.md                                  Gemini CLI (nạp AGENTS.md bằng cú pháp @import)
  .github/copilot-instructions.md            GitHub Copilot (VS Code, JetBrains)
  .cursor/rules/hoc-lieu-rikkei.mdc          Cursor (luật luôn áp dụng)
  .claude/skills/<tên>/SKILL.md              Claude Code: mỗi skill là một Skill gọi được, trỏ về goi_ky_nang_hoc_lieu/skills/<tên>/SKILL.md

Dùng:
  python scripts/sync_agent_entrypoints.py          ghi lại các tệp sinh ra, xóa wrapper của skill không còn
  python scripts/sync_agent_entrypoints.py --check  chỉ so sánh; thoát 1 nếu lệch

Test `tests/test_agent_entrypoints_sync.py` gọi `find_differences()` nên quên chạy script sẽ làm test đỏ.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RULES = ROOT / ".agents" / "AGENTS.md"
SKILLS = ROOT / "goi_ky_nang_hoc_lieu" / "skills"
SKILLS_REL = "goi_ky_nang_hoc_lieu/skills"
CLAUDE_SKILLS = ROOT / ".claude" / "skills"

MARK = "<!-- TỆP SINH TỰ ĐỘNG bởi scripts/sync_agent_entrypoints.py. Không sửa tay: sửa .agents/AGENTS.md hoặc goi_ky_nang_hoc_lieu/skills/*/SKILL.md rồi chạy lại script. -->"
WRAPPER_MARK = "<!-- Wrapper sinh tự động bởi scripts/sync_agent_entrypoints.py; nguồn thật là goi_ky_nang_hoc_lieu/skills/{name}/SKILL.md. -->"


def _frontmatter(path: Path) -> dict[str, str]:
    """Đọc khối `---` đầu tệp SKILL.md (chỉ các dòng `key: value` một dòng)."""
    text = path.read_text(encoding="utf-8")
    m = re.match(r"\A---\r?\n(.*?)\r?\n---", text, re.S)
    out: dict[str, str] = {}
    if not m:
        return out
    for line in m.group(1).splitlines():
        k, sep, v = line.partition(":")
        if sep and k.strip() and not k.startswith(" "):
            out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def skills() -> list[tuple[str, str]]:
    """(tên thư mục, mô tả) của mọi skill có SKILL.md, sắp theo tên."""
    found = []
    for d in sorted(p for p in SKILLS.iterdir() if p.is_dir()):
        f = d / "SKILL.md"
        if f.is_file():
            fm = _frontmatter(f)
            found.append((d.name, fm.get("description", "").replace("|", "/")))
    return found


def _index() -> str:
    rows = ["| Skill | Dùng khi | Tệp cần đọc |", "|---|---|---|"]
    for name, desc in skills():
        rows.append(f"| `{name}` | {desc} | `{SKILLS_REL}/{name}/SKILL.md` |")
    return "\n".join(rows)


_HOW = """## Cách dùng skill (áp cho mọi IDE và model)

1. Trước khi tạo hoặc sửa học liệu, tìm skill khớp việc trong bảng "Danh mục skill" bên dưới.
2. Mở và làm đúng tệp `goi_ky_nang_hoc_lieu/skills/<tên>/SKILL.md` (đường dẫn tính từ gốc repo). Tài nguyên đi kèm (`reference/`, `scripts/`, `assets/`) nằm cạnh tệp đó; lệnh trong skill chạy từ gốc repo.
3. Chuẩn KS26 (`docs/ks26/`: chuẩn chung, hệ thiết kế, hồ sơ nhóm môn) áp cho mọi môn ở bài đọc, câu hỏi bài đọc, quiz lesson và quiz buổi. Skill của phần đợt 2, 3 còn ghi điều kiện riêng thì làm theo skill đó.
4. Nguồn thật DUY NHẤT của skill là `goi_ky_nang_hoc_lieu/skills/` (không còn thư mục `skills/` ở gốc). Các tệp cửa vào (AGENTS.md, CLAUDE.md, GEMINI.md, `.github/copilot-instructions.md`, `.cursor/rules/`, `.claude/skills/`) sinh bằng `python scripts/sync_agent_entrypoints.py`.
5. Kiểm chứng bằng các cổng của dự án (`python -m core.harness verify ...`) và script kiểm của từng skill; không báo xong khi chưa chạy kiểm."""


def render_agents() -> str:
    rules = RULES.read_text(encoding="utf-8").replace("\r\n", "\n").strip()
    return (f"{MARK}\n\n# Hướng dẫn cho agent và IDE: Rikkei Education Learning Material\n\n"
            f"Tệp này dùng chung cho mọi công cụ (Claude Code, Codex, Cursor, GitHub Copilot, Gemini CLI, Windsurf, Antigravity...).\n\n"
            f"{_HOW}\n\n## Danh mục skill\n\n{_index()}\n\n---\n\n"
            f"<!-- Phần dưới chép nguyên văn từ .agents/AGENTS.md -->\n\n{rules}\n")


def render_pointer(tool: str, importer: str | None) -> str:
    body = (f"{MARK}\n\n# Hướng dẫn cho {tool}\n\n"
            "Quy tắc dự án và danh mục skill nằm ở `AGENTS.md` ở gốc repo (nguồn: `.agents/AGENTS.md`, `goi_ky_nang_hoc_lieu/skills/*/SKILL.md`). "
            "Trước khi tạo hoặc sửa học liệu, đọc `AGENTS.md`, chọn skill phù hợp rồi làm đúng `goi_ky_nang_hoc_lieu/skills/<tên>/SKILL.md`.\n")
    if importer:
        body += f"\n{importer}\n"
    else:
        body += f"\n{_HOW}\n\n## Danh mục skill\n\n{_index()}\n"
    return body


def render_cursor() -> str:
    head = ("---\ndescription: Quy tắc tạo học liệu Rikkei Education và danh mục skill (nguồn goi_ky_nang_hoc_lieu/skills/*/SKILL.md)\n"
            "globs:\nalwaysApply: true\n---\n")
    return head + render_pointer("Cursor", None)


def wrapper_name(name: str) -> str:
    """Tên Skill của Claude Code chỉ nhận chữ thường, số và gạch ngang: đổi `_` thành `-`."""
    return name.replace("_", "-").lower()


def render_wrapper(name: str, desc: str) -> str:
    d = desc if len(desc) <= 1000 else desc[:997] + "..."
    d = d.replace('"', "'")
    return (f"---\nname: {wrapper_name(name)}\ndescription: \"{d}\"\n---\n\n{WRAPPER_MARK.format(name=name)}\n\n"
            f"Đọc và làm đúng toàn bộ tệp `{SKILLS_REL}/{name}/SKILL.md` (tính từ gốc repo); đó là nguồn thật của skill này. "
            f"Tài nguyên đi kèm (`reference/`, `scripts/`, `assets/`) nằm trong `{SKILLS_REL}/{name}/`; chạy mọi lệnh từ gốc repo.\n")


def planned() -> dict[Path, str]:
    files = {
        ROOT / "AGENTS.md": render_agents(),
        ROOT / "CLAUDE.md": render_pointer("Claude Code", "@AGENTS.md"),
        ROOT / "GEMINI.md": render_pointer("Gemini CLI", "@./AGENTS.md"),
        ROOT / ".github" / "copilot-instructions.md": render_pointer("GitHub Copilot", None),
        ROOT / ".cursor" / "rules" / "hoc-lieu-rikkei.mdc": render_cursor(),
    }
    for name, desc in skills():
        files[CLAUDE_SKILLS / wrapper_name(name) / "SKILL.md"] = render_wrapper(name, desc)
    return files


def _norm(s: str) -> str:
    return s.replace("\r\n", "\n")


def _stale_wrappers() -> list[Path]:
    """Wrapper do script sinh mà skill nguồn không còn (chỉ đụng wrapper có dấu của script)."""
    keep = {wrapper_name(name) for name, _ in skills()}
    out = []
    if CLAUDE_SKILLS.is_dir():
        for d in CLAUDE_SKILLS.iterdir():
            f = d / "SKILL.md"
            if d.is_dir() and d.name not in keep and f.is_file() and "sync_agent_entrypoints.py" in f.read_text(encoding="utf-8"):
                out.append(f)
    return out


def find_differences() -> list[str]:
    problems = []
    for path, text in planned().items():
        shown = path.relative_to(ROOT).as_posix()
        if not path.is_file():
            problems.append(f"thiếu: {shown}")
        elif _norm(path.read_text(encoding="utf-8")) != _norm(text):
            problems.append(f"lệch nguồn: {shown}")
    for f in _stale_wrappers():
        problems.append(f"thừa (skill không còn): {f.relative_to(ROOT).as_posix()}")
    return problems


def sync() -> list[str]:
    done = []
    for path, text in planned().items():
        if path.is_file() and _norm(path.read_text(encoding="utf-8")) == _norm(text):
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        done.append(f"ghi {path.relative_to(ROOT).as_posix()}")
    for f in _stale_wrappers():
        f.unlink()
        if not any(f.parent.iterdir()):
            f.parent.rmdir()
        done.append(f"xóa {f.relative_to(ROOT).as_posix()}")
    return done


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Sinh AGENTS.md, CLAUDE.md, GEMINI.md, Copilot, Cursor và wrapper skill từ nguồn.")
    ap.add_argument("--check", action="store_true", help="chỉ kiểm tra; thoát 1 nếu lệch")
    args = ap.parse_args(argv)
    if args.check:
        problems = find_differences()
        for p in problems:
            print(p)
        print("Tệp cửa vào đã đồng bộ." if not problems else f"Lệch nguồn: {len(problems)} mục.")
        return 1 if problems else 0
    done = sync()
    for d in done:
        print(d)
    print(f"Đã đồng bộ tệp cửa vào ({len(done)} thay đổi).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
