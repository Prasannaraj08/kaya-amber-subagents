"""Unit tests for Pydantic v2 Shared Response Envelope (src/common/schema.py)."""

import pytest
from pydantic import ValidationError

from src.common.schema import (
    AgentResponseEnvelope,
    AgentStatus,
    Finding,
    RunMetrics,
    SourceCitation,
)


def make_valid_envelope(**overrides):
    base = {
        "agent": "spec_compliance",
        "version": "0.1.0",
        "run_id": "test-run-001",
        "status": AgentStatus.OK,
        "findings": [
            Finding(
                id="F-001",
                type="clause_check",
                summary="Enclosure matches NEMA 3R outdoor rating",
                label="complies",
                confidence=0.95,
                sources=[
                    SourceCitation(
                        file="submittal_rev2.pdf",
                        locator="page 3, section 2.1",
                        quote="NEMA 3R weather-proof enclosure",
                    )
                ],
                reasoning="The submitted equipment specification verbatim matches the project requirement.",
            )
        ],
        "overall_confidence": 0.95,
        "needs_human_review": False,
        "metrics": RunMetrics(
            model="gemini-2.5-flash",
            latency_s=0.45,
            tokens_in=350,
            tokens_out=120,
            est_cost_usd=0.000083,
        ),
    }
    base.update(overrides)
    return AgentResponseEnvelope(**base)


def test_valid_envelope():
    env = make_valid_envelope()
    assert env.status == AgentStatus.OK
    assert env.overall_confidence == 0.95
    assert not env.needs_human_review
    assert len(env.findings) == 1


def test_confidence_out_of_bounds():
    with pytest.raises(ValidationError):
        make_valid_envelope(overall_confidence=1.2)

    with pytest.raises(ValidationError):
        make_valid_envelope(overall_confidence=-0.1)


def test_quote_word_count_limit():
    long_quote = "word " * 26
    with pytest.raises(ValidationError, match="Quote must be <= 25 words"):
        SourceCitation(file="test.pdf", locator="p1", quote=long_quote)


def test_reasoning_word_count_limit():
    long_reasoning = "word " * 61
    with pytest.raises(ValidationError, match="Reasoning must be <= 60 words"):
        Finding(
            id="F-002",
            type="clause",
            summary="Test",
            label="complies",
            confidence=0.9,
            sources=[],
            reasoning=long_reasoning,
        )


def test_low_confidence_requires_human_review():
    # Overall confidence < 0.60 but needs_human_review=False must fail
    with pytest.raises(ValidationError, match="needs_human_review must be True"):
        make_valid_envelope(overall_confidence=0.55, needs_human_review=False)


def test_needs_human_review_cannot_have_status_ok():
    # If needs_human_review=True, status cannot be 'ok'
    with pytest.raises(ValidationError, match="status cannot be 'ok'"):
        make_valid_envelope(
            overall_confidence=0.55,
            needs_human_review=True,
            status=AgentStatus.OK,
        )


def test_insufficient_evidence_confidence_ceiling():
    # Status insufficient_evidence cannot have confidence > 0.50
    with pytest.raises(ValidationError, match="overall_confidence cannot exceed 0.50"):
        make_valid_envelope(
            overall_confidence=0.75,
            needs_human_review=True,
            status=AgentStatus.INSUFFICIENT_EVIDENCE,
        )
