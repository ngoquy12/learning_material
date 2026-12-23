"""
Một nguồn duy nhất quyết định "lesson này có phải bài định hướng không".

Lần chạy thật (môn Cấu trúc dữ liệu và giải thuật, Session 01 - Lesson 01 "Giới thiệu
môn học và vai trò của thuật toán") cho thấy ba nơi trả lời câu hỏi này khác nhau:
- bộ sinh bài đọc không hỏi gì cả nên sinh bài lập trình (14 khối code, bộ mô phỏng 2.4);
- vòng thử lại trong reviewer truyền `lesson_type = session_kind = "THEORY"`, mà
  `detect_session_type` trả ngay THEORY khi thấy loại tường minh, bỏ qua tiêu đề;
- validator chạy sau (harness) chỉ có tiêu đề nên lại coi là ĐỊNH HƯỚNG.

KS26: khi đã biết loại buổi thì chỉ buổi khai báo Định hướng đi luồng định hướng; từ khoá trong
tiêu đề/chi tiết chỉ dùng khi không có loại buổi (công cụ độc lập như cổng kiểm).

Các test ở đây khoá lại: cùng một lesson thì mọi nơi trả cùng một câu trả lời, lesson
thường không bị ảnh hưởng, và vòng rút gọn nói rõ cần cắt bao nhiêu.
"""

import io
import json
import unittest
from contextlib import redirect_stdout
from unittest import mock

from core.reading_budget import READING_WORD_CAP, measure_html
from core import session_types
from core.session_types import SessionType, detect_session_type


def is_orientation_lesson(*args, **kwargs):
    return session_types.is_orientation_lesson(*args, **kwargs)

ORIENT_TITLE = "Giới thiệu môn học và vai trò của thuật toán"
ORIENT_DETAILS = (
    "Định hướng môn học, sản phẩm cuối môn và mức sử dụng AI (AI-0/AI-2); thuật toán là gì, "
    "vì sao cần đánh giá hiệu quả thuật toán (ví dụ: tìm tên trong danh bạ)"
)
# Tiêu đề trung tính, chỉ phần chi tiết PM nói đây là buổi định hướng.
NEUTRAL_TITLE = "Vai trò của thuật toán"

NORMAL_TITLE = "Đếm số bước và ký hiệu Big-O"
NORMAL_DETAILS = "Đếm số phép toán cơ bản, quy tắc bỏ hằng số và số hạng bậc thấp"


class TestOneSourceOfTruth(unittest.TestCase):
    def test_classifier_nhan_bai_dinh_huong(self):
        from core.renderers.reading.lesson_classifier import classify_reading_type

        self.assertEqual(classify_reading_type(ORIENT_TITLE, ORIENT_DETAILS)["type"], "ORIENTATION_LESSON")

    def test_classifier_dung_chung_tu_khoa_voi_session_types(self):
        # "giới thiệu môn học" có trong danh sách của core.session_types nhưng không có
        # trong bản sao tín hiệu cũ của classifier.
        from core.renderers.reading.lesson_classifier import classify_reading_type

        self.assertEqual(classify_reading_type(ORIENT_TITLE, "")["type"], "ORIENTATION_LESSON")

    def test_detect_session_type_nhan_bai_dinh_huong(self):
        self.assertIs(
            detect_session_type({"session_title": ORIENT_TITLE, "lesson_details": ORIENT_DETAILS}),
            SessionType.ORIENTATION,
        )

    def test_detect_session_type_xet_ca_chi_tiet_lesson(self):
        self.assertIs(
            detect_session_type({"session_title": NEUTRAL_TITLE, "lesson_details": ORIENT_DETAILS}),
            SessionType.ORIENTATION,
        )

    def test_buoi_da_khai_bao_loai_khac_thi_tu_khoa_khong_doi_luong(self):
        # KS26: chỉ buổi khai báo Định hướng được miễn quy tắc bài đọc.
        for kind in ("THEORY", "PRACTICE", SessionType.THEORY):
            self.assertFalse(is_orientation_lesson(ORIENT_TITLE, ORIENT_DETAILS, session_kind=kind))
            self.assertFalse(is_orientation_lesson(NEUTRAL_TITLE, ORIENT_DETAILS, session_kind=kind))

    def test_khong_biet_loai_buoi_thi_moi_xet_tu_khoa(self):
        for kind in ("", None):
            self.assertTrue(is_orientation_lesson(ORIENT_TITLE, "", session_kind=kind))
            self.assertTrue(is_orientation_lesson(NEUTRAL_TITLE, ORIENT_DETAILS, session_kind=kind))

    def test_buoi_dinh_huong_thi_moi_lesson_deu_dinh_huong(self):
        self.assertTrue(is_orientation_lesson(NORMAL_TITLE, NORMAL_DETAILS, session_kind="ORIENTATION"))

    def test_lesson_dau_mon_khong_bi_tu_khoa_chuyen_sang_luong_dinh_huong(self):
        from agents.creators.video_script_creator import classify_video_lesson_type
        from core.renderers.reading.lesson_classifier import classify_reading_type

        self.assertFalse(is_orientation_lesson(ORIENT_TITLE, ORIENT_DETAILS, "THEORY", True))
        self.assertNotEqual(
            classify_reading_type(ORIENT_TITLE, ORIENT_DETAILS, "THEORY", True)["type"], "ORIENTATION_LESSON")
        self.assertNotEqual(classify_video_lesson_type(ORIENT_TITLE, ORIENT_DETAILS, "THEORY", True), "Giới thiệu")
        # Buổi khai báo Định hướng vẫn đi luồng định hướng.
        self.assertTrue(is_orientation_lesson(ORIENT_TITLE, ORIENT_DETAILS, "ORIENTATION", True))

    def test_lesson_thuong_khong_phai_dinh_huong_o_moi_noi(self):
        from core.renderers.reading.lesson_classifier import classify_reading_type

        self.assertNotEqual(classify_reading_type(NORMAL_TITLE, NORMAL_DETAILS)["type"], "ORIENTATION_LESSON")
        self.assertIsNot(
            detect_session_type({"session_title": NORMAL_TITLE, "lesson_details": NORMAL_DETAILS}),
            SessionType.ORIENTATION,
        )
        self.assertFalse(is_orientation_lesson(NORMAL_TITLE, NORMAL_DETAILS, session_kind="THEORY"))

    def test_chi_tiet_cua_buoi_khong_lam_doi_loai_buoi(self):
        # detect_session_type vẫn được gọi trên dict buổi học từ PM; khoá "details" của
        # buổi (nếu có) KHÔNG được xét để không đổi cách phân loại buổi đang có.
        self.assertIs(
            detect_session_type({"title": "Session 02 - Mảng", "details": "định hướng"}),
            SessionType.THEORY,
        )

    def test_huong_dan_dinh_huong_khong_hardcode_cong_cu_hay_ten_bai(self):
        from core.renderers.reading.lesson_classifier import classify_reading_type

        guide = classify_reading_type(ORIENT_TITLE, ORIENT_DETAILS)["prompt_guideline"]
        self.assertNotIn("Cursor", guide)
        self.assertNotIn("Tổng quan lộ trình và Demo sản phẩm", guide)


class TestValidatorUsesSameSource(unittest.TestCase):
    def _orientation_page_with_code(self):
        return (
            "<html><body><h1>Bài</h1>"
            "<section id='section-1'><p>Tổng quan lộ trình môn học. Phương pháp học tập. Sản phẩm cuối môn.</p>"
            + "<p>" + " ".join(["từ"] * 3000) + "</p></section>"
            "<div class='pyodide-editor'></div><button onclick='runCode()'>Chạy</button>"
            "</body></html>"
        )

    def test_validator_coi_la_dinh_huong_khi_buoi_khai_bao_dinh_huong(self):
        from core.validators.reading_validator import validate_reading_material

        _, errors = validate_reading_material(
            self._orientation_page_with_code(),
            {
                "lesson_title": ORIENT_TITLE,
                "lesson_details": ORIENT_DETAILS,
                "lesson_type": "ORIENTATION",
                "tech_stack": "python",
                "enforce_word_budget": True,
            },
        )
        self.assertTrue(any("CẤM tạo code demo" in e for e in errors), errors)
        self.assertFalse(any("5 Section" in e for e in errors), errors)

    def test_validator_lesson_thuong_khong_doi(self):
        from core.validators.reading_validator import validate_reading_material

        _, errors = validate_reading_material(
            self._orientation_page_with_code(),
            {"lesson_title": NORMAL_TITLE, "lesson_type": "THEORY", "tech_stack": "python"},
        )
        self.assertTrue(any("5 Section" in e for e in errors), errors)
        self.assertFalse(any("CẤM tạo code demo" in e for e in errors), errors)


class TestReviewerMetadata(unittest.TestCase):
    def _captured_metadata(self, title, details, session_kind="THEORY", **extra):
        from agents import reviewer_agents

        seen = {}

        def fake_validate(kind, content, metadata):
            seen.update(metadata)
            return False, ["dừng ở đây"]

        state = {
            "session_id": "Session 01",
            "lesson_id": "Lesson 01",
            "tech_stack": "python",
            "session_kind": session_kind,
            **extra,
            "html_content": "<html></html>",
            "core_ssot": {"session_title": title, "lesson_details": details},
        }
        with mock.patch.object(reviewer_agents, "validate_resource", fake_validate), redirect_stdout(io.StringIO()):
            reviewer_agents.html_ux_reviewer(state)
        return seen

    def test_vong_thu_lai_truyen_is_orientation_dung(self):
        meta = self._captured_metadata(ORIENT_TITLE, ORIENT_DETAILS, "ORIENTATION")
        self.assertTrue(meta.get("is_orientation"))
        self.assertEqual(meta.get("lesson_details"), ORIENT_DETAILS)

    def test_vong_thu_lai_buoi_ly_thuyet_khong_theo_tu_khoa(self):
        self.assertFalse(self._captured_metadata(ORIENT_TITLE, ORIENT_DETAILS).get("is_orientation"))

    def test_vong_thu_lai_lesson_dau_mon_ap_quy_tac_bai_thuong(self):
        meta = self._captured_metadata(ORIENT_TITLE, ORIENT_DETAILS, is_first_lesson=True)
        self.assertTrue(meta.get("is_first_lesson"))
        self.assertFalse(meta.get("is_orientation"))

    def test_vong_thu_lai_lesson_thuong(self):
        self.assertFalse(self._captured_metadata(NORMAL_TITLE, NORMAL_DETAILS).get("is_orientation"))


class TestReadingCreatorRouting(unittest.TestCase):
    LLM_JSON = {
        "section1_title": "Vì sao cần học môn này",
        "section2_title": "Thuật toán là gì",
        "problem_html": "<p>Tình huống tìm tên trong danh bạ.</p>",
        "knowledge_html": "<h3>2.1. Thuật toán</h3><p>Giải thích.</p><pre><code class='language-python'>print(1)</code></pre>",
        "interactive_visualizer": {
            "is_applicable": True,
            "title": "2.4. Mô phỏng cơ chế vận hành từng bước",
            "explanation": "x",
            "code_lines": ["x = 1"],
            "variables": [{"name": "x", "label": "x"}],
            "steps": [{"line": 1, "ram": {"x": "1"}, "log": "<div>x</div>"}],
        },
        "example_html": "<h3>3.1. Ví dụ</h3><pre><code class='language-python'>x = 1</code></pre>",
        "notes_html": "<h3>4.1. Tổng kết</h3><p>Ý chính.</p>",
        "references": [],
        "self_test_questions": [],
    }

    def _generate(self, title, details, session_kind="THEORY", **extra):
        import tempfile
        from pathlib import Path

        from agents.creators import reading_creator

        captured = {}

        def fake_llm(system_prompt, user_prompt, **kwargs):
            captured["system"] = system_prompt
            captured["user"] = user_prompt
            return json.dumps(self.LLM_JSON, ensure_ascii=False)

        tmp = tempfile.mkdtemp()
        state = {
            "session_id": "Session 01",
            "lesson_id": "Lesson 01",
            "tech_stack": "python",
            "session_kind": session_kind,
            **extra,
            "core_ssot": {"session_title": title, "lesson_details": details},
            "lesson_blueprint": {
                "real_world_scenario": {"name": "Danh bạ", "description": "Tìm tên"},
                "key_concepts": [{"concept_name": "Thuật toán", "description": "d", "raw_code_snippet": "def find(): pass"}],
                "progressive_examples": [{"example_id": "3.1", "raw_code": "def demo_code(): pass"}],
                "gotchas_and_errors": [{"code_bad": "bad_code_x()", "code_good": "good_code_y()"}],
            },
        }
        with mock.patch.object(reading_creator, "call_llm", fake_llm), \
             mock.patch("agents.creator_agents.get_lesson_dir", lambda s: Path(tmp)), \
             mock.patch("agents.creators.common_utils.generate_image_api", lambda *a, **k: False), \
             redirect_stdout(io.StringIO()):
            html = reading_creator.generate_reading_html(
                session_id="Session 01",
                lesson_id="Lesson 01",
                lesson_title=title,
                lesson_details=details,
                expected_output="",
                tech_stack="python",
                state=state,
            )
        return html, captured

    def test_bai_dinh_huong_dung_prompt_dinh_huong_va_noi_dung_pm(self):
        html, prompts = self._generate(ORIENT_TITLE, ORIENT_DETAILS, "ORIENTATION")
        both = prompts["system"] + prompts["user"]
        self.assertIn("ORIENTATION LESSON", both)
        self.assertIn(ORIENT_DETAILS, prompts["user"])
        self.assertIn("thuật toán là gì", prompts["user"])
        # Không còn hợp đồng "3 ví dụ code lũy tiến" của bài lập trình.
        self.assertNotIn("3.1 Minimal syntax", prompts["user"])
        # Ví dụ code của blueprint không được đưa vào bài định hướng.
        self.assertNotIn("demo_code", prompts["user"])
        self.assertNotIn("bad_code_x", prompts["user"])

    def test_bai_dinh_huong_khong_co_mo_phong_24_va_sandbox(self):
        import re

        html, _ = self._generate(ORIENT_TITLE, ORIENT_DETAILS, "ORIENTATION")
        # Mẫu trang luôn kèm hàm JS dùng chung (runVizStep...) trong <script>; thứ cần
        # vắng mặt là PHẦN TỬ trên trang.
        body = re.sub(r"<script\b[^>]*>.*?</script>", " ", html, flags=re.DOTALL | re.IGNORECASE)
        self.assertNotIn("sec-2-4", body)
        self.assertNotIn("Mô phỏng cơ chế vận hành từng bước", body)
        self.assertNotIn("viz-code-display", body)
        self.assertNotIn("pyodide-editor", body)
        self.assertNotIn("runCode(", body)
        self.assertNotIn("runVizStep(", body)

    def test_bai_dinh_huong_sinh_ra_qua_duoc_validator_dinh_huong(self):
        from core.validators.reading_validator import validate_reading_material

        html, _ = self._generate(ORIENT_TITLE, ORIENT_DETAILS, "ORIENTATION")
        _, errors = validate_reading_material(
            html, {"lesson_title": ORIENT_TITLE, "lesson_details": ORIENT_DETAILS,
                   "lesson_type": "ORIENTATION", "tech_stack": "python", "enforce_word_budget": True}
        )
        self.assertFalse(any("CẤM tạo code demo" in e for e in errors), errors)

    def test_buoi_ly_thuyet_tieu_de_dinh_huong_dung_prompt_bai_thuong(self):
        _, prompts = self._generate(ORIENT_TITLE, ORIENT_DETAILS)
        self.assertNotIn("ORIENTATION LESSON", prompts["system"] + prompts["user"])

    def test_video_va_phan_loai_theo_loai_buoi(self):
        from agents.creators.video_script_creator import classify_video_lesson_type
        from core.renderers.reading.lesson_classifier import classify_reading_type

        self.assertNotEqual(classify_video_lesson_type(ORIENT_TITLE, ORIENT_DETAILS, "THEORY"), "Giới thiệu")
        self.assertNotEqual(
            classify_reading_type(ORIENT_TITLE, ORIENT_DETAILS, "THEORY")["type"], "ORIENTATION_LESSON")

    def test_lesson_dau_mon_dung_prompt_bai_thuong(self):
        _, prompts = self._generate(ORIENT_TITLE, ORIENT_DETAILS, is_first_lesson=True)
        self.assertNotIn("ORIENTATION LESSON", prompts["system"] + prompts["user"])
        self.assertIn("3.1 Minimal syntax", prompts["user"])

    def test_bai_thuong_giu_nguyen_hanh_vi(self):
        _, prompts = self._generate(NORMAL_TITLE, NORMAL_DETAILS)
        self.assertNotIn("ORIENTATION LESSON", prompts["system"] + prompts["user"])
        self.assertIn("3.1 Minimal syntax", prompts["user"])
        self.assertIn("demo_code", prompts["user"])


class TestShrinkFeedback(unittest.TestCase):
    def test_thong_diep_rut_gon_neu_so_tu_cu_the(self):
        from core.validators.reading_validator import validate_reading_material

        words = 3000
        sections = "".join(
            f'<section id="section-{i}"><h2>{i}. Mục</h2><p>{" ".join(["từ"] * words) if i == 1 else "ý"}</p>'
            + ('<h3>a</h3><h3>b</h3><h3>c</h3><pre><code>x = 1</code></pre>' if i == 3 else "")
            + "</section>"
            for i in range(1, 6)
        )
        html = f"<!doctype html><html><body><h1>Bài</h1>{sections}</body></html>"
        actual = measure_html(html).words
        _, errors = validate_reading_material(
            html, {"lesson_title": NORMAL_TITLE, "tech_stack": "javascript", "enforce_word_budget": True}
        )
        msg = next(e for e in errors if e.startswith("Bài đọc quá dài"))
        self.assertIn(f"đang {actual} từ", msg)
        self.assertIn(f"<= {READING_WORD_CAP}", msg)
        self.assertIn(f"cắt khoảng {actual - READING_WORD_CAP} từ", msg)
        self.assertIn("bỏ ví dụ phụ", msg)

    def test_reviewer_luon_dua_loi_do_dai_vao_phan_hoi(self):
        # Phản hồi chỉ lấy vài lỗi đầu; lỗi độ dài nằm cuối danh sách thì bị cắt mất.
        from agents import reviewer_agents

        errs = ["lỗi 1", "lỗi 2", "lỗi 3", "Bài đọc quá dài (đang 2772 từ, cần <= 2000 từ)"]
        state = {
            "session_id": "Session 01",
            "lesson_id": "Lesson 01",
            "tech_stack": "python",
            "html_content": "<html></html>",
            "core_ssot": {"session_title": NORMAL_TITLE},
        }
        with mock.patch.object(reviewer_agents, "validate_resource", lambda *a: (False, errs)), \
             redirect_stdout(io.StringIO()):
            review = reviewer_agents.html_ux_reviewer(state)
        self.assertIn("đang 2772 từ", review["feedback"])


class TestExhaustedRetries(unittest.TestCase):
    def test_het_lan_thu_in_canh_bao_va_can_duyet_tay(self):
        from core import graph
        from core.artifact_status import ArtifactStatus

        class _Clean:
            is_clean = True

        def fake_writer(state):
            state["html_content"] = "<html>v</html>"
            state["artifacts_status"]["html"] = ArtifactStatus.PENDING
            return state

        rejected = {"status": "REJECTED", "feedback": "Bài đọc quá dài (đang 2772 từ, cần <= 2000 từ)"}
        buf = io.StringIO()
        with mock.patch.object(graph, "html_writer_agent", fake_writer), \
             mock.patch.object(graph, "html_ux_reviewer", lambda s: rejected), \
             mock.patch.object(graph, "audit_artifact_scope", lambda *a, **k: _Clean()), \
             mock.patch.object(graph, "write_state_artifacts_to_disk", lambda s: None), \
             mock.patch.object(graph, "save_state_checkpoint", lambda s: None), \
             redirect_stdout(buf):
            fn = getattr(graph.pipeline_html_production, "func", graph.pipeline_html_production)
            state = fn({"session_id": "Session 01", "lesson_id": "Lesson 01", "artifacts_status": {}, "review_logs": []})
        self.assertEqual(state["artifacts_status"]["html"], ArtifactStatus.PENDING_HUMAN_REVIEW)
        out = buf.getvalue()
        self.assertIn("CẦN DUYỆT TAY", out)
        self.assertIn("đang 2772 từ", out)

    def test_bao_cao_cuoi_liet_ke_don_vi_can_duyet_tay(self):
        from cli.publisher import print_generation_summary
        from core.artifact_status import ArtifactStatus

        summary = [
            {"session_id": "Session 01", "lesson_id": "Lesson 01", "title": ORIENT_TITLE,
             "html_file": "a", "slides_file": "b", "quiz_file": "c", "video_script_file": "d",
             "status": ArtifactStatus.PENDING_HUMAN_REVIEW, "review_count": 3},
            {"session_id": "Session 01", "lesson_id": "Lesson 02", "title": NORMAL_TITLE,
             "html_file": "a", "slides_file": "b", "quiz_file": "c", "video_script_file": "d",
             "status": ArtifactStatus.PUBLISHED, "review_count": 1},
        ]
        buf = io.StringIO()
        with redirect_stdout(buf):
            print_generation_summary(summary)
        out = buf.getvalue()
        tail = out[out.rfind("CẢNH BÁO"):] if "CẢNH BÁO" in out else ""
        self.assertIn("CẦN DUYỆT TAY", tail)
        self.assertIn("Lesson 01", tail)
        self.assertNotIn("Lesson 02", tail)

    def test_bao_cao_cuoi_khong_canh_bao_khi_moi_thu_dat(self):
        from cli.publisher import print_generation_summary
        from core.artifact_status import ArtifactStatus

        buf = io.StringIO()
        with redirect_stdout(buf):
            print_generation_summary([
                {"session_id": "Session 01", "lesson_id": "Lesson 02", "title": NORMAL_TITLE,
                 "html_file": "a", "slides_file": "b", "quiz_file": "c", "video_script_file": "d",
                 "status": ArtifactStatus.PUBLISHED, "review_count": 1},
            ])
        self.assertNotIn("CẦN DUYỆT TAY", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
