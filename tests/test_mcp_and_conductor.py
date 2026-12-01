"""Integration tests for FastMCP Server and AmberConductor."""

from src.common.llm import GeminiClient
from src.common.schema import AgentResponseEnvelope
from src.conductor import AmberConductor, register_demo_fixtures
from src.mcp_server import assess_delivery_risk, check_spec_compliance, mcp


def test_mcp_server_registers_all_three_tools():
    tools = mcp._tool_manager.list_tools()
    tool_names = {t.name for t in tools}
    assert "check_spec_compliance" in tool_names
    assert "level_bids" in tool_names
    assert "assess_delivery_risk" in tool_names


def test_mcp_tools_return_valid_envelopes(monkeypatch):
    monkeypatch.setenv("MOCK_LLM", "true")

    # Test check_spec_compliance tool
    res_sc = check_spec_compliance(
        spec_path="data/specs/spec_01_switchboard.txt",
        submittal_path="data/submittals/submittal_01_compliant.txt",
    )
    # Validate round-trip with Pydantic v2
    env_sc = AgentResponseEnvelope.model_validate(res_sc)
    assert env_sc.agent == "spec_compliance"

    # Test assess_delivery_risk tool
    res_dr = assess_delivery_risk(
        schedule_path="data/schedules/master_schedule.csv",
        po_path="data/schedules/purchase_orders.csv",
    )
    env_dr = AgentResponseEnvelope.model_validate(res_dr)
    assert env_dr.agent == "delivery_risk"


def test_conductor_pipeline_and_cross_check():
    client = GeminiClient(mock_mode=True)
    register_demo_fixtures(client)
    conductor = AmberConductor(llm_client=client)

    report = conductor.run_pipeline(
        spec_path="data/specs/spec_01_switchboard.txt",
        submittal_path="data/submittals/submittal_02_deviating.txt",
        scope_path="data/bids/scope_switchgear.txt",
        bid_paths=[
            "data/bids/bid_apex_electric.csv",
            "data/bids/bid_voltcorp.txt",
            "data/bids/bid_summit_power.csv",
        ],
        schedule_path="data/schedules/master_schedule.csv",
        po_path="data/schedules/purchase_orders.csv",
    )

    assert report.requires_human_escalation is True
    assert len(report.cross_check_alerts) >= 2
    assert any(a.severity == "HIGH" for a in report.cross_check_alerts)
    assert any(a.severity == "CRITICAL" for a in report.cross_check_alerts)
    assert report.total_cost_usd >= 0.0
