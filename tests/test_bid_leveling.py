"""Unit tests for BidLevelingAgent (src/agents/bid_leveling)."""

from src.agents.bid_leveling.agent import (
    BidExtractionOutput,
    BidLevelingAgent,
    ExtractedBidExclusion,
)
from src.common.llm import GeminiClient
from src.common.schema import AgentStatus


def test_bid_leveling_catches_hidden_exclusions():
    client = GeminiClient(mock_mode=True)
    client.register_mock_response(
        "Apex Electric",
        BidExtractionOutput(vendor="Apex Electric", base_total_usd=420000.0, findings=[]),
    )
    client.register_mock_response(
        "VOLT-CORP",
        BidExtractionOutput(
            vendor="Volt-Corp Electrical",
            base_total_usd=385000.0,
            findings=[
                ExtractedBidExclusion(
                    scope_item="Offloading & Crane Rigging",
                    issue_type="hidden_exclusion",
                    quote="Offloading of 480V switchgear and crane rigging excluded (by General Contractor).",
                    locator="bid_voltcorp.txt, Note 4",
                    confidence=0.97,
                    reasoning="Volt-Corp excludes crane rigging; deterministic plug applied.",
                ),
                ExtractedBidExclusion(
                    scope_item="Seismic Bracing & Anchorage",
                    issue_type="hidden_exclusion",
                    quote="Seismic bracing and structural anchorage excluded from base bid.",
                    locator="bid_voltcorp.txt, Note 5",
                    confidence=0.96,
                    reasoning="Seismic bracing excluded; deterministic plug applied.",
                ),
            ],
        ),
    )
    client.register_mock_response(
        "Summit Power",
        BidExtractionOutput(
            vendor="Summit Power",
            base_total_usd=395004.0,
            findings=[
                ExtractedBidExclusion(
                    scope_item="NETA Acceptance Testing",
                    issue_type="hidden_exclusion",
                    quote="EXCLUDED: NETA testing excluded by owner",
                    locator="bid_summit_power.csv, row 6",
                    confidence=0.96,
                    reasoning="Excludes NETA testing ($28,000 plug).",
                )
            ],
        ),
    )

    agent = BidLevelingAgent(llm_client=client)
    env = agent.level_bids(
        scope_path="data/bids/scope_switchgear.txt",
        bid_paths=[
            "data/bids/bid_apex_electric.csv",
            "data/bids/bid_voltcorp.txt",
            "data/bids/bid_summit_power.csv",
        ],
    )

    assert env.status == AgentStatus.OK
    assert not env.needs_human_review
    # Apex Electric ($420,000) beats Volt-Corp ($385k + $35k rigging + $18k seismic = $438k)
    # and beats Summit Power ($395,004 + $28k NETA = $423,004)
    rec = next(f for f in env.findings if f.label == "award_recommendation")
    assert "Apex Electric" in rec.summary
    assert "$420,000" in rec.summary


def test_bid_leveling_unit_mismatch_triggers_human_review():
    client = GeminiClient(mock_mode=True)
    client.register_mock_response(
        "Apex Electric",
        BidExtractionOutput(vendor="Apex Electric", base_total_usd=420000.0, findings=[]),
    )
    client.register_mock_response(
        "METRO WIRE",
        BidExtractionOutput(
            vendor="Metro Wire & Power",
            base_total_usd=412000.0,
            findings=[
                ExtractedBidExclusion(
                    scope_item="Feeder Conduit Installation",
                    issue_type="unit_mismatch",
                    quote="Conduit feeder installation: Lump Sum $48,000 (quantity not specified).",
                    locator="bid_unit_mismatch.txt, line 9",
                    confidence=0.92,
                    reasoning="Unit mismatch: Lump Sum without quantity vs 1,200 LF required.",
                )
            ],
        ),
    )

    agent = BidLevelingAgent(llm_client=client)
    env = agent.level_bids(
        scope_path="data/bids/scope_switchgear.txt",
        bid_paths=["data/bids/bid_apex_electric.csv", "data/bids/bid_unit_mismatch.txt"],
    )

    assert env.status == AgentStatus.NEEDS_HUMAN_REVIEW
    assert env.needs_human_review is True
    assert any(f.label == "unit_mismatch" for f in env.findings)


def test_bid_leveling_missing_files_returns_insufficient_evidence():
    agent = BidLevelingAgent()
    env = agent.level_bids("missing_scope.txt", ["missing1.csv", "missing2.csv"])
    assert env.status == AgentStatus.INSUFFICIENT_EVIDENCE
    assert env.needs_human_review is True
