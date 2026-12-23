import contextlib
import io
import subprocess
import sys
import unittest
from unittest import mock

from agents.creators.quiz_creator import extract_lang_tag


class TestLangTag(unittest.TestCase):
    def test_khop_theo_tu_nguyen_ven(self):
        self.assertEqual(extract_lang_tag("MongoDB"), "mongodb")
        self.assertEqual(extract_lang_tag("Algorithm design"), "algorithmdesign")
        self.assertEqual(extract_lang_tag("Tests"), "tests")

    def test_cong_nghe_thuong_gap(self):
        self.assertEqual(extract_lang_tag("Python 3.11"), "python")
        self.assertEqual(extract_lang_tag("Node.js/Express"), "javascript")
        self.assertEqual(extract_lang_tag("C++"), "cpp")
        self.assertEqual(extract_lang_tag("TypeScript/NestJS"), "typescript")

    def test_rong_khong_mac_dinh_ve_python(self):
        self.assertNotEqual(extract_lang_tag(""), "python")


class TestStableDomainHash(unittest.TestCase):
    def test_ket_qua_on_dinh_giua_cac_lan_chay(self):
        code = (
            "from core.domain_knowledge import get_domain_for_session as g;"
            "print(g('', 'Tiêu đề không có số')['domain_id'])"
        )
        outs = {
            subprocess.run(
                [sys.executable, "-c", code],
                capture_output=True, text=True, encoding="utf-8",
                env={**__import__("os").environ, "PYTHONHASHSEED": seed, "PYTHONIOENCODING": "utf-8"},
            ).stdout.strip().splitlines()[-1]
            for seed in ("1", "2", "3")
        }
        self.assertEqual(len(outs), 1, outs)


class TestSandboxLanguage(unittest.TestCase):
    def test_ma_javascript_khong_bi_chay_nhu_python(self):
        from agents import reviewer_agents

        state = {
            "session_id": "S1", "lesson_id": "L1", "technology_stack": "JavaScript",
            "html_content": '<pre><code class="language-javascript">const a = 1; console.log(a);</code></pre>',
            "quiz_json": [], "core_ssot": {},
        }
        with mock.patch("core.sandbox.execute_code_safely") as run, \
             mock.patch.object(reviewer_agents, "call_llm", return_value='{"status": "APPROVED", "feedback": ""}'), \
             mock.patch.dict("os.environ", {"GEMINI_API_KEY": "x"}):
            reviewer_agents.sandbox_testing_agent(state)
        # Hoặc bỏ qua, hoặc phải chạy kèm đúng ngôn ngữ - không bao giờ mặc định Python.
        for call in run.call_args_list:
            self.assertEqual(call.kwargs.get("language"), "javascript")

    def _languages_run(self, html):
        from agents import reviewer_agents

        state = {"session_id": "S1", "lesson_id": "L1", "technology_stack": "uml", "html_content": html, "quiz_json": [], "core_ssot": {}}
        out = io.StringIO()
        with mock.patch("core.sandbox.execute_code_safely", return_value={"status": "SUCCESS", "engine": "x"}) as run, \
             contextlib.redirect_stdout(out), \
             mock.patch.object(reviewer_agents, "call_llm", return_value='{"status": "APPROVED", "feedback": ""}'), \
             mock.patch.dict("os.environ", {"GEMINI_API_KEY": "x"}):
            self.assertEqual(reviewer_agents.sandbox_testing_agent(state)["status"], "APPROVED")
        self.skipped = [line for line in out.getvalue().splitlines() if "bị bỏ qua" in line]
        return [call.kwargs["language"] for call in run.call_args_list]

    def test_khoi_khong_co_bo_chay_khong_bi_chay_nhu_python(self):
        """Bài UML đặt nội dung trong khối plaintext: sandbox từng chạy nó như Python nên quiz luôn bị từ chối ba lần."""
        text = '<pre><code class="language-plaintext">Khách gửi yêu cầu, kho kiểm tra</code></pre>'
        code = '<pre><code class="language-python">total = 1 + 2</code></pre>'
        self.assertEqual(self._languages_run(text), [])
        self.assertEqual(self._languages_run(text.replace("plaintext", "cpp")), [])
        self.assertEqual(self._languages_run(text + code), ["python"])  # khối chạy được đứng sau vẫn được chạy

    def test_ma_khong_co_bo_chay_duoc_bao_la_bi_bo_qua(self):
        """Thiếu công cụ kiểm thì phải nói rõ là chưa kiểm: trang C++ sai cú pháp từng được duyệt mà nhật ký không có dòng nào."""
        def block(lang, code="int main( { return 0 }"):
            return f'<pre><code class="language-{lang}">{code}</code></pre>'

        self.assertEqual(self._languages_run(block("cpp") + block("kotlin") + block("cpp") + block("plaintext")), [])
        self.assertEqual(len(self.skipped), 1, self.skipped)
        self.assertIn("cpp, kotlin", self.skipped[0])
        self.assertIn("không có bộ chạy", self.skipped[0])
        self.assertNotIn("plaintext", self.skipped[0])
        self._languages_run(block("plaintext"))
        self.assertEqual(self.skipped, [])
        # Bộ dựng ghi mã của công nghệ chưa có bộ tô màu dưới nhãn plaintext kèm data-code: vẫn là mã, nêu tên công nghệ.
        self._languages_run(block("plaintext").replace("<code ", '<code data-code="1" '))
        self.assertEqual(len(self.skipped), 1)
        self.assertIn("uml", self.skipped[0])

    def test_khoi_chay_duoc_khong_che_khoi_khong_co_bo_chay(self):
        """Một lệnh bash hoặc một khối sql trên trang từng làm mất dòng báo của toàn bộ mã C++, Kotlin không ai kiểm."""
        def block(lang, code, attr=""):
            return f'<pre><code {attr}class="language-{lang}">{code}</code></pre>'

        cpp, build = "int main( { return 0 }", block("bash", "g++ main.cpp -o main")
        for page, ran, missing in (
            (block("cpp", cpp) + build, ["bash"], "cpp"),
            (block("kotlin", "fun main( {}") + block("sql", "SELECT id FROM orders;"), ["sql"], "kotlin"),
            (block("plaintext", cpp, 'data-code="1" ') + build, ["bash"], "uml"),
        ):
            with self.subTest(missing=missing):
                self.assertEqual(self._languages_run(page), ran)
                self.assertEqual(len(self.skipped), 1, self.skipped)
                self.assertIn(f"không có bộ chạy cho {missing}", self.skipped[0])
                self.assertNotIn(ran[0], self.skipped[0])

    def test_khoi_chay_duoc_nhung_khong_duoc_chay_cung_bi_bao(self):
        """Chỉ khối chạy được đầu tiên được chạy thử: các khối còn lại phải được nói là chưa chạy, cùng một dòng."""
        def block(lang, code):
            return f'<pre><code class="language-{lang}">{code}</code></pre>'

        python, output = block("python", "total = 1 + 2"), block("plaintext", "3")
        self.assertEqual(self._languages_run(python + output), ["python"])
        self.assertEqual(self.skipped, [])  # mọi khối mã đều được chạy
        self.assertEqual(self._languages_run(python + block("python", "total = (") + block("sql", "SELEC 1 FROM x") + block("cpp", "int x")), ["python"])
        self.assertEqual(len(self.skipped), 1, self.skipped)
        self.assertIn("không có bộ chạy cho cpp", self.skipped[0])
        self.assertIn("2 khối chưa được chạy thử (python, sql)", self.skipped[0])
        self.assertIn("Chỉ 1/4 khối mã được chạy thử", self.skipped[0])

    def test_khoi_dau_qua_ngan_khong_duoc_chay_thi_phai_bao(self):
        """Khối chạy được đầu tiên quá ngắn nên không chạy: từng không có dòng nào nói là chưa kiểm."""
        def block(lang, code):
            return f'<pre><code class="language-{lang}">{code}</code></pre>'

        self.assertEqual(self._languages_run(block("python", "x = 1")), [])
        self.assertEqual(len(self.skipped), 1, self.skipped)
        self.assertIn("Chỉ 0/1 khối mã được chạy thử", self.skipped[0])
        self.assertIn("1 khối chưa được chạy thử (python)", self.skipped[0])


if __name__ == "__main__":
    unittest.main()


class TestPmUpdaterImport(unittest.TestCase):
    def test_rule_fixer_chay_khong_loi_import(self):
        import json

        from agents.reviewer_agents import apply_smart_pedagogical_rule_fixes

        out = apply_smart_pedagogical_rule_fixes(json.dumps([{"title": "S", "lessons": []}]), "Python")
        self.assertIsInstance(out, str)
        self.assertIsInstance(json.loads(out), list)


def test_khong_con_ham_chon_chu_de_theo_so_buoi_cung():
    """Bảng cứng 'số buổi -> chủ đề' (chỉ hợp một khóa học) đã bị gỡ khỏi gói agents."""
    import agents.creator_agents as creator_agents
    import agents.creators as creators
    import agents.creators.common_utils as common_utils

    for module in (creator_agents, creators, common_utils):
        assert not hasattr(module, "get_base_topic_key")
        assert not hasattr(module, "get_base_topic_key_for_core")
