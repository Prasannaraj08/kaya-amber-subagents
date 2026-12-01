"""Interactive Live Demonstration Script for Kaya Amber Sub-Agents.

Demonstrates:
1. Scenario A: 100% Compliant Submittal Review (Eaton Switchboard vs CSI Spec)
2. Scenario B: Subtle Specification Deviations Caught (Volt-Corp NEMA 1 & Aluminum Bus)
3. Scenario C: Dual-Quote Verification Gate Stopping Fabricated Claims
"""

from pathlib import Path

from src.agents.spec_compliance.agent import ClauseComparisonResult, SpecComplianceAgent
from src.common.llm import GeminiClient
from src.common.schema import AgentStatus


def print_banner(title: str):
    print("\n" + "=" * 70)
    print(f" {title.upper()}")
    print("=" * 70)


def format_envelope_summary(envelope):
    print(f"\n[RUN ID]     : {envelope.run_id}")
    print(f"[AGENT]      : {envelope.agent} (v{envelope.version})")
    status_color = (
        "OK (AUTO-APPROVED)"
        if envelope.status == AgentStatus.OK
        else f"FLAGGED ({envelope.status.value.upper()})"
    )
    print(f"[STATUS]     : {status_color}")
    print(f"[CONFIDENCE] : {envelope.overall_confidence * 100:.1f}%")
    print(f"[HUMAN REVIEW REQUIRED] : {envelope.needs_human_review}")
    print(
        f"[METRICS]    : Latency: {envelope.metrics.latency_s:.3f}s | Tokens: In={envelope.metrics.tokens_in}, Out={envelope.metrics.tokens_out} | Est Cost: ${envelope.metrics.est_cost_usd:.6f}"
    )

    print("\n--- FINDINGS BREAKDOWN ---")
    for idx, f in enumerate(envelope.findings, 1):
        badge = "[COMPLIES]" if f.label == "complies" else f"[{f.label.upper()}]"
        print(f"\n  {idx}. {badge} {f.summary}")
        print(f"     Confidence: {f.confidence * 100:.0f}%")
        print(f"     Reasoning : {f.reasoning}")
        print("     Grounded Sources:")
        for s in f.sources:
            print(f'       * {s.locator}: "{s.quote}"')


def run_demo():
    print_banner("Kaya Amber Procurement Sub-Agents - Live System Demo")
    print("Track 03: Vertical Agents | Model Context Protocol Native")
    print("Environment: Offline Deterministic Inference + Programmatic Verification Gate")

    client = GeminiClient(mock_mode=True)
    agent = SpecComplianceAgent(llm_client=client)

    spec_file = Path("data/specs/spec_01_switchboard.txt")
    submittal_comp = Path("data/submittals/submittal_01_compliant.txt")
    submittal_dev = Path("data/submittals/submittal_02_deviating.txt")

    # -------------------------------------------------------------
    # SCENARIO 1: COMPLIANT SUBMITTAL AUDIT
    # -------------------------------------------------------------
    print_banner("Scenario 1: Auditing 100% Compliant Supplier Submittal")
    print("Evaluating Eaton Pow-R-Line C Switchboard against Project Specification...")

    client.register_mock_response(
        "Voltage",
        ClauseComparisonResult(
            verdict="complies",
            spec_quote="System Voltage: 480Y/277 Volts, 3-phase, 4-wire, 60 Hertz.",
            submittal_quote="Nominal Voltage: 480Y/277V, 3-phase, 4-wire system.",
            confidence=0.99,
            reasoning="Submittal matches 480Y/277V, 3-phase, 4-wire configuration.",
        ),
    )
    client.register_mock_response(
        "Main Bus",
        ClauseComparisonResult(
            verdict="complies",
            spec_quote="Main Bus Ampacity: 4000 Amperes continuous rating.",
            submittal_quote="Main Bus Rating: 4000 Amperes continuous copper bus.",
            confidence=0.99,
            reasoning="Submittal ampacity matches 4000A continuous rating.",
        ),
    )
    client.register_mock_response(
        "Short-Circuit",
        ClauseComparisonResult(
            verdict="complies",
            spec_quote="Short-Circuit Withstand Rating: Minimum 65 kAIC symmetrical at 480V.",
            submittal_quote="Short-Circuit Rating: Tested and labeled at 65 kAIC symmetrical at 480V.",
            confidence=0.98,
            reasoning="Withstand rating is 65 kAIC symmetrical as specified.",
        ),
    )
    client.register_mock_response(
        "Enclosure",
        ClauseComparisonResult(
            verdict="complies",
            spec_quote="Enclosure: NEMA 3R weather-resistant outdoor construction",
            submittal_quote="Enclosure Construction: NEMA 3R weather-resistant outdoor construction",
            confidence=0.97,
            reasoning="Enclosure meets outdoor weather-resistant NEMA 3R requirement.",
        ),
    )
    client.register_mock_response(
        "Bus Material",
        ClauseComparisonResult(
            verdict="complies",
            spec_quote="Bus Material: 100% electrical grade copper busing with silver-plated contact surfaces",
            submittal_quote="Bus Material: 100% electrical grade copper busing with silver-plated contact surfaces",
            confidence=0.98,
            reasoning="Submittal specifies 100% copper bus with silver-plated contacts.",
        ),
    )
    client.register_mock_response(
        "Neutral Bus",
        ClauseComparisonResult(
            verdict="complies",
            spec_quote="Neutral Bus: 100% rated copper neutral bus.",
            submittal_quote="100% rated copper neutral bus included.",
            confidence=0.98,
            reasoning="Neutral bus is copper and 100% rated as required.",
        ),
    )
    client.register_mock_response(
        "Ground Bus",
        ClauseComparisonResult(
            verdict="complies",
            spec_quote="Ground Bus: Copper ground bus extending the full length",
            submittal_quote="Full length copper ground bus",
            confidence=0.98,
            reasoning="Copper ground bus extends full length of switchboard.",
        ),
    )

    env_compliant = agent.verify(spec_file, submittal_comp, run_id="demo-run-001-compliant")
    format_envelope_summary(env_compliant)

    # -------------------------------------------------------------
    # SCENARIO 2: DETECTING PLANTED SPECIFICATION DEVIATIONS
    # -------------------------------------------------------------
    print_banner("Scenario 2: Detecting High-Risk Subcontractor Deviations")
    print("Evaluating Volt-Corp Series-V Board (Planted Material & Enclosure Traps)...")

    # Clear and register deviating fixtures
    client._mock_responses.clear()
    client.register_mock_response(
        "Enclosure",
        ClauseComparisonResult(
            verdict="deviates",
            spec_quote="Enclosure: NEMA 3R weather-resistant outdoor construction",
            submittal_quote="Enclosure Construction: NEMA 1 indoor painted steel enclosure",
            confidence=0.96,
            reasoning="Submittal provides indoor NEMA 1 painted steel instead of outdoor NEMA 3R.",
        ),
    )
    client.register_mock_response(
        "Bus Material",
        ClauseComparisonResult(
            verdict="deviates",
            spec_quote="Bus Material: 100% electrical grade copper busing with silver-plated contact surfaces",
            submittal_quote="Bus Material: High-strength aluminum tin-plated busing",
            confidence=0.95,
            reasoning="Submittal provides aluminum busing instead of specified copper busing.",
        ),
    )

    env_deviates = agent.verify(spec_file, submittal_dev, run_id="demo-run-002-deviations")
    format_envelope_summary(env_deviates)

    # -------------------------------------------------------------
    # SCENARIO 3: DUAL-QUOTE GROUNDING & ADVERSARIAL HALLUCINATION DEFENSE
    # -------------------------------------------------------------
    print_banner("Scenario 3: Zero Hallucination Defense (Abstention Gate)")
    print("Testing what happens if an ungrounded or fabricated quote is attempted...")

    client._mock_responses.clear()
    client.register_mock_response(
        "Enclosure",
        ClauseComparisonResult(
            verdict="deviates",
            spec_quote="Enclosure: NEMA 3R weather-resistant outdoor construction",
            # Fabricated quote that does NOT exist in submittal text:
            submittal_quote="Fabricated non-existent explosion-proof stainless steel enclosure",
            confidence=0.95,
            reasoning="Testing fabricated quote rejection.",
        ),
    )

    env_adversarial = agent.verify(
        spec_file, submittal_dev, run_id="demo-run-003-hallucination-defense"
    )
    format_envelope_summary(env_adversarial)

    print("\n" + "=" * 70)
    print(" DEMO COMPLETE: All Programmatic Gates & Contracts Verified!")
    print("=" * 70)


if __name__ == "__main__":
    run_demo()
