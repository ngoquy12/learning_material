"""Đối chiếu đề và test: khóa trả về và thông báo lỗi mà test kiểm phải xuất hiện trong đề.

Học viên làm đúng theo đề phải qua được test; nếu test đòi khóa `growth_ratio` hay thông báo "Danh sách không được rỗng" mà đề không
nêu, học viên chỉ đoán được khi đọc test. Chỉ xét những gì test KHẲNG ĐỊNH (dòng `assert`, `pytest.raises(..., match=...)`), không xét
dữ liệu đầu vào của test, để tránh báo nhầm.
"""
from __future__ import annotations

import re
from typing import Dict, Iterable, List

_KEY_RE = re.compile(r"""\[\s*["']([a-z_][a-z0-9_]{2,})["']\s*\]""")
_MATCH_RE = re.compile(r"""match\s*=\s*r?["']([^"']{8,})["']""")
_STR_EQ_RE = re.compile(r"""==\s*r?["']([^"']{12,})["']|["']([^"']{12,})["']\s*(?:==|in\b)""")
_REGEX_META = re.compile(r"\\(.)")


def _literal(pattern: str) -> str:
    """Bỏ ký tự thoát của regex (`\\.` -> `.`) và cắt ở ký tự đặc biệt đầu tiên còn lại."""
    text = _REGEX_META.sub(r"\1", pattern)
    cut = re.search(r"[\^$*+?{}\[\]|()]", text)
    return (text[: cut.start()] if cut else text).strip()


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def asserted_items(test_sources: Iterable[str]) -> Dict[str, List[str]]:
    """{"keys": [...], "messages": [...]} mà test khẳng định."""
    keys: List[str] = []
    messages: List[str] = []
    sources = list(test_sources)
    # Chuỗi xuất hiện ở dòng không phải assert là dữ liệu đầu vào của test (đưa vào rồi so lại ở đầu ra), đề không cần nêu.
    data_text = "\n".join(line for code in sources for line in code.splitlines()
                          if not line.strip().startswith("assert") and "match=" not in line)
    for code in sources:
        for line in code.splitlines():
            stripped = line.strip()
            for m in _MATCH_RE.finditer(stripped):
                lit = _literal(m.group(1))
                if len(lit) >= 8 and lit not in messages:
                    messages.append(lit)
            if not stripped.startswith("assert"):
                continue
            for key in _KEY_RE.findall(stripped):
                if key not in keys:
                    keys.append(key)
            for m in _STR_EQ_RE.finditer(stripped):
                lit = (m.group(1) or m.group(2) or "").strip()
                if len(lit) >= 12 and " " in lit and lit not in messages:
                    messages.append(lit)
    keys = [k for k in keys if not re.search(rf"""["']{re.escape(k)}["']\s*:""", data_text)]
    messages = [m for m in messages if m not in data_text]
    return {"keys": keys, "messages": messages}


def brief_test_mismatches(brief_md: str, test_sources: Iterable[str]) -> List[str]:
    """Lỗi cụ thể cho từng khóa / thông báo test kiểm mà đề không nêu."""
    brief = _norm(brief_md)
    items = asserted_items(test_sources)
    errors = [f"Test kiểm khóa `{k}` mà đề không nêu; ghi tên khóa và ý nghĩa vào mục yêu cầu đầu ra của đề"
              for k in items["keys"] if k.lower() not in brief]
    errors += [f"Test kiểm chuỗi \"{m[:80]}\" mà đề không nêu; ghi nguyên văn thông báo hoặc chuỗi này vào đề"
               for m in items["messages"] if _norm(m) not in brief]
    return errors
