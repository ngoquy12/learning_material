"""Kiến thức ghi ở cột "Phạm Vi ĐÃ HỌC" của PM là kiến thức nền đã có, không bị tính là thiếu tiên quyết."""
from core.knowledge_graph import find_inverted_prerequisite_orders, find_missing_prerequisites
from core.ontology import get_ontology_for_stack


def _curriculum(allowed_scope: str) -> list:
    return [{
        "session_id": "Session 01",
        "title": "Vòng lặp for, while và kiểm soát vòng lặp",
        "allowed_scope": allowed_scope,
        "lessons": [{
            "title": "Vòng lặp for và while",
            "details": "Vòng lặp for, vòng lặp while, break, continue",
            "expected_output": "",
            "allowed_scope": allowed_scope,
        }],
    }]


def test_prerequisite_missing_without_prior_scope():
    onto = get_ontology_for_stack("python")
    missing = find_missing_prerequisites(_curriculum(""), onto)
    assert any(m.missing_prerequisite_id == "python_conditionals" for m in missing)


def test_prior_scope_satisfies_prerequisite():
    onto = get_ontology_for_stack("python")
    scope = "Đã học ở môn trước: câu lệnh điều kiện if, elif, else"
    missing = find_missing_prerequisites(_curriculum(scope), onto)
    assert not any(m.missing_prerequisite_id == "python_conditionals" for m in missing)


def test_prior_scope_only_from_first_session():
    onto = get_ontology_for_stack("python")
    sessions = _curriculum("")
    sessions.append({
        "session_id": "Session 02", "title": "Ôn tập", "allowed_scope": "câu lệnh điều kiện if elif else",
        "lessons": [],
    })
    missing = find_missing_prerequisites(sessions, onto)
    assert any(m.missing_prerequisite_id == "python_conditionals" for m in missing)


def test_prior_scope_prevents_inverted_order():
    onto = get_ontology_for_stack("python")
    sessions = _curriculum("câu lệnh điều kiện if elif else")
    sessions.append({
        "session_id": "Session 02", "title": "Cấu trúc rẽ nhánh if elif else", "allowed_scope": "",
        "lessons": [],
    })
    inverted = find_inverted_prerequisite_orders(sessions, onto)
    assert not any(v["prerequisite_id"] == "python_conditionals" for v in inverted)
