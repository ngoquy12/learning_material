"""Bộ kiểm kịch bản video: khung 3 phần, câu mở/kết nguyên văn, trường phân cảnh, thời lượng, từ cấm, fence mã."""
from core.harness.text_rules import BANNED_WORDS
from core.validators.video_script_validator import (
    CLOSING_LINE,
    OPENING_PREFIX,
    VIDEO_IDEAL_MAX_MINUTES,
    VIDEO_MAX_MINUTES,
    VIDEO_MIN_MINUTES,
    estimate_minutes,
    validate_video_script,
)


def make_script(
    opening=OPENING_PREFIX + " vòng lặp.",
    closing=CLOSING_LINE,
    end_time="05:00",
    fence="python",
    code="for item in items:\n    print(item)",
    extra_narration="",
    part3=True,
    visual=True,
):
    visual_line = "**Hình ảnh/Hành động:** Hiển thị đoạn mã trên màn hình.\n\n" if visual else ""
    parts = [
        "# Kịch bản Video: Vòng lặp",
        "",
        "> **Dạng bài:** Lý thuyết",
        "> **Thời lượng dự kiến:** 5 phút",
        "> **Công nghệ/Môn học:** python",
        "",
        "## PHẦN 1 — MỞ ĐẦU",
        "",
        "### Phân cảnh 1 (00:00 - 01:00)",
        "**Hình ảnh/Hành động:** Hiển thị tiêu đề bài học.",
        "",
        "**Lời thoại:**",
        opening,
        "",
        "## PHẦN 2 — NỘI DUNG CHÍNH",
        "",
        "### Phân cảnh 2 (01:00 - 03:00)",
        visual_line + "**Lời thoại:**",
        "Khi cần xử lý nhiều đơn hàng, ta lặp qua từng đơn. **[Gõ đoạn mã]** " + extra_narration,
        "",
        f"```{fence}",
        code,
        "```",
        "",
    ]
    if part3:
        parts += [
            "## PHẦN 3 — KẾT LUẬN",
            "",
            f"### Phân cảnh 3 (03:00 - {end_time})",
            "**Hình ảnh/Hành động:** Hiển thị tóm tắt.",
            "",
            "**Lời thoại:**",
            "Tóm lại, vòng lặp giúp xử lý danh sách. " + closing,
        ]
    return "\n".join(parts)


def test_script_hop_le_khong_co_loi():
    assert validate_video_script(make_script(), "python") == []


def test_thieu_phan_3():
    issues = validate_video_script(make_script(part3=False), "python")
    assert any("PHẦN 3" in i for i in issues)


def test_cau_mo_dau_sai():
    issues = validate_video_script(make_script(opening="Xin chào các bạn."), "python")
    assert any("mở đầu" in i for i in issues)


def test_cau_ket_sai_hoac_khong_o_cuoi():
    issues = validate_video_script(make_script(closing="Hẹn gặp lại."), "python")
    assert any("kết" in i for i in issues)


def test_cau_mo_dau_xuong_dong_giua_cau_van_hop_le():
    wrapped = OPENING_PREFIX.replace("trong nội dung", "trong nội dung\n") + " vòng lặp."
    assert not any("mở đầu" in i for i in validate_video_script(make_script(opening=wrapped), "python"))


def test_phan_canh_thieu_truong():
    issues = validate_video_script(make_script(visual=False), "python")
    assert any("Hình ảnh/Hành động" in i for i in issues)


def test_kien_thuc_mo_rong_bi_cam():
    script = make_script() + "\n\n## Kiến thức mở rộng\nThêm.\n"
    assert any("Kiến thức mở rộng" in i for i in validate_video_script(script, "python"))


def test_tu_cam_nhe_va_moi_tu_trong_danh_sach_chung():
    assert "nhé" in BANNED_WORDS
    for word in BANNED_WORDS:
        issues = validate_video_script(make_script(extra_narration=f"Các em lưu ý {word}."), "python")
        assert any("từ cấm" in i.lower() for i in issues), word


def test_emoji_va_the_ngoac_vuong_viet_hoa():
    assert any("emoji" in i.lower() for i in validate_video_script(make_script(extra_narration="Tốt \U0001F600"), "python"))
    assert any("[NOTE]" in i for i in validate_video_script(make_script(extra_narration="[NOTE] lưu ý"), "python"))


def test_chu_thich_in_dam_khong_bi_coi_la_the_ngoac():
    assert not any("[" in i for i in validate_video_script(make_script(), "python"))


def test_mang_trong_ma_khong_bi_coi_la_the_ngoac_viet_hoa():
    script = make_script(code="DATA = [A, B]\nfor item in DATA:\n    print(item)")
    assert validate_video_script(script, "python") == []


def test_quy_chieu_nguon_trung_gian_va_so_slide():
    for phrase in ("như đã thấy ở slide trước", "Nhìn vào slide 3", "theo tài liệu đã đọc"):
        issues = validate_video_script(make_script(extra_narration=phrase), "python")
        assert any("quy chiếu" in i for i in issues), phrase


def test_thoi_luong_qua_dai_hoac_qua_ngan():
    assert VIDEO_MIN_MINUTES < VIDEO_IDEAL_MAX_MINUTES < VIDEO_MAX_MINUTES
    long_issues = validate_video_script(make_script(end_time=f"{VIDEO_MAX_MINUTES + 1:02d}:00"), "python")
    assert any("thời lượng" in i.lower() for i in long_issues)
    assert estimate_minutes(make_script(end_time="12:30")) == 12.5
    short = make_script().replace("(00:00 - 01:00)", "(00:00 - 00:20)").replace("(01:00 - 03:00)", "(00:20 - 00:40)").replace("(03:00 - 05:00)", "(00:40 - 01:00)")
    assert any("thời lượng" in i.lower() for i in validate_video_script(short, "python"))


def test_thoi_luong_trong_khoang_ly_tuong_hop_le():
    assert validate_video_script(make_script(end_time=f"{VIDEO_IDEAL_MAX_MINUTES:02d}:00"), "python") == []
    assert validate_video_script(make_script(end_time=f"{VIDEO_MAX_MINUTES:02d}:00"), "python") == []


def test_fence_sai_nhan_ngon_ngu():
    issues = validate_video_script(make_script(fence="Python (3.12)"), "python")
    assert any("fence" in i.lower() or "nhãn" in i for i in issues)


def test_thieu_khoi_ma_voi_mon_lap_trinh():
    script = make_script().replace("```python\nfor item in items:\n    print(item)\n```", "")
    assert any("khối mã" in i for i in validate_video_script(script, "python"))


def test_mon_khong_phai_lap_trinh_khong_bat_buoc_khoi_ma():
    script = make_script().replace("```python\nfor item in items:\n    print(item)\n```", "")
    assert validate_video_script(script, "agile/scrum") == []


def test_dinh_danh_tieng_viet_trong_ma():
    issues = validate_video_script(make_script(code="def tinh_tong(danh_sach):\n    return sum(danh_sach)"), "python")
    assert any("tiếng Việt" in i for i in issues)


def test_van_ban_rong():
    assert validate_video_script("", "python")
