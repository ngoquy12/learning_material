"""core/harness/brief_test_check.py: khóa và thông báo test khẳng định phải có trong đề."""
from core.harness.brief_test_check import asserted_items, brief_test_mismatches

TEST = '''import pytest
from report import analyze


def test_keys():
    data = {"name": "An", "score_list": [1, 2]}
    result = analyze(data)
    assert result["growth_ratio"] == 2.0
    assert result["steps_n"] == 10


def test_message():
    with pytest.raises(ValueError, match="Danh sách điểm không được rỗng"):
        analyze({})


def test_text():
    assert analyze({"x": 1})["verdict"] == "Nhận định của AI hoàn toàn chính xác"
'''


def test_lay_dung_khoa_va_thong_bao_duoc_khang_dinh():
    items = asserted_items([TEST])
    assert items["keys"] == ["growth_ratio", "steps_n", "verdict"]  # khóa của dữ liệu đầu vào (score_list) không tính
    assert "Danh sách điểm không được rỗng" in items["messages"]
    assert "Nhận định của AI hoàn toàn chính xác" in items["messages"]


def test_de_thieu_thi_bao_de_du_thi_khong():
    brief = "Hàm analyze trả dict có khóa `growth_ratio` và `steps_n`."
    errors = brief_test_mismatches(brief, [TEST])
    assert any("verdict" in e for e in errors) and any("không được rỗng" in e for e in errors)
    assert not any("growth_ratio" in e for e in errors)
    full = brief + " Khóa `verdict`. Lỗi: \"Danh sách điểm không được rỗng\". Chuỗi \"Nhận định của AI hoàn toàn chính xác\"."
    assert brief_test_mismatches(full, [TEST]) == []


def test_match_dang_regex_duoc_bo_ky_tu_thoat():
    code = 'def t():\n    with pytest.raises(ValueError, match=r"Kích thước phải lớn hơn 0\\.") :\n        f()\n'
    assert asserted_items([code])["messages"] == ["Kích thước phải lớn hơn 0."]


def test_du_lieu_dau_vao_cua_test_khong_bi_doi_neu_trong_de():
    code = '''def test_echo():
    song = {"title": "Giai điệu mùa thu", "length": 3}
    result = add_song([], song)
    assert result[0]["title"] == "Giai điệu mùa thu"
    assert result[0]["status"] == "Đã thêm vào danh sách phát"
'''
    items = asserted_items([code])
    assert items["keys"] == ["status"]
    assert items["messages"] == ["Đã thêm vào danh sách phát"]
