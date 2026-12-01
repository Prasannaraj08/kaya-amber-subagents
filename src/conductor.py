"""Amber Conductor Pipeline & End-to-End Live Demo.

Chains the 3 specialist vertical sub-agents in order:
  1. spec_compliance -> audits supplier equipment submittals
  2. bid_leveling    -> normalizes competing bids & flags hidden exclusions
  3. delivery_risk   -> links POs to master schedule & ranks P10/P50/P90 delays

Includes a Cross-Specialist Discrepancy Gate that detects conflicts across
agents (e.g. a vendor recommended by bid_leveling whose submittal failed spec_compliance).
"""

from dataclasses import dataclass
from pathlib import Path

from src.agents.bid_leveling.agent import (
    BidExtractionOutput,
    BidLevelingAgent,
    ExtractedBidExclusion,
)
from src.agents.delivery_risk.agent import DeliveryRiskAgent, RiskDriverAnalysis
from src.agents.spec_compliance.agent import ClauseComparisonResult, SpecComplianceAgent
from src.common.llm import GeminiClient
from src.common.schema import AgentResponseEnvelope


@dataclass
class CrossCheckAlert:
    """Discrepancy caught between specialist agents by the conductor."""

    severity: str
    message: str
    affected_vendor: str


@dataclass
class ConductorReport:
    """Complete end-to-end dossier produced by the conductor."""

    compliance_envelope: AgentResponseEnvelope
    leveling_envelope: AgentResponseEnvelope
    risk_envelope: AgentResponseEnvelope
    cross_check_alerts: list[CrossCheckAlert]
    total_cost_usd: float
    total_latency_s: float
    requires_human_escalation: bool


class AmberConductor:
    """Thin orchestrator chaining compliance -> leveling -> risk with cross-checks."""

    def __init__(self, llm_client: GeminiClient | None = None):
        self.llm_client = llm_client or GeminiClient()
        self.compliance_agent = SpecComplianceAgent(llm_client=self.llm_client)
        self.leveling_agent = BidLevelingAgent(llm_client=self.llm_client)
        self.risk_agent = DeliveryRiskAgent(llm_client=self.llm_client)

    def run_pipeline(
        self,
        spec_path: str | Path,
        submittal_path: str | Path,
        scope_path: str | Path,
        bid_paths: list[str | Path],
        schedule_path: str | Path,
        po_path: str | Path,
    ) -> ConductorReport:
        """Execute compliance -> leveling -> risk and cross-check findings."""
        comp_env = self.compliance_agent.verify(spec_path, submittal_path)
        level_env = self.leveling_agent.level_bids(scope_path, bid_paths)
        risk_env = self.risk_agent.assess_risk(schedule_path, po_path)

        alerts = self._cross_check_specialists(comp_env, level_env, risk_env)

        total_cost = round(
            comp_env.metrics.est_cost_usd
            + level_env.metrics.est_cost_usd
            + risk_env.metrics.est_cost_usd,
            6,
        )
        total_latency = round(
            comp_env.metrics.latency_s + level_env.metrics.latency_s + risk_env.metrics.latency_s,
            4,
        )

        requires_escalation = (
            comp_env.needs_human_review
            or level_env.needs_human_review
            or risk_env.needs_human_review
            or len(alerts) > 0
        )

        return ConductorReport(
            compliance_envelope=comp_env,
            leveling_envelope=level_env,
            risk_envelope=risk_env,
            cross_check_alerts=alerts,
            total_cost_usd=total_cost,
            total_latency_s=total_latency,
            requires_human_escalation=requires_escalation,
        )

    def _cross_check_specialists(
        self,
        comp_env: AgentResponseEnvelope,
        level_env: AgentResponseEnvelope,
        risk_env: AgentResponseEnvelope,
    ) -> list[CrossCheckAlert]:
        """Catch disagreements or compounding risks between specialist agents."""
        alerts: list[CrossCheckAlert] = []

        # Extract recommended vendor from bid_leveling
        recommended_vendor = ""
        for f in level_env.findings:
            if f.label == "award_recommendation":
                # Format: "Award Recommendation: <Vendor> ($...)"
                parts = f.summary.split(":", 1)
                if len(parts) > 1:
                    recommended_vendor = parts[1].split("(")[0].strip()

        # Check 1: Did spec_compliance find deviations while bid_leveling gave an award?
        deviations = [f for f in comp_env.findings if f.label in ("deviates", "missing", "unclear")]
        if deviations and recommended_vendor:
            alerts.append(
                CrossCheckAlert(
                    severity="HIGH",
                    message=(
                        f"Spec Compliance flagged {len(deviations)} deviation(s)/omission(s) in submittal, "
                        f"conflicting with clean award progression for {recommended_vendor}."
                    ),
                    affected_vendor=recommended_vendor,
                )
            )

        # Check 2: Does delivery_risk show a critical_path_delay on the package?
        critical_delays = [f for f in risk_env.findings if f.label == "critical_path_delay"]
        if critical_delays:
            alerts.append(
                CrossCheckAlert(
                    severity="CRITICAL",
                    message=(
                        f"Delivery Risk identified {len(critical_delays)} critical-path schedule delay(s) "
                        f"({critical_delays[0].summary}). Expediting required before PO release."
                    ),
                    affected_vendor=recommended_vendor or "Package Supplier",
                )
            )

        return alerts


def register_demo_fixtures(client: GeminiClient) -> None:
    """Register deterministic mock fixtures for offline end-to-end demo."""
    # Spec compliance fixtures
    client.register_mock_response(
        "Enclosure",
        ClauseComparisonResult(
            verdict="deviates",
            spec_quote="Enclosure: NEMA 3R weather-resistant outdoor construction",
            submittal_quote="Enclosure Construction: NEMA 1 indoor painted steel enclosure",
            confidence=0.96,
            reasoning="Submittal offers indoor NEMA 1 steel instead of outdoor NEMA 3R enclosure.",
        ),
    )
    client.register_mock_response(
        "Bus Material",
        ClauseComparisonResult(
            verdict="deviates",
            spec_quote="Bus Material: 100% electrical grade copper busing with silver-plated contact surfaces",
            submittal_quote="Bus Material: High-strength aluminum tin-plated busing",
            confidence=0.95,
            reasoning="Submittal offers aluminum busing instead of specified 100% copper busing.",
        ),
    )

    # Bid leveling fixtures
    client.register_mock_response(
        "Apex Electric",
        BidExtractionOutput(vendor="Apex Electric", base_total_usd=420000.0, findings=[]),
    )
    client.register_mock_response(
        "VOLT-CORP ELECTRICAL",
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
                    reasoning="Volt-Corp base bid excludes crane rigging, creating a $35k+ GC scope gap.",
                ),
                ExtractedBidExclusion(
                    scope_item="Seismic Bracing & Anchorage",
                    issue_type="hidden_exclusion",
                    quote="Seismic bracing and structural anchorage excluded from base bid.",
                    locator="bid_voltcorp.txt, Note 5",
                    confidence=0.96,
                    reasoning="Seismic bracing excluded from base bid, requiring $17k-$18k normalization plug.",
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
                    reasoning="Summit Power excludes mandatory NETA third-party testing ($28k plug).",
                )
            ],
        ),
    )

    # Delivery risk fixtures
    client.register_mock_response(
        "PO-901",
        RiskDriverAnalysis(
            driver_summary="Submittal revision delayed copper busbar fabrication by 2 weeks.",
            mitigation_action="Authorize overtime factory shift and split-ship enclosure pad frame.",
            confidence=0.94,
        ),
    )
    client.register_mock_response(
        "PO-902",
        RiskDriverAnalysis(
            driver_summary="Factory acceptance testing queued behind utility backlog.",
            mitigation_action="Witness remote FAT via video stream to save 4 transit days.",
            confidence=0.91,
        ),
    )
    client.register_mock_response(
        "PO-903",
        RiskDriverAnalysis(
            driver_summary="Standard freight transit on track within schedule buffer.",
            mitigation_action="Maintain standard weekly tracking call.",
            confidence=0.95,
        ),
    )


def run_demo() -> None:
    """Execute full end-to-end Track 03 Conductor demonstration."""
    print("\n" + "=" * 76)
    print(" KAYA AI AMBER PROCUREMENT SUITE - FULL 3-AGENT CONDUCTOR LIVE DEMO")
    print("=" * 76)

    client = GeminiClient()
    mode_label = "OFFLINE DETERMINISTIC MOCK" if client.mock_mode else f"LIVE GEMINI API ({client.model})"
    print(f" Inference Mode: {mode_label}")
    if client.mock_mode:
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

    # 1. Spec Compliance Summary
    print("\n[STAGE 1/3] SPEC COMPLIANCE AGENT")
    print(
        f"  Status: {report.compliance_envelope.status.value.upper()} | Findings: {len(report.compliance_envelope.findings)}"
    )
    for f in report.compliance_envelope.findings[:2]:
        print(f"   - [{f.label.upper()}] {f.summary}")
        for s in f.sources:
            print(f'     Source ({s.file}): "{s.quote}"')

    # 2. Bid Leveling Summary
    print("\n[STAGE 2/3] BID LEVELING AGENT (100% Deterministic Math)")
    print(
        f"  Status: {report.leveling_envelope.status.value.upper()} | Findings: {len(report.leveling_envelope.findings)}"
    )
    for f in report.leveling_envelope.findings:
        print(f"   - [{f.label.upper()}] {f.summary}")
        print(f"     Rationale: {f.reasoning}")

    # 3. Delivery Risk Summary
    print("\n[STAGE 3/3] DELIVERY RISK AGENT (Ranked Critical-Path Float + P10/P50/P90)")
    print(
        f"  Status: {report.risk_envelope.status.value.upper()} | Needs Human Review: {report.risk_envelope.needs_human_review}"
    )
    for f in report.risk_envelope.findings:
        print(f"   - [{f.label.upper()}] {f.summary}")
        print(f"     Detail: {f.reasoning}")

    # 4. Cross-Specialist Discrepancy Gate
    print("\n[CONDUCTOR] CROSS-SPECIALIST DISCREPANCY GATE")
    for alert in report.cross_check_alerts:
        print(f"   ! [{alert.severity}] ({alert.affected_vendor}): {alert.message}")

    print("\n" + "-" * 76)
    print(f" TOTAL ESCALATION REQUIRED : {report.requires_human_escalation}")
    print(f" TOTAL SUITE COST / RUN    : ${report.total_cost_usd:.6f}")
    print(f" TOTAL SUITE LATENCY       : {report.total_latency_s:.4f}s")
    print("=" * 76 + "\n")


if __name__ == "__main__":
    run_demo()
