"""Tên thư mục bài tập không được mang mã domain trung tính (`--domain none`)."""
from agents.creators.homework_creator import extract_exercise_slug


def test_domain_trung_tinh_khong_thanh_slug():
    assert extract_exercise_slug("", "NONE") == "bai_tap"
    assert extract_exercise_slug("Không có tiêu đề nào", "NONE") == "bai_tap"


def test_domain_nghiep_vu_van_dung_lam_slug_du_phong():
    assert extract_exercise_slug("", "SHOPEE_FOOD") == "shopee_food"


def test_tieu_de_trong_de_bai_duoc_uu_tien():
    assert extract_exercise_slug("## <center>[Cơ bản 1] Sửa lỗi tìm thẻ</center>", "NONE") == "co_ban_1_sua_loi"
