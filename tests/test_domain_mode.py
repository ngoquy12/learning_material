"""Cờ --domain: auto (mặc định, xoay vòng domain doanh nghiệp), none (không gán domain), <MÃ> (ép một domain)."""
import sys

import pytest

from core import domain_knowledge as dk


@pytest.fixture(autouse=True)
def _reset_mode():
    dk.set_domain_mode("auto")
    yield
    dk.set_domain_mode("auto")


def _business_names():
    names = []
    for info in dk.BUSINESS_DOMAINS.values():
        names.append(info["domain_id"])
        names.append(info["name_vi"])
    return names


def test_mac_dinh_auto_giu_nguyen_ket_qua():
    assert dk.get_domain_mode() == "auto"
    assert dk.get_domain_for_session("Session 01")["domain_id"] == "SHOPEE_FOOD"
    assert dk.get_domain_for_session("Session 02")["domain_id"] == list(dk.BUSINESS_DOMAINS)[1]


def test_che_do_none_cho_blueprint_trung_tinh():
    dk.set_domain_mode("none")
    for getter in (
        lambda: dk.get_domain_for_session("Session 01"),
        lambda: dk.get_domain_for_session("Session 07", "Ngăn xếp"),
        lambda: dk.get_domain_for_session("", "Không có số"),
        lambda: dk.get_domain_blueprint("KHONG_CO"),
        lambda: dk.select_random_domain(),
    ):
        bp = getter()
        assert bp["domain_id"] == "NONE"
        assert bp["name_vi"] == "Ví dụ đời thường theo nội dung từng lesson"
        assert bp["entities"] == []
        assert bp["core_rules"] == []
        for key in ("description", "relatable_context"):
            assert key in bp


def test_ma_none_qua_default_domain_cung_trung_tinh_o_che_do_auto():
    # chosen_domain="NONE" lan truyền từ workflow vào các agent qua default_domain.
    assert dk.get_domain_for_session("Session 01", "", "NONE")["domain_id"] == "NONE"
    assert dk.get_domain_blueprint("NONE")["domain_id"] == "NONE"


def test_blueprint_trung_tinh_khong_bi_sua_lan_nhau():
    dk.set_domain_mode("none")
    dk.get_domain_for_session("Session 01")["entities"].append("X")
    assert dk.get_domain_for_session("Session 01")["entities"] == []


def test_prompt_block_none_khong_chua_ten_domain_doanh_nghiep():
    dk.set_domain_mode("none")
    block = dk.format_domain_rules_for_prompt(dk.get_domain_for_session("Session 01"))
    assert block.strip()
    for name in _business_names():
        assert name not in block
    assert "ENTERPRISE DOMAIN CONTEXT" not in block
    assert "lesson" in block.lower()


def test_kiem_tra_nhac_domain_bo_qua_khi_none():
    assert dk.text_mentions_domain("bài viết bất kỳ", "NONE") is True
    assert dk.domain_markers("NONE") == []
    assert dk.is_neutral_domain("NONE")
    assert dk.is_neutral_domain({"domain_id": "NONE"})
    assert dk.is_neutral_domain(dk.NEUTRAL_DOMAIN["name_vi"])
    assert not dk.is_neutral_domain("SHOPEE_FOOD")
    assert not dk.is_neutral_domain("")


def test_scope_gate_khong_bao_troi_domain_khi_none():
    from core.scope_gate import audit_artifact_scope

    result = audit_artifact_scope("Danh bạ điện thoại và chồng đĩa.", {"chosen_domain": "NONE"}, "html")
    assert result.domain_drift is False


def test_ep_mot_ma_domain_cho_moi_session():
    dk.set_domain_mode("grab_ride")
    assert dk.get_domain_mode() == "GRAB_RIDE"
    assert dk.get_domain_for_session("Session 01")["domain_id"] == "GRAB_RIDE"
    assert dk.get_domain_for_session("Session 09", "x")["domain_id"] == "GRAB_RIDE"


def test_ma_la_bao_loi_ro_rang():
    with pytest.raises(ValueError) as exc:
        dk.set_domain_mode("KHONG_TON_TAI")
    msg = str(exc.value)
    assert "KHONG_TON_TAI" in msg and "--domain" in msg
    assert dk.get_domain_mode() == "auto"


def test_co_domain_trong_parser_cli(monkeypatch):
    from cli.args import parse_cli_arguments

    monkeypatch.setattr(sys, "argv", ["main.py"])
    assert parse_cli_arguments().domain == "auto"
    monkeypatch.setattr(sys, "argv", ["main.py", "--domain", "none"])
    assert parse_cli_arguments().domain == "none"


def test_workflow_ap_dung_co_domain():
    import inspect

    from cli.commands import workflow_cmd

    src = inspect.getsource(workflow_cmd.execute_course_workflow)
    assert "set_domain_mode" in src


def test_prompt_khong_ep_bam_domain_doanh_nghiep_khi_none():
    from core.prompts import render_prompt

    block = dk.format_domain_rules_for_prompt(dk.NEUTRAL_DOMAIN)
    out = render_prompt("quiz_creator.j2", {"domain_prompt_block": block, "chosen_domain": "NONE",
                                            "tech_stack": "x", "lang_tag": "x"})
    assert "UNIFIED BUSINESS DOMAIN" not in out
    default = render_prompt("quiz_creator.j2", {"domain_prompt_block": "X", "chosen_domain": "SHOPEE_FOOD",
                                                "tech_stack": "x", "lang_tag": "x"})
    assert "UNIFIED BUSINESS DOMAIN" in default


def test_khoi_domain_practice_project_trung_tinh_khi_none():
    from agents.practice_agents import _build_domain_prompt_block as practice_block
    from agents.project_agents import _build_domain_prompt_block as project_block

    for fn in (practice_block, project_block):
        out = fn("Session 01", "T", "NONE")
        assert "ONE unified business domain" not in out
        assert "ENTERPRISE DOMAIN CONTEXT" not in out
