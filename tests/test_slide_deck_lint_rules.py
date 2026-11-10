"""deck_lint kiểm đúng các giới hạn trong khối PIPELINE-RULES của skills/slide_deck (vòng sinh lại dựa vào các lỗi này)."""
from __future__ import annotations

from pathlib import Path

from core.harness.gates._skill_loader import load_skill_script

REPO = Path(__file__).resolve().parent.parent
LINT = load_skill_script("slide_deck", "deck_lint")


def example_slides() -> list[dict]:
    return LINT.load_slides(REPO / "goi_ky_nang_hoc_lieu" / "skills" / "slide_deck" / "reference" / "example_slides.json")


def lint_errors(slides) -> list[str]:
    return LINT.lint_slides(slides)[0]


def test_bo_slide_mau_cua_skill_van_dat():
    errs, _ = LINT.lint_slides(example_slides())
    assert errs == []


def test_notes_duoi_3_cau_la_loi():
    slides = example_slides()
    slides[4]["notes"] = "Đi từng bước. [~3 phút]"
    assert any("slide 5" in e and "3-5 câu" in e for e in lint_errors(slides))


def test_thoi_luong_khong_dau_la_loi():
    slides = example_slides()
    slides[4]["notes"] = "Câu một. Câu hai. Câu ba. [~3 phut]"
    assert any("slide 5" in e and "[~N phút]" in e for e in lint_errors(slides))


def test_h1_noi_dung_thieu_so_phan_la_loi():
    slides = example_slides()
    slides[3]["h1"] = "Tổng quan NodeJS"
    assert any("slide 4" in e and "số phần" in e for e in lint_errors(slides))


def test_agenda_qua_7_muc_va_objectives_ngoai_4_5_la_loi():
    slides = example_slides()
    slides[1]["items"] = [f"{i}. Mục {i}" for i in range(1, 9)]
    slides[2]["goals"] = ["Giải thích được A"]
    errs = lint_errors(slides)
    assert any("agenda" in e and "7" in e for e in errs)
    assert any("objectives" in e and "4-5" in e for e in errs)


def test_muc_tieu_co_ma_clo_la_loi():
    slides = example_slides()
    slides[2]["goals"] = ["CLO1: Giải thích được A", "Viết được B", "Phân biệt được C", "Tính được D"]
    assert any("CLO" in e for e in lint_errors(slides))


def test_h2_dai_hon_100_la_loi():
    slides = example_slides()
    slides[3]["h2"] = "Rất dài " * 20
    assert any("slide 4" in e and "h2" in e and "100" in e for e in lint_errors(slides))


def test_bon_slide_noi_dung_lien_tiep_thieu_interactive_la_loi():
    slides = example_slides()
    slides[5] = {"id": 6, "type": "grid2x2", "h1": "2. Express — 2/2", "h2": "Một câu khẳng định khác hẳn các câu trước đó trong bộ.",
                 "items": [{"title": "A", "desc": "b"}] * 4, "notes": "Câu một. Câu hai. Câu ba. [~3 phút]"}
    assert any("interactive" in e for e in lint_errors(slides))


def test_vien_dan_tai_lieu_khac_la_loi():
    slides = example_slides()
    slides[8]["h2"] = "Như đã nói trong slide trước thì mỗi tầng chỉ làm một việc."
    assert any("slide 9" in e and "tài liệu khác" in e for e in lint_errors(slides))


def test_chu_hoa_toan_cum_la_loi_nhung_ma_nguon_thi_khong():
    slides = example_slides()
    slides[4]["h2"] = "YÊU CẦU ĐI QUA TỪNG MIDDLEWARE THEO ĐÚNG THỨ TỰ."
    assert any("slide 5" in e and "IN HOA" in e for e in lint_errors(slides))
    slides = example_slides()
    slides[3]["code_snippet"] = "const MAX_RETRY_COUNT_LIMIT = 3;"
    assert not any("IN HOA" in e for e in lint_errors(slides))


def test_so_slide_ngoai_12_20_la_loi_ngoai_14_18_la_canh_bao():
    slides = example_slides()
    short = slides[:3] + slides[-3:]
    assert any("12-20" in e for e in lint_errors(short))
    errs, warns = LINT.lint_slides(slides[:13] + slides[-2:])
    assert not any("12-20" in e for e in errs)
    errs13, warns13 = LINT.lint_slides(slides[:11] + slides[-2:])
    assert not any("12-20" in e for e in errs13)
    assert any("14-18" in w for w in warns13)
