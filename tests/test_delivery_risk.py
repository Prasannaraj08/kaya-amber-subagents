"""Unit tests for DeliveryRiskAgent (src/agents/delivery_risk)."""

from src.agents.delivery_risk.agent import (
    DeliveryRiskAgent,
    RiskDriverAnalysis,
    compute_deterministic_delay_range,
)
from src.common.llm import GeminiClient
from src.common.schema import AgentStatus


def test_deterministic_float_and_delay_ranges():
    # Late delivery: required May 15, expected May 29 -> -14 days float
    float_d, p10, p50, p90 = compute_deterministic_delay_range("2027-05-15", "2027-05-29", 26)
    assert float_d == -14
    assert p10 < p50 < p90
    assert p50 == 14

    # On track with healthy buffer: required June 15, expected June 10 -> +5 days float (tight buffer)
    float_ok, p10_ok, p50_ok, p90_ok = compute_deterministic_delay_range(
        "2027-06-15", "2027-06-10", 18
    )
    assert float_ok == 5
    assert p10_ok == 0
    assert p50_ok >= 2
    assert p90_ok > p50_ok


def test_delivery_risk_ranks_critical_and_flags_unmatched():
    client = GeminiClient(mock_mode=True)
    client.register_mock_response(
        "PO-901",
        RiskDriverAnalysis(
            driver_summary="Busbar fabrication delayed 2 weeks.",
            mitigation_action="Expedite factory shift.",
            confidence=0.94,
        ),
    )
    client.register_mock_response(
        "PO-902",
        RiskDriverAnalysis(
            driver_summary="FAT queue backlog.",
            mitigation_action="Remote witness test.",
            confidence=0.91,
        ),
    )
    client.register_mock_response(
        "PO-903",
        RiskDriverAnalysis(
            driver_summary="On track.",
            mitigation_action="Weekly check-in.",
            confidence=0.95,
        ),
    )

    agent = DeliveryRiskAgent(llm_client=client)
    env = agent.assess_risk(
        schedule_path="data/schedules/master_schedule.csv",
        po_path="data/schedules/purchase_orders.csv",
    )

    # PO-904 is unmatched, so needs_human_review MUST be True
    assert env.status == AgentStatus.NEEDS_HUMAN_REVIEW
    assert env.needs_human_review is True
    assert len(env.findings) == 4

    # Highest ranked item MUST be PO-901 (critical path, -14 days float)
    assert env.findings[0].id == "DR-PO-901"
    assert env.findings[0].label == "critical_path_delay"
    assert "P10=" in env.findings[0].summary
    assert "P50=" in env.findings[0].summary
    assert "P90=" in env.findings[0].summary

    # Unmatched item detected
    assert any(f.label == "unmatched_item" and f.id == "DR-PO-904" for f in env.findings)


def test_delivery_risk_missing_files():
    agent = DeliveryRiskAgent()
    env = agent.assess_risk("no_sched.csv", "no_po.csv")
    assert env.status == AgentStatus.INSUFFICIENT_EVIDENCE
    assert env.needs_human_review is True
