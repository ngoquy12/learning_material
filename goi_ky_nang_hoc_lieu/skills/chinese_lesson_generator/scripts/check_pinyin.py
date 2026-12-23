#!/usr/bin/env python3
"""Soát pinyin: mỗi đoạn chữ Hán được viết kèm pinyin ngay sau nó phải khớp pinyin chuẩn của thư viện pypinyin.

  python .../check_pinyin.py <reading.html | homework.md | quiz.md | thư mục> [...]

Cần: pip install pypinyin. Thiếu thì thoát mã 2 và nói rõ (không coi là đạt).
Phân loại:
  LỖI (mã 1)  : chữ cái pinyin sai, hoặc dấu thanh sai khác pypinyin (không phải biến điệu đã biết).
  GHI CHÚ     : âm nhẹ (pypinyin ghi thanh, sách ghi không dấu), 不 và 一 đã biến điệu theo quy tắc: in ra để người soát quyết định.
Cách làm: lấy đoạn chữ Hán, so với 160 ký tự chữ cái đứng sau nó; nếu âm tiết đầu không khớp thì coi là không có pinyin kèm theo
và bỏ qua. Số trong đoạn Hán (ngày, số điện thoại) được đổi sang chữ Hán để so. Kết quả chỉ là hàng rào chặn lỗi gõ và sai thanh;
pinyin có ngữ cảnh đặc biệt (đa âm, biến điệu thanh 3) vẫn phải đối chiếu tay với giáo trình.
"""
from __future__ import annotations

import html
import re
import sys
import unicodedata
from pathlib import Path

try:
    from pypinyin import Style, lazy_pinyin  # type: ignore
except Exception:
    print("Thiếu pypinyin (pip install pypinyin): chưa soát được pinyin, KHÔNG được coi là đạt.")
    sys.exit(2)

DIG = "零一二三四五六七八九"
RUN = re.compile(r"[一-鿿\d][一-鿿\d，。？！、：；…]*")


def num2zh(n: int) -> str:
    if n < 10:
        return DIG[n]
    if n < 20:
        return "十" + (DIG[n % 10] if n % 10 else "")
    if n < 100:
        return DIG[n // 10] + "十" + (DIG[n % 10] if n % 10 else "")
    return "".join(DIG[int(c)] for c in str(n))


def base(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def letters(s: str) -> str:
    s = unicodedata.normalize("NFC", s.lower())
    return "".join(c for c in s if c.isalpha())


def has_tone(s: str) -> bool:
    return any(unicodedata.combining(c) and c != "̈" for c in unicodedata.normalize("NFD", s))


def expected(run: str) -> tuple[str, list[str]]:
    run = re.sub(r"\d+", lambda m: num2zh(int(m.group())), run)
    hz = "".join(c for c in run if "一" <= c <= "鿿")
    syl = lazy_pinyin(hz, style=Style.TONE)
    return hz, [unicodedata.normalize("NFC", s) for s in syl]


def text_of(path: Path) -> str:
    t = path.read_text(encoding="utf-8")
    if path.suffix == ".html":
        t = re.sub(r"<script.*?</script>|<style.*?</style>|<button.*?</button>|<svg.*?</svg>", " ", t, flags=re.S)
        t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    return t


def align(hz: str, syl: list[str], after: str, off: int):
    """Căn pinyin viết (after) với pinyin chuẩn từ vị trí off. Trả (khớp chữ cái?, thông báo, lỗi thanh, ghi chú)."""
    pos, hard, soft = off, [], []
    for i, (ch, s) in enumerate(zip(hz, syl)):
        if ch == "儿" and i > 0 and after[pos: pos + 1] == "r" and base(after[pos: pos + 2]) != "er":
            s = "r"  #儿 hóa vần (miàntiáor): chỉ ghi r
        w = after[pos: pos + len(s)]
        if base(w) != base(s):
            return False, f"{ch}: viết {w!r}, pypinyin {s!r}", hard, soft
        if w != s:
            if not has_tone(w):
                soft.append(f"{ch}: {w!r} (không dấu, âm nhẹ?) so với {s!r}")
            elif ch in "不一":
                soft.append(f"{ch}: {w!r} (biến điệu?) so với {s!r}")
            else:
                hard.append(f"{ch}: thanh viết {w!r}, pypinyin {s!r}")
        pos += len(s)
    return True, "", hard, soft


def check(path: Path) -> tuple[list[str], list[str]]:
    t = text_of(path)
    hard, soft = [], []
    for m in RUN.finditer(t):
        run = m.group()
        if not re.search(r"[一-鿿]", run):
            continue
        hz, syl = expected(run)
        if not syl:
            continue
        after = letters(t[m.end(): m.end() + 160])
        b0 = base(syl[0])
        if base(after[: len(b0)]) != b0:
            continue  # sau chữ Hán không có pinyin kèm theo
        ctx = t[m.end(): m.end() + 60].strip().replace(chr(10), " ")
        # Thử căn từ đầu; nếu lệch, thử các vị trí sau (cặp hỏi - đáp nối bằng dấu gạch, nhiều câu trong một ngoặc).
        starts = [0] + [k for k in range(1, len(after) - len(b0)) if base(after[k: k + len(b0)]) == b0]
        first_msg = ""
        for off in starts:
            ok, msg, h, s = align(hz, syl, after, off)
            if off == 0:
                first_msg = msg
            if ok:
                hard += [f"{run} | {x} | …{ctx}" for x in h]
                soft += [f"{run} | {x}" for x in s]
                break
        else:
            hard.append(f"{run} | {first_msg} | …{ctx}")
    return hard, soft


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    files: list[Path] = []
    for a in sys.argv[1:]:
        p = Path(a)
        if p.is_dir():
            files += sorted([*p.rglob("reading.html"), *p.rglob("homework.md"), *p.rglob("quiz.md"), *p.rglob("quizz_*.md"), *p.rglob("reading_questions.md")])
        elif p.is_file():
            files.append(p)
    if not files:
        print("Không có tệp nào để soát.")
        return 1
    bad = 0
    for f in files:
        h, s = check(f)
        print(f"== {f} : lỗi {len(h)}, ghi chú {len(s)}")
        for x in h:
            print("  LỖI", x)
        for x in s[:12]:
            print("  ghi chú", x)
        bad += len(h)
    print("Đạt: không có lỗi pinyin tự động." if not bad else f"Có {bad} lỗi pinyin cần sửa.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
