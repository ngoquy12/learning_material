"""Chọn bộ chạy theo tech_stack: khớp theo từ, ngôn ngữ chính đứng trước, ngôn ngữ chưa có bộ chạy thì hiển thị tĩnh."""
import re

import pytest

from core.renderers.reading.code_sandbox_renderer import convert_code_to_live_sandbox, resolve_language_info
from core.renderers.reading_renderer import assemble_reading_html, resolve_domain_engine


def _engine(stack: str) -> tuple[str, str]:
    info = resolve_domain_engine(stack)
    return info["engine_type"], info["hljs_languages"][0]


@pytest.mark.parametrize("stack,expected", [
    # Ánh xạ vốn đúng, giữ nguyên.
    ("python/core", ("pyodide", "python")), ("django", ("pyodide", "python")),
    ("javascript", ("js_worker", "javascript")), ("react", ("static", "javascript")), ("nodejs", ("static", "javascript")),
    ("react/typescript", ("static", "typescript")), ("java/oop", ("static", "java")), ("java/spring boot", ("static", "java")),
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


# ---------------------------------------------------------------- khung chạy: chỉ bộ chạy quyết định, không phải tên ngôn ngữ

STATIC_SCRIPT = {stack: "javascript" for stack in (
    "react", "reactjs", "react.js", "react js", "vue", "vuejs", "vue.js", "node", "nodejs", "node.js", "nodejs/express", "next", "next.js",
    "nextjs", "express", "express.js", "expressjs", "react 18", "node.js, mysql", "jquery")}
STATIC_SCRIPT |= {stack: "typescript" for stack in ("angular", "nestjs", "typescript", "typescript/core", "react/typescript")}
JS_CODE = "<p>Mã.</p><pre><code>const total = 3;\nconsole.log(total);</code></pre>"


def _page(stack: str) -> str:
    return assemble_reading_html({"sec3_html": convert_code_to_live_sandbox(JS_CODE, resolve_language_info(stack))},
                                 {"tech_stack": stack, "lesson_title": "Tính tổng"})


@pytest.mark.parametrize("stack,language", STATIC_SCRIPT.items())
def test_code_that_needs_its_own_environment_has_no_run_button(stack, language):
    page = _page(stack)
    assert "runJsCode" not in page and "Chạy chương trình" not in page
    assert not re.search(r"<code[^>]*contenteditable", page)  # CSS chung của trang vẫn nhắc tới thuộc tính này
    assert f'<code class="hljs language-{language}" data-code="1">' in page
    assert f"languages/{language}.min.js" in page


@pytest.mark.parametrize("stack,run", [
    ("javascript", "runJsCode"), ("js", "runJsCode"), ("javascript/es6", "runJsCode"), ("javascript client side", "runJsCode"),
    ("python/core", "runPythonCode"), ("python, sql", "runPythonCode")])
def test_language_with_an_engine_keeps_its_run_frame(stack, run):
    page = _page(stack)
    assert page.count(f'onclick="{run}(') == 1 and f"function {run}(" in page and "data-code=" not in page


@pytest.mark.parametrize("stack", [*STATIC_SCRIPT, "javascript", "java/oop", "database/sql", "python/core", "kotlin", "c++/oop", "vcs/git"])
def test_the_page_and_its_code_blocks_agree_on_the_engine(stack):
    browser = ("js_worker", "pyodide")
    block, page = resolve_language_info(stack)["engine"], resolve_domain_engine(stack)["engine_type"]
    assert (block in browser, page in browser) in ((True, True), (False, False)) and (block not in browser or block == page)


@pytest.mark.parametrize("stack, runs", [("react", 0), ("node.js", 0), ("javascript", 1)])
def test_quiz_review_does_not_run_framework_code_as_plain_javascript(monkeypatch, capsys, stack, runs):
    """`import React` chạy thử bằng Node trần luôn hỏng: quiz của môn React sẽ bị từ chối cả ba lần."""
    from agents import reviewer_agents

    ran = []
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    monkeypatch.setattr("core.sandbox.execute_code_safely", lambda code, language: ran.append(language) or {"status": "SUCCESS", "engine": "x"})
    monkeypatch.setattr(reviewer_agents, "call_llm", lambda *a, **k: '{"status": "APPROVED", "feedback": ""}')
    reviewer_agents.sandbox_testing_agent({"session_id": "S1", "lesson_id": "L1", "technology_stack": stack, "html_content": _page(stack),
                                           "quiz_json": [], "core_ssot": {}})
    assert len(ran) == runs
    assert ("Chỉ 0/1 khối mã được chạy thử" in capsys.readouterr().out) is (runs == 0)


@pytest.mark.parametrize("stack, key", [
    ("visual studio express c#", "csharp"), ("sql server express, c#", "csharp"), ("c#, express", "csharp"), ("express, python", "python"),
    ("next/java", "java"), ("sql express", "sql"),
    ("next-gen ai", None), ("next gen ai", None), ("express shipping", None), ("next steps", None), ("kỹ năng express", None),
    ("next", "javascript"), ("Express", "javascript"), ("next 14", "javascript"), ("mongodb, express", "javascript"), ("next/express", "javascript"),
    ("express.js", "javascript"), ("next js, mysql", "javascript"), ("nextjs", "javascript"), ("expressjs, sql", "javascript"),
    ("next, typescript", "typescript")])
def test_next_and_express_are_frameworks_only_as_a_whole_item(stack, key):
    from core.tech_language import is_script_framework_only, primary_language

    lang = primary_language(stack)
    assert (lang.key if lang else None) == key
    assert is_script_framework_only(stack) is (key == "javascript")
