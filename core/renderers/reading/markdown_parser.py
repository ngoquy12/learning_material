"""
core/renderers/reading/markdown_parser.py
Basic Markdown to HTML conversion and text normalization utilities for Reading Creator.
"""

import re
import html
import unicodedata

from core.renderers.reading.code_guard import CodeStash

def ensure_sentence_ending_period(text: str) -> str:
    """Ensures text string ends with a proper punctuation mark (., ?, !, :, >)."""
    t = text.strip()
    if not t:
        return ""
    if t[-1] not in ('.', '?', '!', ':', '>', ';'):
        return t + '.'
    return t

def slugify_id(text: str) -> str:
    """
    Convert Vietnamese text into a clean kebab-case ID for robust TOC anchors.
    Example: '2.1. Cú pháp và cách dùng' -> 'sec-2-1-cu-phap-va-cach-dung'
    """
    if not text:
        return "sec-anchor"
    nfkd = unicodedata.normalize('NFKD', text)
    no_accent = ''.join([c for c in nfkd if not unicodedata.combining(c)])
    clean = re.sub(r'[^a-zA-Z0-9]+', '-', no_accent.lower()).strip('-')
    return f"sec-{clean}" if clean else "sec-anchor"

# Khối và đoạn mã, theo thứ tự xuất hiện: nội dung của chúng không phải Markdown.
_CODE_SPANS = re.compile(r'<pre\b.*?</pre>|```(?P<lang>[\w+#-]*)[ \t]*\n(?P<fence>.*?)```|<code\b.*?</code>|`(?P<tick>[^`]+)`', re.DOTALL | re.IGNORECASE)


def _hide_code(text: str, stash: CodeStash) -> str:
    """Đổi khối rào và `mã` sang HTML rồi giấu mọi đoạn mã khỏi các bước đổi chữ đậm, chữ nghiêng, danh sách."""
    def convert(match):
        if match.group("fence") is not None:
            lang = match.group("lang") or "text"
            code_content = html.escape(match.group("fence").strip("\r\n"))
            return stash.hide(f'<div class="my-4 rounded-xl overflow-hidden border border-slate-200 bg-slate-50 shadow-sm"><div class="px-4 py-2 bg-slate-100 text-xs font-mono text-slate-700 border-b border-slate-200 flex justify-between"><span>{lang.upper()} CODE</span></div><pre class="p-4 m-0 overflow-x-auto"><code class="hljs language-{lang}">{code_content}</code></pre></div>')
        if match.group("tick") is not None:
            return stash.hide(f'<code class="px-1.5 py-0.5 rounded bg-slate-100 text-rikkei-red font-mono text-sm">{html.escape(match.group("tick"))}</code>')
        return stash.hide(match.group(0))

    return _CODE_SPANS.sub(convert, text)


def _emphasis(text: str) -> str:
    """Chữ đậm và nghiêng của Markdown. Dấu * phải sát chữ và không nằm giữa từ, để **kwargs, 2 ** 3, a*b*c giữ nguyên."""
    text = re.sub(r'(?<![\w*])\*\*(?=[^\s*])([^*]+)(?<!\s)\*\*(?![\w*])', r'<strong class="font-semibold text-slate-900 dark:text-white">\1</strong>', text)
    # Prompt cấm chữ nghiêng nhưng mô hình vẫn viết: đổi thành <em> để bước sau bỏ thẻ, không lộ dấu * hay _ ra trang.
    text = re.sub(r'(?<![\w*])\*(?!\*)([^\s*][^*\n]*?)(?<!\s)\*(?![\w*])', r'<em>\1</em>', text)
    return re.sub(r'(?<![\w_])_([^\s_][^_\n]*?)_(?![\w_])', r'<em>\1</em>', text)


def convert_inline_markdown(text: str) -> str:
    """
    Converts inline markdown (fenced/backtick code, **bold**, *italic*/_italic_) to HTML,
    WITHOUT touching block structure (paragraphs/lists/headings) — safe to call even on text
    that already contains HTML block tags, unlike convert_markdown_to_html(). This is what
    lets ensure_html() still catch stray inline markdown (most commonly a lone *italic* or
    _italic_ fragment) instead of skipping conversion entirely just because the surrounding
    blob already has some real HTML in it.
    """
    if not text:
        return ""

    stash = CodeStash()
    return stash.restore(_emphasis(_hide_code(text, stash)))


def convert_markdown_to_html(md_text: str) -> str:
    """Converts basic markdown formatting into clean HTML elements."""
    if not md_text:
        return ""

    stash = CodeStash()
    md_text = _emphasis(_hide_code(md_text, stash))

    # Process paragraphs and lists
    lines = md_text.splitlines()
    html_lines = []
    in_list = False
    
    for line in lines:
        stripped = line.strip()
        if not stripped:
            if in_list:
                html_lines.append("</ul>")
                in_list = False
            continue

        block = stash.only(stripped)
        if block.startswith(("<div", "<pre")):
            if in_list:
                html_lines.append("</ul>")
                in_list = False
            html_lines.append(block)
            continue
        stripped = stash.restore(stripped)
            
        if stripped.startswith("- ") or stripped.startswith("* "):
            if not in_list:
                html_lines.append('<ul class="list-disc pl-6 space-y-2 text-slate-600 dark:text-slate-300 my-4">')
                in_list = True
            content = stripped[2:]
            html_lines.append(f'<li>{ensure_sentence_ending_period(content)}</li>')
        elif stripped.startswith("### "):
            if in_list:
                html_lines.append("</ul>")
                in_list = False
            html_lines.append(f'<h3 class="font-montserrat font-bold text-xl text-slate-900 dark:text-white mt-6 mb-3">{stripped[4:]}</h3>')
        elif stripped.startswith("## "):
            if in_list:
                html_lines.append("</ul>")
                in_list = False
            html_lines.append(f'<h2 class="font-montserrat font-bold text-2xl text-slate-900 dark:text-white mt-8 mb-4">{stripped[3:]}</h2>')
        else:
            if in_list:
                html_lines.append("</ul>")
                in_list = False
            if not stripped.startswith("<div") and not stripped.startswith("<pre") and not stripped.startswith("<ul") and not stripped.startswith("<h"):
                html_lines.append(f'<p class="text-slate-600 dark:text-slate-300 mb-4 leading-relaxed">{ensure_sentence_ending_period(stripped)}</p>')
            else:
                html_lines.append(stripped)
                
    if in_list:
        html_lines.append("</ul>")
        
    return "\n".join(html_lines)
