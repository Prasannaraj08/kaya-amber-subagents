"""Unit and integration tests for SpecComplianceAgent (src/agents/spec_compliance)."""

from eval.scorer import evaluate_spec_compliance, load_gold_cases
from src.agents.spec_compliance.agent import ClauseComparisonResult, SpecComplianceAgent
from src.agents.spec_compliance.parser import extract_atomic_requirements
from src.common.llm import GeminiClient
from src.common.schema import AgentStatus


def test_parser_atomic_requirements():
    sample_spec = """
SECTION 26 24 13 - SWITCHBOARDS
2.1 RATINGS:
A. System Voltage: 480Y/277 Volts, 3-phase, 4-wire.
B. Short-Circuit Rating: Minimum 65 kAIC symmetrical.
"""
    reqs = extract_atomic_requirements(sample_spec, file_name="spec.txt")
    assert len(reqs) == 2
    assert reqs[0].id == "REQ-001"
    assert "480Y/277 Volts" in reqs[0].text
    assert reqs[1].id == "REQ-002"
    assert "65 kAIC" in reqs[1].text


def test_spec_compliance_compliant_submittal(tmp_path):
    spec_file = tmp_path / "spec.txt"
    sub_file = tmp_path / "submittal.txt"

    spec_file.write_text(
        "SECTION 26 24 13\n2.1 RATINGS:\nA. Enclosure: NEMA 3R weather-resistant outdoor construction.\n",
        encoding="utf-8",
    )
    sub_file.write_text(
        "TECHNICAL DATA:\n- Enclosure Construction: NEMA 3R weather-resistant outdoor construction.\n",
        encoding="utf-8",
    )

    client = GeminiClient(mock_mode=True)
    client.register_mock_response(
        "NEMA 3R",
        ClauseComparisonResult(
            verdict="complies",
            spec_quote="Enclosure: NEMA 3R weather-resistant outdoor construction.",
            submittal_quote="Enclosure Construction: NEMA 3R weather-resistant outdoor construction.",
            confidence=0.98,
            reasoning="Submittal meets specified NEMA 3R outdoor rating verbatim.",
        ),
    )

    agent = SpecComplianceAgent(llm_client=client)
    envelope = agent.verify(spec_file, sub_file)

    assert envelope.status == AgentStatus.OK
    assert not envelope.needs_human_review
    assert len(envelope.findings) == 1
    assert envelope.findings[0].label == "complies"
    assert envelope.findings[0].confidence == 0.98
    assert len(envelope.findings[0].sources) == 2  # Both spec and submittal cited


def test_spec_compliance_deviating_submittal(tmp_path):
    spec_file = tmp_path / "spec.txt"
    sub_file = tmp_path / "submittal.txt"

    spec_file.write_text(
        "SECTION 26 24 13\n2.1 RATINGS:\nA. Bus Material: 100% electrical grade copper busing.\n",
        encoding="utf-8",
    )
    sub_file.write_text(
        "TECHNICAL DATA:\n- Bus Material: High-strength aluminum tin-plated busing.\n",
        encoding="utf-8",
    )

    client = GeminiClient(mock_mode=True)
    client.register_mock_response(
        "Bus Material",
        ClauseComparisonResult(
            verdict="deviates",
            spec_quote="Bus Material: 100% electrical grade copper busing.",
            submittal_quote="Bus Material: High-strength aluminum tin-plated busing.",
            confidence=0.95,
            reasoning="Submittal offers aluminum bus instead of specified copper bus.",
        ),
    )

    agent = SpecComplianceAgent(llm_client=client)
    envelope = agent.verify(spec_file, sub_file)

    assert envelope.status == AgentStatus.OK
    assert len(envelope.findings) == 1
    assert envelope.findings[0].label == "deviates"
    assert len(envelope.findings[0].sources) == 2


def test_non_negotiable_dual_quote_invariant(tmp_path):
    """If deviation is claimed but submittal quote is fabricated, MUST downgrade to human review."""
    spec_file = tmp_path / "spec.txt"
    sub_file = tmp_path / "submittal.txt"

    spec_file.write_text(
        "SECTION 26 24 13\n2.1 RATINGS:\nA. Enclosure: NEMA 3R weather-resistant outdoor construction.\n",
        encoding="utf-8",
    )
    sub_file.write_text(
        "TECHNICAL DATA:\n- General catalog switchboard notes with standard dimensions.\n",
        encoding="utf-8",
    )

    client = GeminiClient(mock_mode=True)
    # Fabricated submittal quote: "NEMA 1 indoor non-gasketed sheet steel" not present in sub_file
    client.register_mock_response(
        "NEMA",
        ClauseComparisonResult(
            verdict="deviates",
            spec_quote="Enclosure: NEMA 3R weather-resistant outdoor construction.",
            submittal_quote="NEMA 1 indoor non-gasketed sheet steel",
            confidence=0.95,
            reasoning="Fabricated submittal quote test.",
        ),
    )

    agent = SpecComplianceAgent(llm_client=client)
    envelope = agent.verify(spec_file, sub_file)

    # Invariant check: finding MUST be downgraded to 'unclear' with confidence <= 0.50
    assert envelope.status == AgentStatus.NEEDS_HUMAN_REVIEW
    assert envelope.needs_human_review is True
    assert envelope.findings[0].label == "unclear"
    assert envelope.findings[0].confidence <= 0.50


def test_missing_document_returns_insufficient_evidence():
    agent = SpecComplianceAgent()
    envelope = agent.verify("non_existent_spec.txt", "non_existent_submittal.txt")
    assert envelope.status == AgentStatus.INSUFFICIENT_EVIDENCE
    assert envelope.needs_human_review is True
    assert envelope.overall_confidence == 0.0


def test_gold_scorer_spec_compliance():
    cases = load_gold_cases()
    results = evaluate_spec_compliance(cases)
    assert results["cases_evaluated"] == 2
    assert results["citation_verification_rate"] == 1.0
    assert results["trap_detection_rate"] == 1.0
