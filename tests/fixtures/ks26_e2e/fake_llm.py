"""LLM giả cho kiểm thử đầu cuối: trả lời theo tên agent và nội dung yêu cầu, báo lỗi với yêu cầu chưa biết.

Mọi yêu cầu được ghi vào một tệp JSONL (cả lời nhắc), để kiểm thử đếm lời gọi và so lời nhắc giữa các lượt chạy.
"""
from __future__ import annotations

import json
import os
import random
import re
import threading
from pathlib import Path

# Tên thư mục tiếng Anh theo khóa (buổi, lesson); buổi không có trong bảng thì là lỗi của kiểm thử.
_TITLES = {
    ("Session 01", ""): "Core Ideas", ("Session 01", "Lesson 01"): "First Steps", ("Session 01", "Lesson 02"): "Next Steps",
    ("Session 02", ""): "Guided Practice", ("Session 02", "Lesson 01"): "Practice Tasks",
    ("Session 03", ""): "Going Further", ("Session 03", "Lesson 01"): "Combined Rules",
    ("Session 04", ""): "Midterm Exam", ("Session 05", ""): "Order Hackathon", ("Session 06", ""): "Order Project",
}
_WORDS = ("sách", "vở", "bút", "lớp", "bạn", "nhóm", "giờ", "ngày", "tuần", "bước", "trang", "cây", "hoa", "quả", "bóng", "cờ",
          "đàn", "ảnh", "vé", "xe", "đường", "phòng", "bàn", "ghế", "tủ", "áo", "giày", "mũ", "nước", "đèn")
_SCENES = ("Lan soạn danh sách", "Minh sắp xếp hồ sơ", "Thư viện kiểm kê", "Câu lạc bộ chuẩn bị", "Đội bóng ghi chép",
           "Nhóm học tập phân loại", "Cửa hàng đóng gói", "Bếp ăn lên lịch")


class UnknownRequest(BaseException):
    """Yêu cầu LLM chưa có câu trả lời. Kế thừa BaseException để `except Exception` của pipeline không nuốt mất."""


def _dump(value) -> str:
    return json.dumps(value, ensure_ascii=False)


class FakeLLM:
    def __init__(self, answers_path: Path, log_path: Path, long_reading: bool = False,
                 reject_quiz: bool = False, raise_for: str = "", kill_at: str = "", reject_reading: str = "", empty_quiz: str = ""):
        self.answers = json.loads(Path(answers_path).read_text(encoding="utf-8"))
        self.log_path = Path(log_path)
        self.long_reading = long_reading
        self.reject_quiz = reject_quiz
        self.raise_for = raise_for  # "Session 01/Lesson 02": blueprint và bài đọc của lesson này hỏng vì lỗi dịch vụ
        self.kill_at = kill_at  # "Session 01/Lesson 02/Sandbox_Agent": tiến trình chết ngay khi agent này được gọi cho lesson đó
        self.reject_reading = reject_reading  # "Session 01/Lesson 01": người phản biện từ chối bài đọc của lesson này (cổng máy vẫn đạt)
        self.empty_quiz = empty_quiz  # "Session 01/Lesson 01": không trả câu quiz nào cho lesson này
        self._lock = threading.Lock()

    # -------------------------------------------------------------- cửa vào
    def call_llm(self, system_prompt, user_prompt, json_mode=False, agent_name="Unknown Agent", session_id="", lesson_id="",
                 response_schema=None) -> str:
        self._record(agent_name, session_id, lesson_id, system_prompt, user_prompt)
        name = re.sub(r"_Att\d+$", "", agent_name)
        if self.kill_at and self.kill_at == f"{session_id}/{lesson_id}/{name}":
            os._exit(9)
        handler = getattr(self, "_on_" + re.sub(r"\W+", "_", name).lower(), None)
        if handler is None:
            self._unknown(agent_name, user_prompt)
        if name == "Reading_Creator_SSOT" and self.raise_for == f"{session_id}/{lesson_id}":
            raise RuntimeError("Dịch vụ LLM giả ngừng trả lời")
        if name == "UX_Reviewer" and self.reject_reading == f"{session_id}/{lesson_id}":
            return _dump({"status": "REJECTED", "feedback": "Giải thích sai khái niệm"})
        if name == "Quiz_Agent" and self.empty_quiz == f"{session_id}/{lesson_id}":
            return "[]"
        try:
            return handler(system_prompt, user_prompt)
        except BaseException as err:  # câu trả lời viết sẵn không khớp yêu cầu: pipeline có thể nuốt lỗi này, nhật ký thì không
            self._record("UNKNOWN", session_id, lesson_id, f"{agent_name}: {type(err).__name__}: {err}", user_prompt)
            raise

    def call_llm_with_images(self, system_prompt, user_prompt, image_paths, agent_name="Vision_Agent", session_id="", lesson_id="") -> str:
        self._record(agent_name, session_id, lesson_id, system_prompt, user_prompt)
        if agent_name != "Image_Gate":
            self._unknown(agent_name, user_prompt)
        return _dump({"has_text": False, "has_chart_or_diagram": False, "is_scene": True, "is_dramatic": False, "description": "Một cửa hàng"})

    def _record(self, agent, session_id, lesson_id, system, user) -> None:
        row = _dump({"agent": agent, "session": session_id, "lesson": lesson_id, "system": system, "user": user})
        with self._lock, open(self.log_path, "a", encoding="utf-8") as f:
            f.write(row + "\n")

    def _unknown(self, agent, user_prompt):
        self._record("UNKNOWN", "", "", agent, user_prompt)  # kiểm thử đọc lại dòng này kể cả khi luồng con nuốt ngoại lệ
        raise UnknownRequest(f"LLM giả chưa biết trả lời agent '{agent}': {user_prompt[:300]}")

    @staticmethod
    def _need(text: str, *keys: str) -> None:
        """Yêu cầu phải còn nêu các khóa mà câu trả lời viết sẵn cung cấp; đổi lược đồ mà quên câu trả lời thì báo lỗi."""
        missing = [k for k in keys if k not in text]
        if missing:
            raise UnknownRequest(f"Yêu cầu không còn nêu khóa {missing}; cập nhật câu trả lời của LLM giả")

    # -------------------------------------------------------------- lập kế hoạch
    def _on_course_title_translator(self, system, user):
        rows = json.loads(user)["titles"]
        return _dump({"titles": [{"session_id": r["session_id"], "lesson_id": r["lesson_id"],
                                  "title_en": _TITLES[r["session_id"], r["lesson_id"]]} for r in rows]})

    def _on_objective_architect_agent(self, system, user):
        self._need(user, "student_profile_outcome", "blooms_taxonomy")
        title = re.search(r'"session_title": "(.*)"', user).group(1)
        return _dump({"session_title": title, "student_profile_outcome": "Sinh viên tự làm được bài tập của buổi học.",
                      "blooms_taxonomy": {"remembering_understanding": ["Nêu được ý chính của bài"],
                                          "applying_analyzing": ["Áp dụng ý chính vào một bài nhỏ"],
                                          "evaluating_creating": ["Tự kiểm tra kết quả của mình"]}})

    def _on_objective_reviewer_agent(self, system, user):
        self._need(user, "status", "score", "feedback")
        return _dump({"status": "APPROVED", "score": 9, "feedback": ""})

    def _on_prerequisiteguard_conceptextractor(self, system, user):
        self._need(user, "concept_name", "introduced_in_session", "introduced_in_lesson")
        sessions, _ = json.JSONDecoder().raw_decode(user, user.index("["))
        concepts = {}
        for s in sessions:
            for lesson in s["lessons"]:
                cid = f"{s['session_id']}_{lesson['lesson_id']}".lower().replace(" ", "_")
                concepts[cid] = {"concept_id": cid, "concept_name": lesson["title"], "introduced_in_session": s["session_id"],
                                 "introduced_in_lesson": lesson["lesson_id"], "tech_stack": "", "level": "basic", "related_concepts": []}
        return _dump(concepts)

    def _on_scheduler_agent(self, system, user):
        self._need(user, "lesson_num", "cognitive_load_minutes")
        return _dump({"session_title": "Kế hoạch buổi học", "lessons": [
            {"lesson_num": 1, "topic": "Áp dụng ý chính vào một bài nhỏ",
             "cognitive_load_minutes": {"html_reading": 15, "video_lecture": 10, "quiz_practice": 25}}]})

    def _on_knowledge_base_agent(self, system, user):
        self._need(user, "concepts", "code_samples")
        return _dump({"session_title": re.search(r'"session_title": "(.*)",\s*\n\s*"concepts"', user).group(1),
                      "concepts": {"ý chính": self.answers["reading"]["section2_title"]}, "code_samples": {"mẫu": "xem bài đọc"}})

    # -------------------------------------------------------------- bản nháp nội dung
    def _on_creator_agent_stage1(self, system, user):
        keys = ("problem_title", "problem", "analysis_title", "analysis", "solution_title", "solution", "example", "example_good",
                "example_bad", "resolve_title", "resolve", "summary")
        self._need(user, *keys)
        return _dump({k: f"Nội dung nháp của phần {k}" for k in keys})

    def _on_creator_agent_stage2(self, system, user):
        return _dump({"self_test": [], "references": [], "quiz": [],
                      "lab": {"title": "Lab", "objectives": [], "steps": [], "checklist": []}, "visualizer": {}})

    def _on_blueprint_creator(self, system, user):
        self._need(system, "real_world_scenario", "key_concepts", "progressive_examples", "gotchas_and_errors")
        text = self.answers["reading"]
        return _dump({"lesson_slug": "bai-hoc", "lesson_title": text["section1_title"],
                      "real_world_scenario": {"name": text["section1_title"], "description": text["section2_title"]},
                      "key_concepts": [{"concept_name": text["section2_title"], "description": "Ý chính", "raw_code_snippet": ""}],
                      "progressive_examples": [{"example_id": f"3.{i}", "title": s, "requirement": s, "raw_code": ""}
                                               for i, s in enumerate(text["example_summaries"], 1)],
                      "gotchas_and_errors": []})

    # -------------------------------------------------------------- bài đọc và phần đi kèm
    def _on_reading_creator_ssot(self, system, user):
        self._need(system + user, "section1_title", "problem_html", "knowledge_html", "example_html", "notes_html", "self_test_questions",
                   "learn_with_ai", "example_summaries")
        reading = dict(self.answers["reading"])
        if '"orientation_parts"' in system + user:
            reading["orientation_parts"] = self.answers["orientation_parts"]
        if self.long_reading:
            filler = "".join(f"<p>Đoạn kể thêm số {i} nhắc lại việc của cửa hàng bằng lời khác cho dài bài.</p>" for i in range(70))
            reading["problem_html"] += filler
        return _dump(reading)

    def _on_ux_reviewer(self, system, user):
        self._need(user, "status", "feedback")
        return _dump({"status": "APPROVED", "feedback": ""})

    def _on_quiz_agent(self, system, user):
        tags = [q["question_type"] for q in self.answers["lesson_quiz"]]
        self._need(user, ", ".join(tags), "correct_option_index", "instant_feedback", "time_limit_sec")
        return _dump([{"stt": i, **q} for i, q in enumerate(self.answers["lesson_quiz"], 1)])

    def _on_sandbox_agent(self, system, user):
        self._need(user, "Quiz JSON", "status", "feedback")
        if self.reject_quiz:
            return _dump({"status": "REJECTED", "feedback": "Câu 2 có hai phương án đúng"})
        return _dump({"status": "APPROVED", "feedback": ""})

    def _on_reading_questions_agent(self, system, user):
        self._need(user, '"questions"', '"explanation"')
        return _dump({"questions": [{"id": i, **q} for i, q in enumerate(self.answers["reading_questions"], 1)]})

    # -------------------------------------------------------------- rút kinh nghiệm sau một lesson bị từ chối
    def _on_knowledge_memory_agent(self, system, user):
        self._need(user, "rule_text", "error_category", "severity")
        return _dump([{"rule_text": "Giữ bài đọc trong giới hạn số từ đã nêu.", "error_category": "format_violation",
                       "severity": "MAJOR", "scope": "html", "example_bad": "", "example_good": ""}])

    def _on_lessons_learned_agent(self, system, user):
        return "Giữ bài đọc trong giới hạn số từ đã nêu."

    # -------------------------------------------------------------- quiz đầu giờ, cuối giờ
    def _on_session_quiz_agent(self, system, user):
        self._need(system, "question_content", "explanation_answer_1", "isCorrect")
        count = int(re.search(r"EXACTLY (\d+) multiple-choice", system).group(1))
        stt = int(re.search(r"Starting STT: (\d+)", system).group(1))
        topic = re.search(r"for topic '(.*?)' using", system, re.S).group(1)
        return _dump([self._session_question(topic, stt + i) for i in range(count)])

    @staticmethod
    def _session_question(topic: str, stt: int) -> dict:
        rnd = random.Random(f"{topic}|{stt}")  # cùng yêu cầu thì cùng câu, không phụ thuộc thứ tự luồng
        return {"STT": stt, "question_content": f"{rnd.choice(_SCENES)} với {' '.join(rnd.sample(_WORDS, 20))}?",
                "answer_1": "Làm lần lượt từng mục", "explanation_answer_1": "Đúng vì mỗi mục được xét một lần.",
                "answer_2": "Chỉ xét mục cuối cùng", "explanation_answer_2": "Sai vì bỏ sót các mục trước đó.",
                "answer_3": "Bỏ qua mục đầu tiên", "explanation_answer_3": "Sai vì mục đầu cũng cần được xét.",
                "answer_4": "Xét mỗi mục hai lượt", "explanation_answer_4": "Sai vì lượt thứ hai không cần thiết.",
                "isCorrect": 1, "difficulty": "", "category": ""}
