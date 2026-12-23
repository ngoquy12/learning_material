import random
import re
import json
from typing import List, Dict, Any, Optional, Sequence

from core.harness.quiz_rules import (
    ENTRANCE_PLAN,
    EXIT_PLAN,
    OLD_LESSON,
    find_referral_phrases,
)

MAX_ATTEMPTS = 3
_MAX_SAME_POSITION_RUN = 2
_LESSON_FIXED_TEMPLATE = [0, 1, 2, 3, 0]


def check_quiz_referral_violations(text: str) -> List[str]:
    """Các cụm viện dẫn nguồn trong `text`; danh sách cụm nằm ở core/harness/quiz_rules.py (nguồn duy nhất)."""
    return find_referral_phrases(text)


def count_valid_session_questions(questions: Sequence[Any]) -> int:
    """Số câu đủ đề và 4 phương án; câu rỗng hoặc sai dạng (mô hình trả rác) không được tính."""
    keys = ("question_content", "answer_1", "answer_2", "answer_3", "answer_4")
    return sum(
        1 for q in questions
        if isinstance(q, dict) and all(q.get(k) is not None and str(q[k]).strip() for k in keys)
    )


# --------------------------------------------------------------------------- cân bằng vị trí đáp án đúng
def balanced_targets(n: int, rng: Optional[random.Random] = None) -> List[int]:
    """Vị trí đích (0-3) của đáp án đúng cho `n` câu: dàn đều bốn vị trí, không quá 2 câu liên tiếp cùng vị trí,
    và với 5 câu không trùng mẫu cố định 0,1,2,3,0."""
    rng = rng or random
    pool: List[int] = []
    while len(pool) < n:
        block = [0, 1, 2, 3]
        rng.shuffle(block)
        pool += block
    pool = pool[:n]

    def acceptable(seq: Sequence[int]) -> bool:
        if n == len(_LESSON_FIXED_TEMPLATE) and list(seq) == _LESSON_FIXED_TEMPLATE:
            return False
        run = 1
        for a, b in zip(seq, seq[1:]):
            run = run + 1 if a == b else 1
            if run > _MAX_SAME_POSITION_RUN:
                return False
        return True

    for _ in range(200):
        rng.shuffle(pool)
        if acceptable(pool):
            break
    return pool


def _order_with_correct_at(correct: int, target: int, rng) -> List[int]:
    """Thứ tự mới của 4 phương án (chỉ số cũ) sao cho phương án đúng đứng ở `target`, các phương án nhiễu xáo ngẫu nhiên."""
    others = [i for i in range(4) if i != correct]
    rng.shuffle(others)
    return others[:target] + [correct] + others[target:]


def shuffle_options_and_explanations(q: Dict[str, Any], target: Optional[int] = None, rng: Optional[random.Random] = None) -> None:
    """Xáo 4 phương án session cùng lời giải tương ứng, cập nhật isCorrect (1-4).

    `target` (1-4) đặt đáp án đúng vào đúng vị trí đó; bỏ trống thì xáo hoàn toàn ngẫu nhiên.
    """
    rng = rng or random
    try:
        correct = int(q.get("isCorrect", 1)) - 1
    except (TypeError, ValueError):
        correct = 0
    correct = min(3, max(0, correct))
    order = _order_with_correct_at(correct, target - 1, rng) if target else rng.sample(range(4), 4)
    old = [(q.get(f"answer_{i}", ""), q.get(f"explanation_answer_{i}", "")) for i in range(1, 5)]
    for new_pos, old_pos in enumerate(order, 1):
        q[f"answer_{new_pos}"], q[f"explanation_answer_{new_pos}"] = old[old_pos]
    q["isCorrect"] = order.index(correct) + 1


def balance_session_answers(questions: List[Dict[str, Any]], rng: Optional[random.Random] = None) -> None:
    """Dàn đều vị trí đáp án đúng của cả bộ session (sửa tại chỗ); lời giải đi theo từng phương án."""
    rng = rng or random
    for q, target in zip(questions, balanced_targets(len(questions), rng)):
        shuffle_options_and_explanations(q, target=target + 1, rng=rng)


def balance_lesson_answers(items: List[Dict[str, Any]], rng: Optional[random.Random] = None) -> List[Dict[str, Any]]:
    """Bản sao bộ quiz lesson với vị trí đáp án đúng được dàn đều; `options` và `correct_option_index` luôn khớp nhau."""
    rng = rng or random
    out: List[Dict[str, Any]] = []
    targets = balanced_targets(len(items), rng)
    for item, target in zip(items, targets):
        new = dict(item)
        options = list(new.get("options") or [])
        correct = new.get("correct_option_index")
        if len(options) == 4 and isinstance(correct, int) and not isinstance(correct, bool) and 0 <= correct <= 3:
            order = _order_with_correct_at(correct, target, rng)
            new["options"] = [options[i] for i in order]
            new["correct_option_index"] = target
        out.append(new)
    return out


# --------------------------------------------------------------------------- sinh một lô câu hỏi session
_SESSION_PROMPT_HEAD = """You are a strict E-Learning Assessment Specialist at Rikkei Education.
Your task is to generate EXACTLY {sub_count} multiple-choice questions for topic '{topic_name}' using tech stack '{tech_stack}'.

METADATA OF THIS GROUP:
- Starting STT: {current_stt}
- Difficulty level: {difficulty}
- Category: "{category}"
- Bloom type of this group: {bloom}
{code_style}
DYNAMIC KNOWLEDGE BOUNDARY RULES:
{scope_prompt_formatted}

Output Format Requirement:
Return ONLY a raw JSON array containing exactly {sub_count} objects matching this schema:
[
  {{
    "STT": {current_stt},
    "question_content": "Nội dung câu hỏi tình huống thực tế...",
    "answer_1": "Phương án đúng",
    "explanation_answer_1": "Giải thích vì sao phương án này đúng...",
    "answer_2": "Phương án nhiễu",
    "explanation_answer_2": "Hiểu lầm khiến phương án này sai...",
    "answer_3": "Phương án nhiễu",
    "explanation_answer_3": "Hiểu lầm khiến phương án này sai...",
    "answer_4": "Phương án nhiễu",
    "explanation_answer_4": "Hiểu lầm khiến phương án này sai...",
    "isCorrect": 1,
    "difficulty": "{difficulty}",
    "category": "{category}"
  }}
]
Always place the correct answer in 'answer_1' and set 'isCorrect' to 1. The engine rebalances the correct-answer position after generation, so never cite option letters (A, B, C, D) or positions inside any explanation.
Do NOT wrap output in markdown code fences. Return raw JSON string only.
"""


def _build_session_system_prompt(tech_stack: str, **fields: Any) -> str:
    from core.code_style import code_style_prompt_block
    from core.skills import with_pipeline_rules

    block = code_style_prompt_block(tech_stack)
    prompt = _SESSION_PROMPT_HEAD.format(tech_stack=tech_stack, code_style=("\n" + block + "\n") if block else "", **fields)
    # Chuẩn quizz_session (khối PIPELINE-RULES trong SKILL.md) đi vào prompt; không chép tay quy tắc vào đây.
    return with_pipeline_rules(prompt, "quizz_session")


def _batch_errors(qs: List[Dict[str, Any]], forbidden_scope: str) -> List[str]:
    """Lỗi cụ thể của một lô: phạm vi bị cấm từ PM và mọi quy tắc quiz (viện dẫn, phương án cấm, từ cấm, mã nguồn)."""
    from core.scope_calculator import validate_text_against_scope
    from core.validators.quiz_validator import validate_quiz_json

    errors: List[str] = []
    forbidden_set = set(item.strip() for item in re.split(r'[,;\n•]', forbidden_scope) if item.strip()) if forbidden_scope else set()
    for k, q in enumerate(qs, 1):
        if not isinstance(q, dict):
            errors.append(f"Câu {k}: không phải đối tượng JSON")
            continue
        violations = validate_text_against_scope(json.dumps(q, ensure_ascii=False), forbidden_set)
        if violations:
            errors.append(f"Câu {k}: vi phạm khái niệm cấm từ PM ({', '.join(violations)})")
    errors += validate_quiz_json([q for q in qs if isinstance(q, dict)])[1]
    return errors


def review_edited_session_quiz(xlsx_path, forbidden_scope: str, label: str) -> List[str]:
    """
    Kiểm lại một bộ quiz buổi chờ duyệt mà có người đã sửa: cổng quiz_session và phạm vi bị cấm từ PM. Đạt thì gỡ tệp
    đánh dấu, chưa đạt thì cập nhật lý do; không bao giờ đụng vào chính bộ quiz.
    """
    import openpyxl

    from core.harness.gates.quiz import check_quiz_session
    from core.harness.options import VerifyOptions
    from core.quiz_excel import sync_lesson_quiz_marker
    from core.scope_calculator import validate_text_against_scope

    problems = [f.message for f in check_quiz_session(xlsx_path.parent, VerifyOptions()).findings if f.severity == "error"]
    try:
        _, *rows = openpyxl.load_workbook(xlsx_path).worksheets[0].iter_rows(values_only=True)
    except Exception as err:  # noqa: BLE001 - tệp hỏng hay đang mở: chưa kiểm được thì chưa đạt
        problems.append(f"không đọc được {xlsx_path.name}: {err}")
    else:
        forbidden = {item.strip() for item in re.split(r"[,;\n•]", forbidden_scope) if item.strip()}
        for k, row in enumerate((r for r in rows if any(r)), 1):
            violations = validate_text_against_scope("\n".join(str(v) for v in row if v), forbidden)
            if violations:
                problems.append(f"Câu {k}: vi phạm khái niệm cấm từ PM ({', '.join(violations)})")
    sync_lesson_quiz_marker(xlsx_path, problems)
    if problems:
        print(f"  [Bản sửa tay] {label}: chưa đạt kiểm duyệt, giữ nguyên và chờ duyệt tay (dùng --force để sinh lại). Lý do: {problems[0][:300]}")
    else:
        print(f"  [Bản sửa tay] {label}: kiểm lại đạt, giữ nguyên.")
    return problems


def _finalize(qs: List[Dict[str, Any]], current_stt: int, difficulty: str, category: str, bloom: str) -> None:
    for idx, q in enumerate(qs):
        q["STT"] = current_stt + idx
        q["difficulty"] = difficulty
        q["category"] = category
        if bloom:
            q["bloom"] = bloom
        if "isCorrect" not in q:
            q["isCorrect"] = 1


def generate_quiz_batch_via_llm(
    topic_name: str,
    tech_stack: str,
    count: int,
    difficulty: str,
    category: str,
    start_stt: int,
    forbidden_scope: str = "",
    allowed_scope: str = "",
    extra_context: str = "",
    bloom: str = "",
    exclude_scope: str = "",
    reading_digest: str = "",
    avoid_questions: Optional[List[str]] = None,
) -> List[Dict[str, Any]]:
    """Generates a batch of quiz questions via LLM using RAG content from local Vector DB and dynamic PM scope constraints.

    Mỗi lô được kiểm bằng cùng bộ quy tắc của cổng quiz; lỗi cụ thể của lần trước được trả lại cho model ở lần sau.
    Hết 3 lần mà vẫn vi phạm thì bộ câu của lần cuối được đánh dấu `needs_review` (kèm `review_reasons`) thay vì xuất bản im lặng.
    """
    import os
    gemini_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    openai_key = os.getenv("OPENAI_API_KEY") or os.getenv("LLM_API_KEY")

    if not (gemini_key or openai_key):
        raise RuntimeError("LLM API Key is missing. Cannot generate quiz dynamically.")

    from core.llm import call_llm
    from core.vector_store import get_vector_store

    rag_context = ""
    try:
        store = get_vector_store()
        matches = store.query(topic_name, k=3)
        if matches:
            rag_context = "\nNgữ cảnh tham chiếu từ Vector DB:\n" + "\n".join([m["text"] for m in matches])
    except Exception as e:
        print(f"  [Quiz Engine] Info: Could not load vector context - {e}")

    # Extract scope directives dynamically from PM without any hardcoded language keywords
    scope_prompt_rules = []
    if allowed_scope:
        scope_prompt_rules.append(f"PHẠM VI KIẾN THỨC ĐÃ HỌC TỪ PM MÔN HỌC (ALLOWED SCOPE): {allowed_scope}.")
        scope_prompt_rules.append("Nội dung câu hỏi và mã mẫu chỉ được phép sử dụng các kiến thức nằm trong phạm vi đã học này.")
    if forbidden_scope:
        scope_prompt_rules.append(f"PHẠM VI CẤM DÙNG TỪ PM HỌC PHẦN (FORBIDDEN SCOPE): {forbidden_scope}.")
        scope_prompt_rules.append("TUYỆT ĐỐI CẤM đưa bất kỳ khái niệm, cú pháp, đối tượng, phương thức hay thư viện nào thuộc PHẠM VI CẤM DÙNG trên vào câu hỏi, đáp án hay phần giải thích.")
    if extra_context:
        scope_prompt_rules.append(f"BỐI CẢNH CÁC BUỔI HỌC LÝ THUYẾT TRƯỚC ĐÓ (đã học, có thể dùng làm nền để ra câu hỏi 'bài cũ'): {extra_context}.")
    if exclude_scope:
        # Nhóm "bài cũ" chạy TRƯỚC buổi học: học viên chưa học nội dung của buổi này.
        scope_prompt_rules.append(
            f"NHÓM CÂU NÀY KIỂM TRA BÀI CŨ, LÀM TRƯỚC BUỔI HỌC: TUYỆT ĐỐI KHÔNG dùng khái niệm, kỹ thuật hay mã mẫu của buổi hiện tại "
            f"({exclude_scope}). Câu hỏi, mã mẫu và lời giải chỉ dùng kiến thức của các buổi trước.")
    if reading_digest:
        scope_prompt_rules.append(
            "NỘI DUNG BÀI ĐỌC CỦA BUỔI (nguồn sự thật): chỉ hỏi khái niệm, thuật ngữ và kỹ thuật có trong phần dưới đây; không hỏi "
            "kỹ thuật bài đọc không dạy; dùng đúng thuật ngữ và đúng kết luận của bài đọc." + chr(10) + reading_digest)
    scope_prompt_rules.append(
        "TUYỆT ĐỐI CẤM: (1) hỏi bất kỳ kiến thức nào chưa được dạy trong môn học (nằm ngoài ALLOWED SCOPE/bối cảnh các buổi học đã liệt kê ở trên); "
        "(2) hỏi kiến thức ngoài chương trình/giáo trình của môn học (kiến thức phổ thông chung chung, công nghệ/thư viện không liên quan đến khóa học)."
    )

    scope_prompt_formatted = "\n".join(scope_prompt_rules)
    avoid = list(avoid_questions or [])

    questions = []
    remaining = count
    current_stt = start_stt
    max_sub_batch = 3

    while remaining > 0:
        sub_count = min(max_sub_batch, remaining)
        sub_qs = []

        memory = ""
        if avoid:
            # Câu đã có của cả bộ 45 câu: lô mới không hỏi lại cùng tình huống, đoạn mã hay lỗi.
            memory = ("\nCÁC CÂU ĐÃ CÓ TRONG BỘ (KHÔNG hỏi lại cùng tình huống, cùng đoạn mã, cùng lỗi hay cùng ý; chọn khía cạnh khác):\n"
                      + "\n".join(f"- {q}" for q in avoid[-40:]))
        system_prompt = _build_session_system_prompt(
            tech_stack, sub_count=sub_count, topic_name=topic_name, current_stt=current_stt,
            difficulty=difficulty, category=category, bloom=bloom or "n/a",
            scope_prompt_formatted=scope_prompt_formatted + memory,
        )

        base_user_prompt = f"Hãy tạo đúng {sub_count} câu hỏi trắc nghiệm định dạng JSON chuẩn xác dựa trên ngữ cảnh kiến thức sau:\n{rag_context}"
        user_prompt = base_user_prompt
        last_qs: Optional[List[Dict[str, Any]]] = None
        last_errors: List[str] = []
        success = False
        for attempt in range(MAX_ATTEMPTS):
            try:
                response = call_llm(
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    agent_name=f"Session_Quiz_Agent_Att{attempt+1}",
                    session_id=category,
                    lesson_id=topic_name
                )

                if not response:
                    continue

                clean_json = response.strip()
                if clean_json.startswith("```json"):
                    clean_json = clean_json.split("```json", 1)[1]
                if clean_json.endswith("```"):
                    clean_json = clean_json.rsplit("```", 1)[0]
                clean_json = clean_json.strip()

                qs = json.loads(clean_json)
                if isinstance(qs, list) and len(qs) == sub_count and all(isinstance(q, dict) for q in qs):
                    errors = _batch_errors(qs, forbidden_scope)
                    if errors:
                        last_qs, last_errors = qs, errors
                        print(f"  [Quiz Audit] REJECTED sub-batch attempt {attempt+1}: {'; '.join(errors[:3])}")
                        user_prompt = base_user_prompt + "\n\n=== LỖI CỦA LẦN TRƯỚC (BẮT BUỘC SỬA) ===\n" + "\n".join(f"- {e}" for e in errors[:12])
                        continue
                    _finalize(qs, current_stt, difficulty, category, bloom)
                    sub_qs = qs
                    success = True
                    break
                else:
                    print(f"  [Session Quiz Agent] Attempt {attempt+1} got wrong number of questions: {len(qs) if isinstance(qs, list) else 'not a list'} instead of {sub_count}")
            except Exception as e:
                print(f"  [Session Quiz Agent] Attempt {attempt+1} failed to generate {sub_count} questions: {e}.")

        if not success:
            if last_qs is not None:
                reasons = [f"{topic_name} (độ khó {difficulty}): {e}" for e in last_errors[:12]]
                print(
                    f"  [Session Quiz Agent CẦN DUYỆT TAY] Lô {sub_count} câu '{topic_name}' vẫn vi phạm sau {MAX_ATTEMPTS} lần thử "
                    f"({'; '.join(last_errors[:3])}). Giữ bản cuối và đánh dấu cần duyệt tay."
                )
                _finalize(last_qs, current_stt, difficulty, category, bloom)
                for q in last_qs:
                    q["needs_review"] = True
                    q["review_reasons"] = reasons
                sub_qs = last_qs
            else:
                print(f"  [Session Quiz Agent Warning] Không sinh được lô {sub_count} câu hợp lệ về cấu trúc sau {MAX_ATTEMPTS} lần thử; bộ sẽ thiếu câu và cổng quiz_session sẽ báo.")
                return []

        questions.extend(sub_qs)
        avoid += [_question_summary(q) for q in sub_qs]
        remaining -= sub_count
        current_stt += sub_count

    return questions


def _question_summary(q: Dict[str, Any]) -> str:
    text = str(q.get("question_content") or q.get("question") or "")
    return re.sub(r"\s+", " ", text).strip()[:220]


def _topic_chunks(count: int, topics: List[str], size: int = 3) -> List[tuple]:
    """Chia `count` câu thành các lô tối đa `size` câu, xoay vòng qua `topics` để mọi lesson đều được hỏi."""
    chunks, i = [], 0
    while count > 0:
        n = min(size, count)
        chunks.append((n, topics[i % len(topics)]))
        count -= n
        i += 1
    return chunks


def _generate_from_plan(plan, topic_for, tech_stack: str, forbidden_scope: str, allowed_scope: str, ctx_for,
                        exclude_for=lambda cat: "", digest_for=lambda cat: "", topics_for=None) -> List[Dict[str, Any]]:
    questions: List[Dict[str, Any]] = []
    rotation: Dict[str, int] = {}
    for count, diff, cat, bloom in plan:
        topics = [t for t in (topics_for(cat) if topics_for else []) if t] or [topic_for(cat)]
        # Vị trí xoay vòng nối tiếp giữa các dòng kế hoạch: không nhóm nào dồn vào lesson đầu tiên.
        offset = rotation.get(cat, 0) % len(topics)
        chunks = _topic_chunks(count, topics[offset:] + topics[:offset])
        rotation[cat] = rotation.get(cat, 0) + len(chunks)
        for n, topic in chunks:
            start_stt = len(questions) + 1
            print(f"    -> Agent generating {n} questions (Diff {diff}, {bloom}) for '{topic}'...")
            q_batch = generate_quiz_batch_via_llm(
                topic_name=str(topic),
                tech_stack=tech_stack,
                count=n,
                difficulty=diff,
                category=cat,
                start_stt=start_stt,
                forbidden_scope=forbidden_scope,
                allowed_scope=allowed_scope,
                extra_context=ctx_for(cat),
                bloom=bloom,
                exclude_scope=exclude_for(cat),
                reading_digest=digest_for(cat),
                avoid_questions=[_question_summary(q) for q in questions],
            )
            if q_batch:
                questions.extend(q_batch)
    balance_session_answers(questions)
    for idx, q in enumerate(questions, 1):
        q["STT"] = idx
    return questions


def generate_entrance_quiz(
    session_id: str,
    current_topic: str,
    previous_topic: str,
    tech_stack: str,
    forbidden_scope: str = "",
    allowed_scope: str = "",
    previous_topics_context: str = "",
    current_session_scope: str = "",
    reading_digest: str = "",
    previous_lessons: Optional[List[str]] = None,
    current_lessons: Optional[List[str]] = None,
) -> List[Dict[str, Any]]:
    """
    Generates a 45-question Entrance Quiz dynamically via LLM Agent under PM dynamic scope constraints.

    `previous_topic` = bài học GẦN NHẤT của session lý thuyết gần nhất (trọng số chính cho câu "bài cũ").
    `previous_topics_context` = bối cảnh cộng dồn các session lý thuyết trước đó (không tính Project/
    Hackathon/Thực hành/Kiểm tra) để LLM có đủ nền ra đề "bài cũ" đa dạng nhưng vẫn đúng phạm vi đã học.
    Ma trận số câu/độ khó/dạng Bloom lấy từ ENTRANCE_PLAN (core/harness/quiz_rules.py), khớp skill quizz_session.
    """
    if not tech_stack or not str(tech_stack).strip():
        raise ValueError("[LỖI THIẾU TECHNOLOGY STACK] generate_entrance_quiz: Yêu cầu tham số tech_stack hợp lệ.")
    print(f"  [Quiz Engine] Generating 45-question Entrance Quiz via Agent for stack: {tech_stack}...")
    return _generate_from_plan(
        ENTRANCE_PLAN,
        topic_for=lambda cat: previous_topic if cat == OLD_LESSON else current_topic,
        tech_stack=tech_stack, forbidden_scope=forbidden_scope, allowed_scope=allowed_scope,
        ctx_for=lambda cat: previous_topics_context if cat == OLD_LESSON else "",
        exclude_for=lambda cat: (current_session_scope or current_topic) if cat == OLD_LESSON else "",
        digest_for=lambda cat: "" if cat == OLD_LESSON else reading_digest,
        topics_for=lambda cat: list(previous_lessons or []) if cat == OLD_LESSON else list(current_lessons or []),
    )


def generate_exit_quiz(
    session_id: str,
    current_topic: str,
    tech_stack: str,
    forbidden_scope: str = "",
    allowed_scope: str = "",
    reading_digest: str = "",
    current_lessons: Optional[List[str]] = None,
) -> List[Dict[str, Any]]:
    """Generates a 45-question Exit Quiz dynamically via LLM Agent under PM dynamic scope constraints (EXIT_PLAN)."""
    if not tech_stack or not str(tech_stack).strip():
        raise ValueError("[LỖI THIẾU TECHNOLOGY STACK] generate_exit_quiz: Yêu cầu tham số tech_stack hợp lệ.")
    print(f"  [Quiz Engine] Generating 45-question Exit Quiz via Agent for stack: {tech_stack}...")
    return _generate_from_plan(
        EXIT_PLAN,
        topic_for=lambda cat: current_topic,
        tech_stack=tech_stack, forbidden_scope=forbidden_scope, allowed_scope=allowed_scope,
        ctx_for=lambda cat: "",
        digest_for=lambda cat: reading_digest,
        topics_for=lambda cat: list(current_lessons or []),
    )
