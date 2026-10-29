"""Chạy mã trong học liệu và so với "Kết quả mong đợi" (lab), kiểm mã sandbox của bài đọc biên dịch được.

Lab: mỗi khối ```python có ngay sau nó dòng "Kết quả mong đợi:" và một khối kết quả. Các khối của cùng một lab (`## Lab N`) chạy
cộng dồn trong một tiến trình con (khối sau dùng được hàm của khối trước). Trước khi so: bỏ dòng trống và khoảng trắng cuối dòng,
thay số thập phân (thời gian đo) và địa chỉ bộ nhớ bằng `#`. Bỏ qua khối khung cho học viên (`TODO`, `NotImplementedError`) và khối
cần nhập liệu (`input(`). Khối ném ngoại lệ thì đầu ra gồm dòng cuối của traceback (`TênLỗi: thông báo`).
Bài đọc: mọi khối `<code class="language-python">` phải biên dịch được (sandbox bấm Chạy không được báo SyntaxError/IndentationError).
Ngôn ngữ khác Python: chưa chạy, không báo lỗi.
"""
from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import List

RUN_TIMEOUT_S = 60
_SKIP_MARKERS = ("TODO", "NotImplementedError", "input(")
_EXPECT_RE = re.compile(r"^\s*\**Kết quả mong đợi\**\s*:?\**\s*$", re.IGNORECASE)


@dataclass
class CodeCheck:
    lab: str
    line: int
    code: str
    expected: str


def lab_checks(markdown: str) -> List[CodeCheck]:
    """Các cặp (mã, kết quả mong đợi) của lab, theo thứ tự xuất hiện."""
    lines = markdown.splitlines()
    checks: List[CodeCheck] = []
    lab = ""
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("## "):
            lab = line[3:].strip()
        if line.strip().startswith("```python"):
            start = i
            j = i + 1
            while j < len(lines) and not lines[j].strip().startswith("```"):
                j += 1
            code = "\n".join(lines[i + 1:j])
            k = j + 1
            while k < len(lines) and not lines[k].strip():
                k += 1
            if k < len(lines) and _EXPECT_RE.match(lines[k]):
                m = k + 1
                while m < len(lines) and not lines[m].strip():
                    m += 1
                if m < len(lines) and lines[m].strip() == "```":
                    n = m + 1
                    while n < len(lines) and lines[n].strip() != "```":
                        n += 1
                    checks.append(CodeCheck(lab, start + 1, code, "\n".join(lines[m + 1:n])))
                    i = n
            else:
                checks.append(CodeCheck(lab, start + 1, code, None))  # khối không có kết quả mong đợi: vẫn chạy để khối sau dùng
                i = j
        i += 1
    return checks


def normalize_output(text: str) -> str:
    text = re.sub(r"0x[0-9a-fA-F]+", "#", text or "")
    text = re.sub(r"\d+\.\d+(e-?\d+)?", "#", text)
    return "\n".join(l.rstrip() for l in text.splitlines() if l.strip())


_RUNNER = r'''
import contextlib, io, json, sys, traceback
blocks = json.loads(sys.stdin.read())
ns = {"__name__": "__main__"}
out = []
for code in blocks:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        try:
            exec(compile(code, "<lab>", "exec"), ns)
        except BaseException as exc:
            print(f"{type(exc).__name__}: {exc}")
    out.append(buf.getvalue())
print(json.dumps(out))
'''


def _run_blocks(blocks: List[str]) -> List[str]:
    with tempfile.TemporaryDirectory(prefix="lab_run_") as work:
        proc = subprocess.run([sys.executable, "-c", _RUNNER], input=json.dumps(blocks), capture_output=True, text=True,
                              timeout=RUN_TIMEOUT_S, cwd=work, encoding="utf-8",
                              env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"})
    last = proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else "[]"
    return json.loads(last)


def lab_run_findings(markdown: str) -> List[str]:
    """Lỗi cho mỗi khối mã có kết quả thật khác "Kết quả mong đợi"."""
    checks = lab_checks(markdown)
    errors: List[str] = []
    for lab in dict.fromkeys(c.lab for c in checks):
        group = [c for c in checks if c.lab == lab and not any(m in c.code for m in _SKIP_MARKERS)]
        if not group:
            continue
        try:
            outputs = _run_blocks([c.code for c in group])
        except (subprocess.TimeoutExpired, ValueError) as exc:
            errors.append(f"{lab}: không chạy được các khối mã ({type(exc).__name__})")
            continue
        for check, got in zip(group, outputs):
            if check.expected is None:
                continue
            want, have = normalize_output(check.expected), normalize_output(got)
            if want != have:
                first = next((f"mong đợi `{a}` nhưng chạy ra `{b}`" for a, b in zip(want.splitlines() + [""], have.splitlines() + [""])
                              if a != b), "khác số dòng")
                errors.append(f"{lab}, khối mã ở dòng {check.line}: kết quả thật khác \"Kết quả mong đợi\" ({first[:200]})")
    return errors


def reading_compile_findings(html: str) -> List[str]:
    """Khối mã Python của bài đọc không biên dịch được."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    errors: List[str] = []
    for n, code in enumerate(soup.select('code[class*="language-python"]'), 1):
        text = code.get_text()
        if not text.strip() or any(m in text for m in _SKIP_MARKERS[:2]):
            continue
        try:
            ast.parse(text)
        except SyntaxError as exc:
            first = text.strip().splitlines()[0][:60]
            errors.append(f"Khối mã Python thứ {n} (`{first}`) không biên dịch được: {type(exc).__name__} dòng {exc.lineno}; "
                          "sandbox bấm Chạy sẽ báo lỗi. Viết đủ khối mã (ví dụ thêm dòng `class` bao quanh phương thức)")
    return errors
