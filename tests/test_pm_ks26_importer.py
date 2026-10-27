"""
Kiểm thử nhập PM thô KS26 vào template PM của agent (core/pm_ks26_importer.py).
Hermetic: dựng workbook giả trong tmp_path, không gọi LLM, không đụng mạng.
"""
import json
import sys
from types import SimpleNamespace

import openpyxl
import pytest

from cli.curriculum_parser import parse_all_sessions
from core import pm_ks26_importer as imp

COURSE = "IT-999"
PRIOR = "đã học biến, vòng lặp, hàm"


def _build_wb(path, with_title_col=True, hours=(1, 1, 0, 0, 2)):
    wb = openpyxl.Workbook()
    fr = wb.active
    fr.title = "KS26 - Khung chương trình - I"
    fr.append(["PLO", None, None, None, "PLO1: Hiểu\nPLO2: Làm"])
    for _ in range(3):
        fr.append([None] * 13)
    lt, th, mini, ex, pj = hours
    fr.append(["1", COURSE, "Kỳ I", "Demo Course (Môn Demo)", "CLO1: A\nCLO2: B",
               "Nội dung", "Bài thi", lt, th, 0, mini, ex, pj])

    ws = wb.create_sheet(f"{COURSE} Demo")
    ws.append([f"[MODULE {COURSE}] - Demo"])
    ws.append([])
    if with_title_col:
        ws.append(["STT", "Hình thức học", "Session", "Nội dung", "Lesson",
                   "Tiêu đề bài học", "Nội dung chi tiết", "Note"])
        ws.append(["1", "Lý thuyết", "1", "Chủ đề A", "1", "Bài A1", "Chi tiết A1: x", None])
        for i in range(2, 5):
            ws.append([None, None, None, None, str(i), f"Bài A{i}", f"Chi tiết A{i}: y", None])
        ws.append(["2", "Thực hành", "2", "Luyện tập A", None, None, None, "Mô tả luyện tập"])
        ws.append(["3, 4", "Project", "3, 4", "Project: Đề tài", None, None, None, "Mô tả project"])
    else:
        ws.append(["STT", "Hình thức học", "Session", "Nội dung", "Lesson",
                   "Nội dung chi tiết", "Note"])
        ws.append(["1", "Lý thuyết", "1", "Chủ đề A", "1", "Bài A1: giải thích x", None])
        for i in range(2, 5):
            ws.append([None, None, None, None, str(i), f"Bài A{i}: giải thích y", None])
        ws.append(["2", "Thực hành", "2", "Luyện tập A", None, None, "Mô tả luyện tập"])
        ws.append(["3, 4", "Project", "3, 4", "Project: Đề tài", None, None, "Mô tả project"])

    rd = wb.create_sheet(f"{COURSE} Theo dõi giảm tải")
    rd.append([f"[MODULE {COURSE}] - Theo dõi"])
    rd.append([])
    rd.append(["STT", "Kiến thức", "Ban đầu ở", "Hướng xử lý", "Chuyển đến",
               "Mức quan trọng", "Trạng thái", "Ghi chú"])
    rd.append(["1", "Quick sort", "Session 01", "Chuyển môn khác", "IT-401", "Cao", "Chờ", None])
    rd.append(["2", "Mục dời", "Session 01", "Dời trong môn", "Session 02", "Cao", "Xong", None])
    rd.append(["3", "Mục bỏ", "Session 01", "Bỏ", None, "Thấp", "Xong", "ghi chú"])
    wb.save(path)
    return str(path)


@pytest.fixture
def wb_path(tmp_path):
    return _build_wb(tmp_path / "ks26.xlsx")


def test_find_module_sheet_va_thieu_sheet(wb_path):
    wb = openpyxl.load_workbook(wb_path, data_only=True)
    assert imp.find_module_sheet(wb, COURSE.lower()).title == f"{COURSE} Demo"
    with pytest.raises(ValueError, match="Không tìm thấy"):
        imp.find_module_sheet(wb, "IT-000")


def test_parse_module_sheet_cau_truc(wb_path):
    wb = openpyxl.load_workbook(wb_path, data_only=True)
    ss = imp.parse_module_sheet(imp.find_module_sheet(wb, COURSE))
    assert [s["session_num"] for s in ss] == [1, 2, 3]
    assert [s["hinh_thuc"] for s in ss] == ["Lý thuyết", "Thực hành", "Project"]
    assert [len(s["lessons"]) for s in ss] == [4, 0, 0]
    assert ss[0]["title"] == "Chủ đề A"
    assert ss[0]["lessons"][1]["lesson_num"] == 2
    assert ss[0]["lessons"][0]["title"] == "Bài A1"
    assert ss[0]["lessons"][0]["content_scope"] == "Chi tiết A1: x"
    assert ss[1]["content_scope"] == "Mô tả luyện tập"
    # Project gộp "3, 4" thành MỘT session
    assert ss[2]["title"].endswith("(Session 3-4)")
    assert ss[2]["session_count"] == 2


def test_thieu_cot_tieu_de_bai_hoc_lay_menh_de_dau(tmp_path):
    p = _build_wb(tmp_path / "k.xlsx", with_title_col=False)
    wb = openpyxl.load_workbook(p, data_only=True)
    ss = imp.parse_module_sheet(imp.find_module_sheet(wb, COURSE))
    assert ss[0]["lessons"][0]["title"] == "Bài A1"
    assert ss[0]["lessons"][0]["content_scope"] == "Bài A1: giải thích x"


def test_read_reduction_tracking(wb_path):
    wb = openpyxl.load_workbook(wb_path, data_only=True)
    rows = imp.read_reduction_tracking(wb, COURSE)
    assert len(rows) == 3
    assert rows[0]["topic"] == "Quick sort" and rows[0]["moved_to"] == "IT-401"
    assert rows[0]["direction"] == "Chuyển môn khác"
    assert imp.read_reduction_tracking(wb, "IT-000") == []


def _filled(wb_path):
    wb = openpyxl.load_workbook(wb_path, data_only=True)
    ss = imp.parse_module_sheet(imp.find_module_sheet(wb, COURSE))
    red = imp.read_reduction_tracking(wb, COURSE)
    imp.fill_scopes(ss, PRIOR, red)
    return ss


def test_fill_scopes_forbidden_va_allowed(wb_path):
    ss = _filled(wb_path)
    l1 = ss[0]["lessons"][0]
    assert l1["forbidden_scope"].startswith("CẤM: ")
    assert "Quick sort" in l1["forbidden_scope"] and "IT-401" in l1["forbidden_scope"]
    assert "Mục dời" not in l1["forbidden_scope"]
    assert l1["allowed_scope"].startswith("ĐÃ HỌC: ")
    assert PRIOR in l1["allowed_scope"]
    assert "Bài A1" not in l1["allowed_scope"]
    l3 = ss[0]["lessons"][2]
    assert "Bài A1" in l3["allowed_scope"] and "Bài A2" in l3["allowed_scope"]
    assert "Bài A3" not in l3["allowed_scope"]
    # Thực hành: kiến thức mọi session lý thuyết trước nó
    assert "Chủ đề A" in ss[1]["allowed_scope"] and PRIOR in ss[1]["allowed_scope"]
    assert ss[1]["expected_outcome"] == "Hoàn thành sản phẩm của buổi: Luyện tập A"
    assert l1["expected_outcome"] == "Giải thích và áp dụng được: Bài A1"


def test_fill_scopes_forbidden_chua_hoc_va_gioi_han_do_dai():
    ss = [
        {"session_num": 1, "hinh_thuc": "Lý thuyết", "title": "Đầu", "content_scope": "",
         "lessons": [{"lesson_num": 1, "title": "L1", "content_scope": ""}]},
        {"session_num": 2, "hinh_thuc": "Lý thuyết", "title": "Sau", "content_scope": "",
         "lessons": [{"lesson_num": 1, "title": "L2", "content_scope": ""}]},
    ]
    imp.fill_scopes(ss, "nền", [])
    assert "Sau" in ss[0]["lessons"][0]["forbidden_scope"]
    assert "Sau" not in ss[1]["lessons"][0]["forbidden_scope"]
    assert ss[1]["lessons"][0]["allowed_scope"].count("Đầu") == 1
    # Cắt ở ranh giới mục khi quá dài
    dai = [{"session_num": i, "hinh_thuc": "Lý thuyết", "title": f"Chủ đề số {i} " + "x" * 60,
            "content_scope": "", "lessons": [{"lesson_num": 1, "title": "t", "content_scope": ""}]}
           for i in range(1, 40)]
    imp.fill_scopes(dai, "nền", [])
    f = dai[0]["lessons"][0]["forbidden_scope"]
    assert len(f) <= 640 and f.endswith("...")
    a = dai[-1]["lessons"][0]["allowed_scope"]
    assert len(a) <= 640 and "Chủ đề số 38" in a


def test_bo_voi_chuyen_den_gach_ngang_khong_in_chuyen_sang():
    ss = [{"session_num": 1, "hinh_thuc": "Lý thuyết", "title": "T", "content_scope": "",
           "lessons": [{"lesson_num": 1, "title": "L", "content_scope": ""}]}]
    imp.fill_scopes(ss, "nền.", [{"topic": "Mục X", "direction": "Bỏ", "moved_to": "—"}])
    f = ss[0]["lessons"][0]["forbidden_scope"]
    assert "Mục X" in f and "chuyển sang" not in f
    assert ss[0]["lessons"][0]["allowed_scope"] == "ĐÃ HỌC: nền"


def test_budget_canh_bao(wb_path):
    ss = _filled(wb_path)
    ok = {"theory": 1, "practice_total": 1, "mini_project": 0, "exam": 0, "project": 2, "total": 4}
    assert imp.check_budget(ss, ok) == []
    bad = dict(ok, theory=5, total=8)
    msgs = imp.check_budget(ss, bad)
    assert msgs and all("CẢNH BÁO" in m for m in msgs)


def test_import_xuat_va_doc_lai(tmp_path, wb_path):
    out = tmp_path / "out"
    x, m = imp.import_ks26_pm(
        wb_path, COURSE, {"entry_level": "intermediate", "background": PRIOR},
        "Python 3.12", str(out), "PM_Test")
    assert x.endswith("PM_Test.xlsx") and m.endswith("PM_Test.md")
    got = parse_all_sessions(x)
    assert [len(s["lessons"]) for s in got] == [4, 0, 0]
    assert got[0]["lessons"][0]["forbidden_scope"].startswith("CẤM: ")
    assert got[0]["lessons"][2]["allowed_scope"].startswith("ĐÃ HỌC: ")
    assert got[1]["allowed_scope"].startswith("ĐÃ HỌC: ")


def test_import_sai_ngan_sach_chi_canh_bao(tmp_path, capsys):
    p = _build_wb(tmp_path / "bad.xlsx", hours=(9, 1, 0, 0, 2))
    x, _ = imp.import_ks26_pm(p, COURSE, {"background": PRIOR}, "Python", str(tmp_path / "o"), "P")
    assert "CẢNH BÁO" in capsys.readouterr().out
    assert x.endswith("P.xlsx")


def test_cong_kiem_tra_bao_loi(tmp_path, wb_path, monkeypatch):
    monkeypatch.setattr(imp, "parse_all_sessions", lambda p: [])
    with pytest.raises(ValueError, match="không khớp"):
        imp.import_ks26_pm(wb_path, COURSE, {"background": PRIOR}, "Py", str(tmp_path / "o"), "P")


def test_thieu_mon_trong_khung(tmp_path, wb_path):
    with pytest.raises(ValueError, match="Không tìm thấy"):
        imp.import_ks26_pm(wb_path, "IT-000", {}, "Py", str(tmp_path / "o"), "P")


def test_co_import_pm_va_handler(tmp_path, wb_path, monkeypatch):
    from cli.args import parse_cli_arguments
    monkeypatch.setattr(sys, "argv", ["main.py", "--import-pm", "--pm-config", "c.json",
                                      "--output-pm-name", "X"])
    a = parse_cli_arguments()
    assert a.import_pm is True and a.generate_pm is False

    cfg = {"curriculum_excel_path": wb_path, "course_id": COURSE,
           "student_profile": {"background": PRIOR},
           "tech_stack_versions": {"Python": "3.12"}, "coding_standards": "PEP 8"}
    cfgp = tmp_path / "c.json"
    cfgp.write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    from cli.commands.import_pm_cmd import handle_import_pm
    handle_import_pm(SimpleNamespace(pm_config=str(cfgp), output_pm_name="X"))
    assert (tmp_path / "output" / "pms" / "Môn_Demo" / "X.xlsx").exists()


def test_prior_knowledge_uu_tien_hon_background(tmp_path, wb_path):
    """`prior_knowledge` (nếu có) là kiến thức nền cho cột ĐÃ HỌC; `background` chỉ là mô tả người học."""
    profile = {"background": "Sinh viên năm hai học lực trung bình", "prior_knowledge": "Đã biết Python cơ bản"}
    x, _ = imp.import_ks26_pm(wb_path, COURSE, profile, "Python", str(tmp_path / "o"), "P")
    from cli.curriculum_parser import parse_all_sessions
    first = parse_all_sessions(x)[0]["lessons"][0]["allowed_scope"]
    assert "Đã biết Python cơ bản" in first
    assert "học lực trung bình" not in first


def test_khong_co_prior_knowledge_dung_background(tmp_path, wb_path):
    x, _ = imp.import_ks26_pm(wb_path, COURSE, {"background": PRIOR}, "Python", str(tmp_path / "o"), "P")
    from cli.curriculum_parser import parse_all_sessions
    assert PRIOR in parse_all_sessions(x)[0]["lessons"][0]["allowed_scope"]
