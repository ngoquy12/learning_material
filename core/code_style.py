"""Chuẩn trình bày mã nguồn dùng chung cho mọi tài nguyên sinh ra.

Ba quy tắc, không phụ thuộc môn học:
1. Định danh (tên biến, hàm, lớp) viết bằng tiếng Anh theo quy ước của ngôn ngữ; lời văn,
   chú thích và chuỗi in ra vẫn là tiếng Việt có dấu.
2. Khối mã nằm trong fence gắn đúng ngôn ngữ của tech stack.
3. Thụt lề đúng chuẩn ngôn ngữ (4 khoảng trắng; 2 với JavaScript/TypeScript/HTML/CSS), không dùng tab.
"""
import html
import re
from typing import List

from core.renderers.reading.code_sandbox_renderer import resolve_language_info

_HLJS_TO_FENCE = {
    "language-python": "python",
    "language-javascript": "javascript",
    "language-typescript": "typescript",
    "language-java": "java",
    "language-c": "c",
    "language-cpp": "cpp",
    "language-csharp": "csharp",
    "language-sql": "sql",
    "language-xml": "html",
    "language-css": "css",
}

_TWO_SPACE_LANGS = {"javascript", "typescript", "html", "css", "json", "yaml"}

_NAMING = {
    "python": ("snake_case cho hàm/biến, PascalCase cho lớp", "4 khoảng trắng (PEP 8)"),
    "javascript": ("camelCase cho hàm/biến, PascalCase cho lớp", "2 khoảng trắng"),
    "typescript": ("camelCase cho hàm/biến, PascalCase cho lớp/interface", "2 khoảng trắng"),
    "java": ("camelCase cho phương thức/biến, PascalCase cho lớp", "4 khoảng trắng"),
    "c": ("snake_case cho hàm/biến/struct, MACRO viết HOA", "4 khoảng trắng"),
    "cpp": ("snake_case hoặc camelCase nhất quán, PascalCase cho lớp", "4 khoảng trắng"),
    "csharp": ("camelCase cho biến, PascalCase cho phương thức/lớp", "4 khoảng trắng"),
    "sql": ("snake_case cho bảng/cột, từ khóa SQL viết HOA", "4 khoảng trắng"),
    "html": ("tên class/id bằng tiếng Anh dạng kebab-case", "2 khoảng trắng"),
    "css": ("tên class bằng tiếng Anh dạng kebab-case", "2 khoảng trắng"),
}

# Âm tiết tiếng Việt viết không dấu, không trùng với từ tiếng Anh phổ biến dùng làm định danh.
_VIETNAMESE_SYLLABLES = frozenset("""
danh sach tinh tong diem buoc kiem tra hoc sinh vien khong gian chenh lech phan nhan
ket qua kich thuoc muc tieu dai ngan rong trong ngoai nguoi dung khach hang tien tuoi
lop giao trung binh cong tru chia xoa sua luu ghi duyet cuoi dau giua vong lap nhap
xuat bien ham gia tri mang dem nhat lon nho thuat toan phuc tap hieu suat thoi bo nho
ten hoten ngay thang nam phong ban tai khoan mat khau dang ky bai tap cau hoi dap
""".split()) - {"ten", "nam", "ban", "mat", "dai", "tien"}

_CODE_HINT = {
    "python": re.compile(r"^\s*(def |class |for .+ in |while .+:|if .+:|elif |else:|import |from \S+ import |return\b|print\(|try:|with .+:)", re.M),
    "javascript": re.compile(r"^\s*(function |const |let |var |class |for \(|if \(|return\b|console\.log|=>)", re.M),
    "typescript": re.compile(r"^\s*(function |const |let |interface |type \w+ =|class |for \(|if \(|return\b)", re.M),
    "java": re.compile(r"^\s*(public |private |class |static |for \(|if \(|return\b|System\.out)", re.M),
    "c": re.compile(r"^\s*(#include|int main|printf\(|for \(|if \(|return\b|struct )", re.M),
    "cpp": re.compile(r"^\s*(#include|int main|std::|for \(|if \(|return\b|class |struct )", re.M),
    "csharp": re.compile(r"^\s*(using |namespace |public |private |class |static |Console\.|for \(|if \()", re.M),
    "sql": re.compile(r"^\s*(SELECT|INSERT|UPDATE|DELETE|CREATE|ALTER|DROP|WITH)\b", re.M | re.I),
    "html": re.compile(r"^\s*<[a-zA-Z!]", re.M),
    "css": re.compile(r"^\s*[.#]?[\w-]+\s*\{", re.M),
}

_FENCE_ALIASES = {"py": "python", "js": "javascript", "ts": "typescript", "c++": "cpp", "cs": "csharp"}

_LOOSE_TAGS = {"", "text", "txt", "plain", "plaintext", "code"}


def fence_language(tech_stack: str) -> str:
    """Tên ngôn ngữ dùng cho fence ```lang; chuỗi rỗng nếu tech stack không phải ngôn ngữ lập trình."""
    try:
        lang = _HLJS_TO_FENCE.get(resolve_language_info(tech_stack)["hljs"], "")
    except ValueError:
        return ""
    # resolve_language_info khớp khóa "c" trước "cpp" nên C++ bị nhận là C.
    if lang == "c" and ("++" in tech_stack or "cpp" in tech_stack.lower()):
        return "cpp"
    return lang


def indent_width(language: str) -> int:
    return 2 if (language or "").lower() in _TWO_SPACE_LANGS else 4


def code_style_prompt_block(tech_stack: str) -> str:
    """Khối chỉ dẫn đưa vào prompt; rỗng nếu tech stack không có mã nguồn."""
    lang = fence_language(tech_stack)
    if not lang:
        return ""
    naming, indent = _NAMING.get(lang, ("quy ước đặt tên chuẩn của ngôn ngữ", f"{indent_width(lang)} khoảng trắng"))
    return f"""=== CHUẨN MÃ NGUỒN (BẮT BUỘC cho mọi khối code) ===
- Tên biến, hàm, lớp, tham số, thuộc tính: viết bằng tiếng Anh, đúng quy ước {naming}. TUYỆT ĐỐI không đặt tên tiếng Việt (kể cả không dấu) như `tinh_tong`, `danh_sach`, `diem`, `hocSinh`; dùng `calculate_total`, `items`, `score`, `student`.
- Lời văn, chú thích (comment) và chuỗi in ra màn hình vẫn là tiếng Việt có dấu đầy đủ.
- Thụt lề {indent}, không dùng ký tự tab; mỗi khối lồng nhau thụt thêm đúng một cấp, giữ nguyên thụt lề khi xuống dòng.
- Mỗi khối mã nằm trong fence gắn đúng ngôn ngữ: ```{lang}. Chỉ dùng fence không gắn nhãn cho kết quả in ra, không dùng ```text cho mã.
=================================================="""


# Từ tiếng Việt thông dụng khi viết không dấu: một chú thích ASCII có từ 2 từ trong tập này là tiếng Việt thiếu dấu.
_UNACCENTED_VI = frozenset(
    "khong cua va cho duoc trong neu thi danh sach truong hop tra ve phan tu chuoi gia tri ham kiem tra "
    "tinh tong voi mot hai lan buoc dung sai loi nhap xuat nguoi dung bang theo khi la co".split()
)
_COMMENT_RE = re.compile(r"(?:^|\s)#\s?(.*)$")


def find_unaccented_vietnamese_comments(code: str, min_hits: int = 2) -> List[str]:
    """Chú thích `#` viết tiếng Việt không dấu (vd. `# Truong hop co so khi danh sach rong`)."""
    found: List[str] = []
    for line in str(code or "").splitlines():
        m = _COMMENT_RE.search(line)
        if not m:
            continue
        text = m.group(1).strip()
        if not text or not text.isascii():
            continue
        words = re.findall(r"[a-z]+", text.lower())
        if len(words) >= 3 and sum(w in _UNACCENTED_VI for w in words) >= min_hits:
            found.append(text)
    return found


def _strip_strings_and_comments(code: str) -> str:
    code = re.sub(r"(\"\"\".*?\"\"\"|'''.*?''')", " ", code, flags=re.S)
    code = re.sub(r"/\*.*?\*/", " ", code, flags=re.S)
    code = re.sub(r"\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`", " ", code)
    code = re.sub(r"(#|//|--)[^\n]*", " ", code)
    return code


def _words(identifier: str) -> List[str]:
    spaced = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", identifier)
    return [w.lower() for w in spaced.split("_") if w]


def find_non_english_identifiers(code: str) -> List[str]:
    """Các định danh có âm tiết tiếng Việt viết không dấu (theo thứ tự xuất hiện, không trùng)."""
    found: List[str] = []
    for line in _strip_strings_and_comments(code).split("\n"):
        if re.search(r"[^\x00-\x7F]", line):
            continue  # chữ có dấu nằm ngoài chuỗi/chú thích là lời văn, không phải mã
        for ident in re.findall(r"\b[A-Za-z_][A-Za-z0-9_]*\b", line):
            if ident not in found and any(w in _VIETNAMESE_SYLLABLES for w in _words(ident)):
                found.append(ident)
    return found


_NON_CODE_LANGS = {"text", "txt", "plain", "plaintext", "mermaid", "bash", "shell", "sh", "console", "markdown", "md"}


def find_non_english_identifiers_in_html(page: str, any_pre: bool = False) -> List[str]:
    """Như find_non_english_identifiers nhưng chỉ đọc khối mã (<code class="language-...">) của trang HTML.

    Bỏ <script>, <style> và các khung kết quả in ra (không gắn language-) vì đó là lời văn, không phải mã.
    `any_pre=True` (trang slide: khối mã là <pre> trần trong .codecard) coi mọi <pre> là mã.
    """
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(page, "html.parser")
    for tag in soup(["script", "style"]):
        tag.decompose()
    blocks = []
    if any_pre:
        return find_non_english_identifiers("\n".join(pre.get_text() for pre in soup.find_all("pre")))
    for code in soup.select("pre code"):
        langs = [c[len("language-"):] for c in code.get("class", []) if c.startswith("language-")]
        if langs and langs[0].lower() not in _NON_CODE_LANGS:
            blocks.append(code.get_text())
    return find_non_english_identifiers("\n".join(blocks))


def _retab(body: str, width: int) -> str:
    out = []
    for line in body.split("\n"):
        lead = re.match(r"[ \t]*", line).group(0)
        out.append(lead.replace("\t", " " * width) + line[len(lead):])
    return "\n".join(out)


def _scan_fences(markdown: str):
    """Tách các khối ``` theo dòng: ([(nhãn, nội dung)], [nhãn của thẻ đóng sai]).

    Một dòng ```nhãn xuất hiện khi đang trong khối được coi là thẻ đóng gắn nhãn sai (lỗi hay gặp của LLM).
    """
    blocks, bad_close = [], []
    tag, body, inside = "", [], False
    for line in markdown.split("\n"):
        stripped = line.strip()
        if not stripped.startswith("```"):
            if inside:
                body.append(line)
            continue
        label = stripped[3:].strip().lower()
        if not inside:
            tag, body, inside = label, [], True
            continue
        if label:
            bad_close.append(label)
        blocks.append((_FENCE_ALIASES.get(tag, tag), "\n".join(body)))
        inside = False
    return blocks, bad_close


def find_code_style_issues(markdown: str) -> List[str]:
    """Các lỗi chuẩn mã nguồn trong một văn bản markdown: định danh tiếng Việt và fence mã gắn sai nhãn.

    Chỉ xét fence gắn nhãn một ngôn ngữ lập trình; ngôn ngữ chủ đạo suy ra từ chính các fence đó.
    """
    issues: List[str] = []
    labeled, bad_close = _scan_fences(markdown)
    if bad_close:
        issues.append("Thẻ đóng khối mã bị gắn nhãn ngôn ngữ (```" + bad_close[0] + "); thẻ đóng phải là ``` trơn.")
    labeled = [(_FENCE_ALIASES.get(tag, tag), body) for tag, body in labeled]
    languages = [tag for tag, _ in labeled if tag in _CODE_HINT]
    names: List[str] = []
    for tag, body in labeled:
        if tag in _CODE_HINT:
            names += [n for n in find_non_english_identifiers(body) if n not in names]
    if names:
        issues.append(
            "Mã nguồn đặt tên biến/hàm bằng tiếng Việt: " + ", ".join(f"`{n}`" for n in names[:12])
            + ". Đổi sang tiếng Anh đúng quy ước ngôn ngữ (ví dụ `calculate_total`, `items`, `score`); "
            "lời văn, chú thích và chuỗi in ra vẫn là tiếng Việt có dấu."
        )
    if languages:
        dominant = max(set(languages), key=languages.count)
        for tag, body in labeled:
            if tag in _LOOSE_TAGS and tag and _CODE_HINT[dominant].search(body):
                issues.append(f"Khối mã {dominant} đang gắn nhãn ```{tag}; phải gắn ```{dominant}.")
                break
    return issues


def normalize_markdown_tree(root, tech_stack: str, unchanged: dict | None = None) -> list:
    """Chuẩn hóa fence trong mọi tệp .md dưới `root`; trả về danh sách tệp đã đổi (rỗng nếu không phải môn lập trình).

    `unchanged` là {đường dẫn: byte trước lượt chạy}: tệp còn đúng như vậy là tệp lượt này không ghi, không được sửa."""
    from pathlib import Path

    language = fence_language(tech_stack)
    if not language:
        return []
    changed = []
    for path in sorted(Path(root).rglob("*.md")):
        try:
            if unchanged and unchanged.get(path) == path.read_bytes():
                continue
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        fixed = normalize_code_fences(text, language)
        if fixed != text:
            path.write_text(fixed, encoding="utf-8", newline="")
            changed.append(path)
    return changed


_FENCE = re.compile(r"^([ \t]*)```([^\n`]*)\n(.*?)\n\1```[ \t]*$", re.M | re.S)


def normalize_code_fences(markdown: str, language: str) -> str:
    """Gắn đúng nhãn ngôn ngữ cho fence chứa mã và đổi tab đầu dòng thành khoảng trắng.

    Không đụng vào fence mermaid, bash, kết quả in ra hay bất kỳ fence nào không giống mã của `language`.
    """
    language = (language or "").lower()
    if language not in _CODE_HINT:
        return markdown
    width = indent_width(language)

    def fix(match: "re.Match") -> str:
        indent, tag, body = match.group(1), match.group(2).strip(), match.group(3)
        if tag.lower() == language:
            return f"{indent}```{language}\n{_retab(body, width)}\n{indent}```"
        if tag.lower() in _LOOSE_TAGS and _CODE_HINT[language].search(body):
            return f"{indent}```{language}\n{_retab(body, width)}\n{indent}```"
        return match.group(0)

    return _FENCE.sub(fix, markdown)
