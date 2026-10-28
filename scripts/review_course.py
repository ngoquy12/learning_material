"""Gom kết quả cổng harness của CẢ MÔN thành một báo cáo markdown (bảng session x loại tài nguyên).

    python scripts/review_course.py "output/pms/<môn>" [--runtime] [--out báo_cáo.md] [--no-run]

Mỗi thư mục `Session NN ...` được kiểm riêng bằng `python -m core.harness verify <thư mục> --json` (một session lỗi hay
quá thời gian không làm mất kết quả các session khác). Báo cáo có: bảng pass/fail/skip theo loại, các thông báo lỗi
phổ biến nhất (đã bỏ phần số thay đổi để gom nhóm), danh sách tệp `can_duyet_tay.md` / `*.needs_review.json`.
Không gọi mô hình, chỉ đọc kết quả đã sinh. `--no-run` bỏ bước kiểm (dùng cho test).
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

REPO = Path(__file__).resolve().parent.parent
SESSION_TIMEOUT_S = 1800


def session_dirs(course_dir: Path) -> List[Path]:
    return sorted(p for p in Path(course_dir).iterdir() if p.is_dir() and re.match(r"^Session\s*\d+", p.name))


def _has_error(result: dict) -> bool:
    return any(f.get("severity") == "error" for f in result.get("findings", []))


def summarize(per_session: Dict[str, List[dict]]) -> Dict[str, Dict[str, str]]:
    """{session: {loại: 'pass' | 'fail' | 'fail k/n' | 'skip' | 'chưa có cổng'}}."""
    table: Dict[str, Dict[str, str]] = {}
    for session, results in per_session.items():
        by_kind: Dict[str, List[dict]] = collections.defaultdict(list)
        for r in results:
            by_kind[r.get("kind", "?")].append(r)
        row: Dict[str, str] = {}
        for kind, rs in sorted(by_kind.items()):
            if kind == "unknown":
                row[kind] = "chưa có cổng"
                continue
            fails = sum(1 for r in rs if not r.get("skipped_reason") and _has_error(r))
            skips = sum(1 for r in rs if r.get("skipped_reason"))
            if skips == len(rs):
                row[kind] = "skip"
            elif fails == 0:
                row[kind] = "pass"
            elif len(rs) == 1:
                row[kind] = "fail"
            else:
                row[kind] = f"fail {fails}/{len(rs)}"
        table[session] = row
    return table


def _normalize(message: str) -> str:
    return re.sub(r"\d+", "#", message).strip()


def top_messages(per_session: Dict[str, List[dict]], limit: int = 10) -> List[Tuple[str, int]]:
    counter: collections.Counter = collections.Counter()
    for results in per_session.values():
        for r in results:
            for f in r.get("findings", []):
                if f.get("severity") == "error":
                    counter[_normalize(f.get("message", ""))[:200]] += 1
    return counter.most_common(limit)


def render_markdown(per_session: Dict[str, List[dict]], review_files: Dict[str, Sequence[str]] | None = None) -> str:
    table = summarize(per_session)
    kinds = sorted({k for row in table.values() for k in row})
    lines = ["# Báo cáo kiểm toàn môn", "", f"Số session đã kiểm: {len(table)}", ""]
    if kinds:
        lines += ["| Session | " + " | ".join(kinds) + " |", "|---|" + "---|" * len(kinds)]
        for session, row in sorted(table.items()):
            lines.append(f"| {session} | " + " | ".join(row.get(k, "-") for k in kinds) + " |")
        lines.append("")
    top = top_messages(per_session)
    if top:
        lines += ["## Lỗi phổ biến nhất (số liệu đã gom)", ""]
        lines += [f"- {count} lần: {message}" for message, count in top]
        lines.append("")
    flagged = {s: list(fs) for s, fs in (review_files or {}).items() if fs}
    if flagged:
        lines += ["## Tệp chờ duyệt tay", ""]
        for session, files in sorted(flagged.items()):
            lines += [f"- {session}: {f}" for f in files]
        lines.append("")
    return "\n".join(lines)


def _verify(session_dir: Path, runtime: bool) -> List[dict]:
    cmd = [sys.executable, "-m", "core.harness", "verify", str(session_dir), "--json"]
    if runtime:
        cmd.append("--runtime")
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", cwd=REPO, timeout=SESSION_TIMEOUT_S)
        data = json.loads(proc.stdout)
    except (subprocess.TimeoutExpired, ValueError) as exc:
        return [{"kind": "harness", "path": str(session_dir), "skipped_reason": "",
                 "findings": [{"severity": "error", "message": f"Không kiểm được session: {exc}"}]}]
    return data["results"] if isinstance(data, dict) and "results" in data else data


def _review_files(session_dir: Path) -> List[str]:
    found = [*session_dir.rglob("can_duyet_tay.md"), *session_dir.rglob("*.needs_review.json")]
    return sorted(str(p.relative_to(session_dir)) for p in found)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("course_dir")
    parser.add_argument("--runtime", action="store_true", help="chạy thật pytest/trình duyệt trong cổng (chậm hơn)")
    parser.add_argument("--out", default=None, help="tệp markdown đầu ra (mặc định: <thư mục môn>/review_toan_mon.md)")
    parser.add_argument("--no-run", action="store_true", help="không chạy cổng, chỉ ghi báo cáo rỗng (dùng cho test)")
    args = parser.parse_args(argv)

    course = Path(args.course_dir)
    per_session: Dict[str, List[dict]] = {}
    review_files: Dict[str, List[str]] = {}
    for sdir in session_dirs(course):
        label = re.match(r"^(Session\s*\d+)", sdir.name).group(1)
        per_session[label] = [] if args.no_run else _verify(sdir, args.runtime)
        review_files[label] = _review_files(sdir)
        print(f"  [review] {label}: {', '.join(f'{k}={v}' for k, v in summarize({label: per_session[label]})[label].items()) or '-'}")
    text = render_markdown(per_session, review_files)
    out = Path(args.out) if args.out else course / "review_toan_mon.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(f"Đã ghi {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
