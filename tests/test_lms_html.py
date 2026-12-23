from core.lms_html import lms_html_to_plain, to_lms_html


def test_plain_text_is_unchanged():
    assert to_lms_html("Biến dùng để làm gì?") == "Biến dùng để làm gì?"
    assert to_lms_html("Điều kiện a < b đúng khi nào?") == "Điều kiện a < b đúng khi nào?"


def test_code_becomes_html():
    out = to_lms_html("Kết quả của `a` là gì?\n\n```javascript\nif (a < 2) {\n  console.log(a);\n}\n```")
    assert out == ('<p>Kết quả của <code>a</code> là gì?</p>'
                   '<pre><code class="language-javascript">if (a &lt; 2) {\n  console.log(a);\n}</code></pre>')
    assert lms_html_to_plain(out) == "Kết quả của a là gì?"


def test_html_tags_in_text_are_escaped():
    assert to_lms_html("Thẻ <script> đặt ở đâu?") == "Thẻ &lt;script&gt; đặt ở đâu?"
    assert to_lms_html("`<div>`") == "<code>&lt;div&gt;</code>"


def test_conversion_is_idempotent():
    once = to_lms_html("Gọi `run()` thì sao?")
    assert to_lms_html(once) == once


def test_template_literal_stays_inside_code_block():
    from core.harness.gates.quiz import _outside_html_code

    out = to_lms_html("Lệnh in gì?\n\n```javascript\nconsole.log(`Xin ${name}`);\n```")
    assert "`Xin ${name}`" in out
    assert "`" not in _outside_html_code(out)
