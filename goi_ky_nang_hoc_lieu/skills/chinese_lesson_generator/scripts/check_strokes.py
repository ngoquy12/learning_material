#!/usr/bin/env python3
"""Soát số nét trong bảng từ vựng (cột "Số nét") bằng dữ liệu hanzi-writer-data (số nét của từng chữ giản thể).

  python .../check_strokes.py <reading.html | thư mục> [...]

Cần mạng (tải JSON từng chữ từ cdn.jsdelivr.net, lưu cache ở thư mục tạm: rikkei_strokes_cache.json). Không có mạng và chữ chưa có trong
cache thì thoát mã 2 (chưa soát được, không coi là đạt). Cách ghi: một chữ "7"; nhiều chữ "老 6 · 师 6".
Mã thoát: 0 đạt; 1 lệch số nét; 2 chưa soát được.
"""
from __future__ import annotations

import html
import json
import re
import sys
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

CACHE = Path(tempfile.gettempdir()) / "rikkei_strokes_cache.json"


def strip(h: str) -> str:
    h = re.sub(r"<button.*?</button>", " ", h, flags=re.S)
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h))).strip()


def strokes_of(ch: str, cache: dict) -> int | None:
    if ch in cache and cache[ch] is not None:
        return cache[ch]
    u = "https://cdn.jsdelivr.net/npm/hanzi-writer-data@2.0.1/" + urllib.parse.quote(ch) + ".json"
    try:
        with urllib.request.urlopen(u, timeout=20) as r:
            cache[ch] = len(json.load(r)["strokes"])
    except Exception:
        cache[ch] = None
    return cache[ch]


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0 if len(sys.argv) >= 2 else 1
    files: list[Path] = []
    for a in sys.argv[1:]:
        p = Path(a)
        if not p.exists():
            print(f"Không thấy đường dẫn: {a}")
            return 1
        files += sorted(p.rglob("reading.html")) if p.is_dir() else [p]
    cache = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    bad = unknown = checked = 0
    for f in files:
        t = f.read_text(encoding="utf-8")
        for tm in re.finditer(r"<table>(.*?)</table>", t, re.S):
            tb = tm.group(1)
            heads = [strip(x) for x in re.findall(r"<th>(.*?)</th>", tb, re.S)]
            if "Số nét" not in heads:
                continue
            si = heads.index("Số nét")
            wi = next((i for i, h in enumerate(heads) if h.lower() in ("từ", "chữ hán", "hán tự")), 1)
            for rm in re.finditer(r"<tr>((?:<td>.*?</td>)+)</tr>", tb, re.S):
                cells = [strip(x) for x in re.findall(r"<td>(.*?)</td>", rm.group(1), re.S)]
                word, got = cells[wi], cells[si]
                hz = [c for c in word if "一" <= c <= "鿿"]
                pairs = re.findall(r"([一-鿿])\s*(\d+)", got)
                if len(hz) == 1 and not pairs:
                    pairs = [(hz[0], re.search(r"\d+", got).group())] if re.search(r"\d+", got) else []
                if [c for c, _ in pairs] != hz:
                    print(f"CẤU TRÚC {f.name}: {word!r} | số nét {got!r} không khớp từng chữ.")
                    bad += 1
                    continue
                for ch, n in pairs:
                    exp = strokes_of(ch, cache)
                    checked += 1
                    if exp is None:
                        unknown += 1
                        print(f"KHÔNG TRA ĐƯỢC {ch} (cần mạng hoặc chữ không có trong dữ liệu).")
                    elif int(n) != exp:
                        bad += 1
                        print(f"LỆCH {f.name}: {ch} ghi {n}, chuẩn {exp}.")
    CACHE.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    print(f"Đã soát {checked} chữ: lệch {bad}, không tra được {unknown}.")
    if bad:
        return 1
    return 2 if unknown else 0


if __name__ == "__main__":
    sys.exit(main())
