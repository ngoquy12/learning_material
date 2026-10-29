"""core/image_check.py: ảnh có chữ/biểu đồ bị loại và sinh lại; ảnh cũ chỉ bị thay khi có ảnh mới đạt."""
from core.image_check import generate_checked_image, image_problems

BAD = {"has_text": True, "has_chart_or_diagram": True, "is_scene": False}
GOOD = {"has_text": False, "has_chart_or_diagram": False, "is_scene": True}


def test_ly_do_khong_dat():
    assert len(image_problems(BAD)) == 3 and image_problems(GOOD) == [] and image_problems(None) == []
    assert image_problems(dict(GOOD, is_dramatic=True)) and "kịch tính" in image_problems(dict(GOOD, is_dramatic=True))[0]


def test_sinh_lai_den_khi_dat(tmp_path):
    target = tmp_path / "scene.png"
    target.write_bytes(b"old")
    prompts, reports = [], [BAD, GOOD]

    def gen(prompt, path):
        prompts.append(prompt)
        path.write_bytes(b"new%d" % len(prompts))
        return True

    result = generate_checked_image("Học sinh xếp hàng mượn sách", target, generate=gen, inspect=lambda p: reports.pop(0))
    assert result == {"ok": True, "attempts": 2, "problems": []}
    assert target.read_bytes() == b"new2" and "no text" in prompts[0] and "rejected because" in prompts[1]


def test_het_luot_van_sai_thi_giu_anh_cu(tmp_path):
    target = tmp_path / "scene.png"
    target.write_bytes(b"old")
    result = generate_checked_image("x", target, generate=lambda p, path: path.write_bytes(b"n") or True,
                                    inspect=lambda p: BAD, attempts=2)
    assert not result["ok"] and target.read_bytes() == b"old" and not list(tmp_path.glob("*_candidate.png"))
