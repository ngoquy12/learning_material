"""Ngôn ngữ của một tech_stack: khớp theo từ nguyên vẹn, công nghệ đứng trước là công nghệ chính.

Nguồn chung cho bộ dựng bài đọc và cho quyết định môn có mã hay không. So khớp chuỗi con từng đưa "java, mysql" sang SQL
và "javascript client side" (chứa "cli") sang dòng lệnh.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache


@dataclass(frozen=True)
class Language:
    key: str            # tên lớp language-<key> của khối mã
    name: str           # tên hiển thị
    programming: bool   # False: truy vấn, đánh dấu văn bản (không quyết định môn là môn lập trình)


# Tên và bí danh (gồm framework chỉ dùng với một ngôn ngữ). Thêm ngôn ngữ mới: thêm một dòng ở đây.
_LANGUAGES: tuple[tuple[Language, str], ...] = (
    (Language("python", "Python", True), "python py django flask fastapi pandas numpy pytorch tensorflow"),
    (Language("typescript", "TypeScript", True), "typescript ts angular nestjs"),
    (Language("javascript", "JavaScript", True),
     "javascript js es6 node nodejs react reactjs vue vuejs nextjs expressjs jquery"),
    (Language("java", "Java", True), "java spring springboot jsp servlet"),
    (Language("cpp", "C++", True), "c++ cpp"),
    (Language("csharp", "C#", True), "c# csharp .net dotnet aspnet"),
    (Language("c", "C", True), "c"),
    (Language("php", "PHP", True), "php laravel"),
    (Language("go", "Go", True), "go golang"),
    (Language("rust", "Rust", True), "rust"),
    (Language("kotlin", "Kotlin", True), "kotlin"),
    (Language("swift", "Swift", True), "swift swiftui"),
    (Language("dart", "Dart", True), "dart flutter"),
    (Language("ruby", "Ruby", True), "ruby rails"),
    (Language("scala", "Scala", True), "scala"),
    (Language("r", "R", True), "r rstudio"),
    (Language("perl", "Perl", True), "perl"),
    (Language("lua", "Lua", True), "lua"),
    (Language("objectivec", "Objective-C", True), "objective-c objectivec"),
    (Language("matlab", "MATLAB", True), "matlab octave"),
    (Language("sql", "SQL", False),
     "sql mysql postgres postgresql sqlite mariadb mssql tsql t-sql plsql oracle"),
    (Language("html", "HTML/CSS", False), "html css tailwind tailwindcss sass scss bootstrap"),
)


# Framework cần môi trường riêng: mã của chúng không chạy được trong khung chạy của trình duyệt khi tech_stack chỉ nêu framework.
_FRAMEWORKS = frozenset("django flask fastapi pandas pytorch tensorflow node nodejs react reactjs vue vuejs angular nestjs nextjs "
                        "expressjs jquery".split())
# "node.js", "react js" là tên framework, không phải framework kèm ngôn ngữ JavaScript ("react/javascript").
_DOT_JS = re.compile(r"\b(node|react|vue|next|nest|express)[.\s-]+js\b")


# "next", "express" cũng là từ thường ("next-gen", "Visual Studio Express"): chỉ là framework khi đứng riêng trọn một mục của tech_stack.
_BARE_ITEM = re.compile(r"(?:^|[/,;+&|])\s*(?:next|express)(?:\s+v?\d[\d.]*)?\s*(?=$|[/,;+&|])")


def _pattern(alias: str) -> str:
    # Số phiên bản dính liền ("python3", "html5", "java 17") vẫn là cùng công nghệ; "c" không khớp trong "c++", "c#".
    return re.escape(alias) + r"(?:\d[\d.]*)?(?![\w+#&])"


_RULES = [(lang, re.compile(r"(?<![\w+#&])(?:" + "|".join(
    _pattern(a) for a in sorted(aliases.split(), key=len, reverse=True)) + ")")) for lang, aliases in _LANGUAGES]


_JAVASCRIPT = next(lang for lang, _ in _LANGUAGES if lang.key == "javascript")


def normalize_stack(tech_stack: str) -> str:
    """Chữ thường; "/" và "_" ngăn cách các phần của tên miền ("system_analysis/uml") nên thành khoảng trắng."""
    return re.sub(r"[\s/_]+", " ", _DOT_JS.sub(r"\1js", str(tech_stack or "").lower())).strip()


@lru_cache(maxsize=256)
def primary_language(tech_stack: str) -> Language | None:
    """Ngôn ngữ đứng trước nhất trong `tech_stack`; None nếu không nêu ngôn ngữ nào."""
    text = normalize_stack(tech_stack).replace("asp.net", "aspnet")
    found = {lang.key: (m.start(), lang) for lang, rule in _RULES if (m := rule.search(text))}
    if not found:
        return _JAVASCRIPT if _BARE_ITEM.search(str(tech_stack or "").lower()) else None
    first = min(found.values(), key=lambda item: item[0])[1]
    # "react, typescript" và "javascript/typescript" là mã TypeScript.
    return found["typescript"][1] if first.key == "javascript" and "typescript" in found else first


def is_framework_only(tech_stack: str) -> bool:
    """`tech_stack` nêu framework ("django", "react") mà không nêu tên ngôn ngữ."""
    lang = primary_language(tech_stack)
    if lang is None:
        return False
    rule = next(rule for item, rule in _RULES if item.key == lang.key)
    return all(m.group(0).rstrip(".0123456789") in _FRAMEWORKS for m in rule.finditer(normalize_stack(tech_stack)))


def is_script_framework_only(tech_stack: str) -> bool:
    """Chỉ nêu framework JavaScript/TypeScript: mã cần dự án riêng (JSX, gói npm), không chạy được như một đoạn JavaScript rời."""
    lang = primary_language(tech_stack)
    return bool(lang and lang.key in ("javascript", "typescript") and is_framework_only(tech_stack))


def is_programming_stack(tech_stack: str) -> bool:
    lang = primary_language(tech_stack)
    return bool(lang and lang.programming)
