"""Bộ sinh lab_guide.md cấp buổi: kế hoạch Lab, vòng sinh-kiểm-sinh lại, cờ cần duyệt tay, nối bước cấp buổi."""
import re
from pathlib import Path

import pytest

from agents.creators import lab_guide_creator as lg
from core.exceptions import GenerationError


# ---------------------------------------------------------------- dữ liệu giả

READING_HTML = "<html><body><h1>Biến và kiểu dữ liệu</h1><p>Hàm calculate_total tính tiền phòng.</p><pre><code>total_price = nights * price_per_night</code></pre></body></html>"


def _make_session(tmp_path, lessons=3):
    session = tmp_path / "Session 01 - Nhập môn"
    for i in range(1, lessons + 1):
        folder = session / f"Lesson {i:02d} - Bài {i}" / "reading"
        folder.mkdir(parents=True)
        (folder / "reading.html").write_text(READING_HTML, encoding="utf-8")
    return session


FILLER = " ".join(["Sinh viên gõ đoạn mã vào tệp main.py rồi lưu và chạy lại chương trình để quan sát kết quả in ra màn hình."] * 3)


def good_open(n_labs):
    rows = "\n".join(f"| {i} | Phần {i} của mô-đun | Lesson {i:02d} |" for i in range(1, n_labs + 1))
    return f"# Session 01 - Thực hành: Đặt phòng khách sạn\n\n**Thời lượng:** 150 phút\n\n| Lab | Phần của mô-đun | Bài đọc liên quan |\n| :-: | :-- | :-- |\n{rows}\n"


def good_lab(n, minutes, body_extra=""):
    return (
        f"## Lab {n} - Tính tiền phòng bước {n} ({minutes} phút)\n\n**Áp dụng:** Lesson {n:02d}\n\n**Mục tiêu:** tính tổng tiền.\n\n"
        f"**Các bước thực hiện:**\n\n**Bước 1. Nhập mã.** {FILLER}\n\n```python\ntotal_price = 2 * 500000\nprint(total_price)\n```\n\n"
        f"Kết quả mong đợi:\n\n```text\n1000000\n```\n\n**Điểm kiểm tra Lab {n}:**\n- [ ] Với 2 đêm, chương trình in 1000000.\n\n"
        f"**Lỗi hay gặp:**\n\n| Triệu chứng | Nguyên nhân | Cách sửa |\n| :-- | :-- | :-- |\n| NameError | Gõ sai tên biến | So lại tên biến |\n{body_extra}"
    )


GOOD_CLOSE = (
    "## Tổng kết (5 phút)\n\nGiảng viên hỏi vấn đáp ngắn.\n\n## Rubric chấm lab (10 điểm)\n\n| Tiêu chí | Điểm |\n| :-- | :-: |\n| Lab 1 | 10 |\n\n"
    "## Tự học thêm (không kiểm tra, không đưa vào lab)\n\n- Vòng lặp.\n\n## Phụ lục - Danh sách tệp theo từng lab\n\n| Lab | Tệp | Nội dung |\n| :-: | :-- | :-- |\n| 1 | main.py | Mã Lab 1 |\n"
)


class FakeLLM:
    """Giả lập model: nhận (system, user), nhận ra phần cần viết, trả Markdown đúng chuẩn trừ khi `overrides` bảo khác."""

    def __init__(self, overrides=None):
        self.calls = []
        self.overrides = overrides or {}  # (key, lần gọi thứ k của phần đó) -> văn bản

    def __call__(self, system, user):
        stage = re.search(r"YOUR PART: (\w+)", system).group(1)
        if stage == "lab":
            m = re.search(r"Write ONLY Lab (\d+) \((\d+) phút\)", system)
            key, n, minutes = f"lab{m.group(1)}", int(m.group(1)), int(m.group(2))
        else:
            key, n, minutes = stage, 0, 0
        self.calls.append((key, system, user))
        nth = sum(1 for c in self.calls if c[0] == key)
        if (key, nth) in self.overrides:
            return self.overrides[(key, nth)]
        if key == "open":
            return good_open(len(re.findall(r"^- Lab \d+:", system, flags=re.M)))
        if key == "close":
            return GOOD_CLOSE
        return good_lab(n, minutes)

    def keys(self):
        return [c[0] for c in self.calls]


def run(llm, lessons=3, **kw):
    readings = [(f"Lesson {i:02d} - Bài {i}", "Nội dung bài đọc với hàm calculate_total.") for i in range(1, lessons + 1)]
    return lg.generate_lab_guide("Nhập môn", "python/core", readings, llm=llm, **kw)


# ---------------------------------------------------------------- kế hoạch Lab

@pytest.mark.parametrize("lessons,expected", [(1, 3), (2, 3), (3, 3), (4, 4), (6, 6), (9, 6)])
def test_so_lab_theo_so_bai_trong_khoang_3_den_6(lessons, expected):
    assert len(lg.plan_labs(lessons)) == expected


def test_thoi_luong_cong_lai_bang_buoi_tru_5_phut_tong_ket():
    plan = lg.plan_labs(6, 150)
    assert [s.minutes for s in plan] == [20, 25, 25, 25, 25, 25]
    assert sum(s.minutes for s in plan) == 145
    for lessons in (1, 4, 7):
        p = lg.plan_labs(lessons, 120)
        assert sum(s.minutes for s in p) == 115
        assert p[0].minutes == min(s.minutes for s in p) and p[-1].minutes == max(s.minutes for s in p)
        assert all(s.minutes % 5 == 0 for s in p)


def test_moi_lab_nhan_bai_doc_theo_thu_tu_va_phu_het_bai():
    plan = lg.plan_labs(9)
    covered = [i for s in plan for i in s.lesson_indexes]
    assert covered == list(range(9))
    plan2 = lg.plan_labs(2)  # ít bài hơn Lab: cùng một bài được chia cho nhiều Lab
    assert [s.lesson_indexes for s in plan2] == [[0], [0], [1]]


# ---------------------------------------------------------------- đọc bài đọc

def test_doc_bai_doc_cua_buoi_theo_thu_tu_lesson(tmp_path):
    session = _make_session(tmp_path, 2)
    readings = lg.read_session_readings(session)
    assert [name for name, _ in readings] == ["Lesson 01 - Bài 1", "Lesson 02 - Bài 2"]
    assert "calculate_total" in readings[0][1] and "total_price = nights * price_per_night" in readings[0][1]


def test_buoi_khong_co_thu_muc_lesson_thi_doc_bai_doc_o_goc_buoi(tmp_path):
    session = tmp_path / "Session 02 - Một bài"
    (session / "reading").mkdir(parents=True)
    (session / "reading" / "reading.html").write_text(READING_HTML, encoding="utf-8")
    assert len(lg.read_session_readings(session)) == 1


# ---------------------------------------------------------------- vòng sinh - kiểm - sinh lại

def test_ban_dung_ngay_lan_dau_qua_cong_lab_va_khong_co_loi():
    llm = FakeLLM()
    result = run(llm)
    assert result.issues == [] and result.attempts == 1
    assert llm.keys() == ["open", "lab1", "lab2", "lab3", "close"]
    from core.harness.gates.lab import check_lab
    from core.harness.options import VerifyOptions
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "lab_guide.md"
        path.write_text(result.markdown, encoding="utf-8")
        gate = check_lab(path, VerifyOptions())
    assert [f.message for f in gate.findings if f.severity == "error"] == []
    assert gate.detail["labs"] == 3 and gate.detail["minutes"] == sum(s.minutes for s in lg.plan_labs(3))


def test_prompt_nhan_khoi_quy_tac_cua_skill_va_chuan_ma_nguon_va_khong_con_checklist_mau():
    llm = FakeLLM()
    run(llm)
    system = llm.calls[1][1]  # prompt của lab 1
    assert "QUY TẮC CỦA SKILL lab_generator" in system
    assert "Each lab heading is EXACTLY" in system
    assert "CHUẨN MÃ NGUỒN" in system and "```python" in system
    assert "Khởi tạo môi trường và cấu hình thành công" not in system
    assert "Mã nguồn thực thi không phát sinh lỗi" not in system
    assert "- Lab 1: 45 phút" in system  # 145 phút chia cho 3 Lab: 45, 50, 50


def test_prompt_cua_lab_k_co_bai_doc_cua_lab_do_va_lab_truoc():
    llm = FakeLLM()
    run(llm, lessons=3)
    user_lab2 = next(u for k, _, u in llm.calls if k == "lab2")
    assert "Nội dung bài đọc với hàm calculate_total." in user_lab2
    assert "## Lab 1 - " in user_lab2  # mã nền của lab trước được đưa vào để chép nguyên văn


def test_loi_cu_the_duoc_tra_ve_va_chi_sinh_lai_phan_loi():
    bad = good_lab(2, 25).replace("Kết quả mong đợi", "Kết quả")
    llm = FakeLLM({("lab2", 1): bad})
    result = run(llm)
    assert result.issues == [] and result.attempts == 2
    assert llm.keys() == ["open", "lab1", "lab2", "lab3", "close", "lab2"]
    retry_user = llm.calls[-1][2]
    assert "LỖI CỦA LẦN SINH TRƯỚC" in retry_user and "Kết quả mong đợi" in retry_user


def test_tu_cam_emoji_va_the_ngoac_vuong_bi_bat():
    bad = good_lab(1, 20, body_extra="\nNhớ nhé, hãy làm tuyệt vời [NOTE] 😀\n")
    result = run(FakeLLM({("lab1", n): bad for n in (1, 2, 3)}))
    msg = " ".join(result.issues)
    assert "nhé" in msg and "emoji" in msg.lower() and "[NOTE]" in msg
    assert result.attempts == 3


def test_dinh_danh_tieng_viet_trong_ma_bi_bat_bang_chuan_ma():
    bad = good_lab(1, 20).replace("total_price = 2 * 500000", "tong_tien = 2 * 500000").replace("print(total_price)", "print(tong_tien)")
    result = run(FakeLLM({("lab1", n): bad for n in (1, 2, 3)}))
    assert any("tong_tien" in m for m in result.issues)


def test_thoi_luong_sai_ke_hoach_bi_bat():
    bad = good_lab(2, 40)
    result = run(FakeLLM({("lab2", n): bad for n in (1, 2, 3)}))
    assert any("lab2" in m and "phút" in m and "theo kế hoạch" in m for m in result.issues)


def test_het_luot_van_loi_thi_tra_ve_issues_sau_dung_3_lan():
    llm = FakeLLM({("close", n): "## Tổng kết (5 phút)\n\nHết.\n" for n in (1, 2, 3, 4)})
    result = run(llm)
    assert result.attempts == lg.MAX_ATTEMPTS == 3
    assert result.issues and all(i.startswith("[close]") for i in result.issues)
    assert llm.keys().count("close") == 3 and llm.keys().count("lab1") == 1


def test_mon_khong_lap_trinh_dung_bien_the_khong_ma_va_cam_khoi_ma():
    llm = FakeLLM()
    readings = [("Lesson 01", "Quy trình Scrum."), ("Lesson 02", "User Story."), ("Lesson 03", "Backlog.")]
    lg.generate_lab_guide("Phân tích hệ thống", "agile scrum", readings, llm=llm, non_code=True)
    assert "NON-CODE SUBJECT" in llm.calls[0][1]
    assert "CHUẨN MÃ NGUỒN" not in llm.calls[0][1]
    # khối mã lập trình trong môn không code bị bắt; sơ đồ mermaid thì không
    code_lab = good_lab(1, 20)
    r = lg.generate_lab_guide("x", "agile scrum", readings, non_code=True, max_attempts=1, llm=FakeLLM({("lab1", 1): code_lab}))
    assert any("khối mã" in m and "python" in m for m in r.issues)

    def mermaid(n, minutes):
        code = "```python\ntotal_price = 2 * 500000\nprint(total_price)\n```"
        return good_lab(n, minutes).replace(code, "```mermaid\nflowchart TD\n  A --> B\n```")

    overrides = {(f"lab{n}", 1): mermaid(n, m) for n, m in ((1, 20), (2, 25), (3, 25))}
    r2 = lg.generate_lab_guide("x", "agile scrum", readings, non_code=True, max_attempts=1, llm=FakeLLM(overrides))
    assert not any("khối mã" in m for m in r2.issues)


def test_khong_co_bai_doc_thi_ne_loi_thay_vi_xuat_ban_im_lang():
    with pytest.raises(GenerationError):
        lg.generate_lab_guide("Nhập môn", "python/core", [], llm=FakeLLM())


def test_loi_goi_model_cua_mot_phan_duoc_thu_lai_roi_ne_loi_neu_van_hong():
    class Flaky(FakeLLM):
        def __call__(self, system, user):
            if "YOUR PART: close" in system:
                raise RuntimeError("hết hạn mức")
            return super().__call__(system, user)

    with pytest.raises(GenerationError, match="close"):
        run(Flaky())


# ---------------------------------------------------------------- ghi tệp và cờ cần duyệt tay

def test_ghi_dung_duong_dan_co_dau_va_khong_co_tep_duyet_tay_khi_dat(tmp_path):
    session = _make_session(tmp_path, 3)
    stale = session / "Bài thực hành" / "can_duyet_tay.md"
    stale.parent.mkdir(parents=True)
    stale.write_text("cũ", encoding="utf-8")
    out = lg.generate_session_lab_guide("Nhập môn", "python/core", session, llm=FakeLLM(), session_id="Session 01")
    assert out["status"] == "SUCCESS" and out["labs"] == 3
    assert Path(out["path"]) == session / "Bài thực hành" / "lab_guide.md"
    assert (session / "Bài thực hành" / "lab_guide.md").read_text(encoding="utf-8").startswith("# Session 01")
    assert not stale.exists()


def test_het_luot_van_loi_van_ghi_ban_nhap_va_ghi_co_can_duyet_tay(tmp_path):
    session = _make_session(tmp_path, 3)
    llm = FakeLLM({("lab3", n): good_lab(3, 25).replace("Lỗi hay gặp", "Ghi chú") for n in (1, 2, 3)})
    out = lg.generate_session_lab_guide("Nhập môn", "python/core", session, llm=llm)
    assert out["status"] == "WARNING" and out["attempts"] == 3
    assert (session / "Bài thực hành" / "lab_guide.md").is_file()
    review = (session / "Bài thực hành" / "can_duyet_tay.md").read_text(encoding="utf-8")
    assert "Lỗi hay gặp" in review


# ---------------------------------------------------------------- nối vào luồng cấp buổi

def test_buoc_cap_buoi_ton_trong_part_va_khoa_duyet(tmp_path, monkeypatch):
    from cli.commands import workflow_cmd as wc

    calls = []
    monkeypatch.setattr(lg, "generate_session_lab_guide", lambda **kw: calls.append(kw) or {"status": "SUCCESS"})
    args = dict(summary=[], session_id="Session 01", session_title="Nhập môn", session_dir=tmp_path, tech_stack="python/core",
                chosen_domain="HOTEL", allowed_scope="biến", forbidden_scope="vòng lặp", course_key="K", force=False)
    assert wc._run_session_lab_guide(requested_parts=["html"], **args) is None and calls == []  # không yêu cầu practical_lab
    monkeypatch.setattr("core.approvals.is_session_asset_locked", lambda lock, *a, **k: lock == "practical_lab")
    assert wc._run_session_lab_guide(requested_parts=["practical_lab"], **args) is None and calls == []  # đã khóa duyệt
    monkeypatch.setattr("core.approvals.is_session_asset_locked", lambda *a, **k: False)
    wc._run_session_lab_guide(requested_parts=["practical_lab"], **args)
    assert len(calls) == 1 and calls[0]["session_dir"] == tmp_path and calls[0]["forbidden_scope"] == "vòng lặp"


def test_buoc_cap_buoi_chay_sau_bai_giang_va_truoc_quiz_buoi():
    src = Path(wc_path()).read_text(encoding="utf-8")
    lecture = src.index('"Bài giảng trên lớp", classroom_lecture_generator_agent.generate_lecture')
    lab = src.index("_run_session_lab_guide(\n                    summary")
    quiz = src.index("quiz_sets = session_quiz_sets(")
    assert lecture < lab < quiz


def wc_path():
    return Path(__file__).resolve().parent.parent / "cli" / "commands" / "workflow_cmd.py"


# ---------------------------------------------------------------- không còn đường lab cũ, một nguồn quy tắc

def test_khong_con_duong_sinh_practical_lab_cap_lesson():
    root = Path(__file__).resolve().parent.parent
    assert not (root / "agents" / "creators" / "practical_lab_creator.py").exists()
    graph_src = (root / "core" / "graph.py").read_text(encoding="utf-8")
    assert "pipeline_practical_lab_production" not in graph_src and "PracticalLab" not in graph_src
    writer_src = (root / "core" / "artifact_writer.py").read_text(encoding="utf-8")
    assert "practical_lab.md" not in writer_src and "practical_lab.html" not in writer_src
    import core.graph as graph

    assert "PracticalLab" not in [p.name for p in graph.DERIVED_PIPELINES]


def test_skill_co_khoi_pipeline_rules_voi_mau_tieu_de_va_bien_the_khong_code():
    from core.skills import load_pipeline_rules

    rules = load_pipeline_rules("lab_generator")
    assert "## Lab N - <tên ngắn> (K phút)" in rules
    assert "Kết quả mong đợi" in rules and "## Rubric chấm lab (10 điểm)" in rules
    assert "Non-code subject" in rules
    assert "{{BANNED_WORDS}}" not in rules and "thần thánh" in rules  # từ cấm lấy từ text_rules
    skill = (Path(__file__).resolve().parent.parent / "goi_ky_nang_hoc_lieu" / "skills" / "lab_generator" / "SKILL.md").read_text(encoding="utf-8")
    assert "practical_lab.md" not in skill.split("## 7.")[0]  # phần quy tắc/bố cục không còn mẫu 3 mục cũ


def test_khong_emoji_o_ma_nguon_prompt_va_skill_cua_lab():
    from core.harness.text_rules import EMOJI_RE

    root = Path(__file__).resolve().parent.parent
    for rel in ("agents/creators/lab_guide_creator.py", "templates/prompts/practical_lab_creator.j2", "goi_ky_nang_hoc_lieu/skills/lab_generator/SKILL.md"):
        assert not EMOJI_RE.search((root / rel).read_text(encoding="utf-8")), rel
