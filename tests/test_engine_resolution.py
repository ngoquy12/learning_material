"""Chọn bộ chạy theo tech_stack: khớp theo từ, ngôn ngữ chính đứng trước, ngôn ngữ chưa có bộ chạy thì hiển thị tĩnh."""
import pytest

from core.renderers.reading.code_sandbox_renderer import convert_code_to_live_sandbox, resolve_language_info
from core.renderers.reading_renderer import assemble_reading_html, resolve_domain_engine


def _engine(stack: str) -> tuple[str, str]:
    info = resolve_domain_engine(stack)
    return info["engine_type"], info["hljs_languages"][0]


@pytest.mark.parametrize("stack,expected", [
    # Ánh xạ vốn đúng, giữ nguyên.
    ("python/core", ("pyodide", "python")), ("django", ("pyodide", "python")),
    ("javascript", ("js_worker", "javascript")), ("react", ("js_worker", "javascript")), ("nodejs", ("js_worker", "javascript")),
    ("react/typescript", ("js_worker", "typescript")), ("java/oop", ("static", "java")), ("java/spring boot", ("static", "java")),
    ("c/programming", ("static", "c")), ("c++/oop", ("static", "cpp")), ("c#/.net", ("static", "csharp")),
    ("asp.net core", ("static", "csharp")), ("php/laravel", ("static", "php")), ("golang", ("static", "go")), ("rust", ("static", "rust")),
    ("database/sql", ("sql_sim", "sql")), ("postgresql", ("sql_sim", "sql")), ("sql server", ("sql_sim", "sql")),
    ("vcs/git", ("static", "bash")), ("docker, kubernetes", ("static", "bash")), ("devops", ("static", "bash")),
    ("web/frontend", ("static", "html")), ("html5, css3", ("static", "html")), ("html, css, javascript", ("static", "html")),
    ("system_analysis/uml", ("static", "plaintext")), ("agile_scrum", ("static", "plaintext")), ("ui/ux design", ("static", "plaintext")),
    ("phân tích thiết kế hệ thống", ("static", "plaintext")), ("office/excel", ("static", "plaintext")),
    # So khớp chuỗi con hoặc thứ tự nhóm từng chọn sai.
    ("java, mysql", ("static", "java")), ("java, spring boot, mysql", ("static", "java")), ("python, sql", ("pyodide", "python")),
    ("javascript client side", ("js_worker", "javascript")), ("java swing gui", ("static", "java")),
    ("digital marketing", ("static", "plaintext")), ("tin học văn phòng", ("static", "plaintext")),
    # Trước đây ném lỗi sau khi đã tốn lời gọi LLM.
    ("mobile/kotlin", ("static", "kotlin")), ("kotlin", ("static", "kotlin")), ("kotlin/android ui", ("static", "kotlin")),
    ("swift", ("static", "swift")), ("dart flutter", ("static", "dart")), ("ruby on rails", ("static", "ruby")),
    ("software_testing/qa", ("static", "plaintext")), ("general/software_engineering", ("static", "plaintext")),
    ("ai_tools/prompting", ("static", "plaintext")),
])
def test_engine_of_a_stack(stack, expected):
    assert _engine(stack) == expected


@pytest.mark.parametrize("stack", ["xyz", "", "  "])
def test_unknown_stack_is_a_clear_error(stack):
    with pytest.raises(ValueError, match="tech"):
        resolve_domain_engine(stack)


@pytest.mark.parametrize("stack,css_class", [
    ("mobile/kotlin", "language-kotlin"), ("swift", "language-swift"), ("dart flutter", "language-dart"), ("php", "language-php")])
def test_language_without_an_engine_is_shown_as_static_code(stack, css_class):
    code = '<p>Mã.</p><pre><code>fun main() {\n  println("xin chào")\n}</code></pre>'
    card = convert_code_to_live_sandbox(code, resolve_language_info(stack))
    assert css_class in card and 'data-code="1"' in card
    assert "runPythonCode" not in card and "runJsCode" not in card and "code-sb-" not in card
    page = assemble_reading_html({"sec3_html": card}, {"tech_stack": stack, "lesson_title": "Hàm main"})
    assert f"languages/{css_class[9:]}.min.js" in page


@pytest.mark.parametrize("stack,css_class", [
    ("c++/oop", "language-cpp"), ("c#", "language-csharp"), ("html/css", "language-xml"), ("css", "language-css"),
    ("java, mysql", "language-java"), ("javascript client side", "language-javascript"), ("react", "language-javascript")])
def test_code_block_carries_the_language_of_the_page(stack, css_class):
    assert resolve_language_info(stack)["hljs"] == css_class


def test_quiz_fence_uses_the_same_language():
    from agents.creators.quiz_creator import extract_lang_tag

    assert [extract_lang_tag(s) for s in ("mobile/kotlin", "data_structures/c", "database/sql", "java, mysql", "css")] == [
        "kotlin", "c", "sql", "java", "css"]
