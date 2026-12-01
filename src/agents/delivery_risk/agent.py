"""Delivery Risk Agent.

Links project schedule milestones with Purchase Order (PO) rows via fuzzy matching,
performs 100% deterministic float/slack calculations, outputs P10/P50/P90 delay
ranges (never single dates), and uses the LLM strictly for driver explanation and
actionable mitigation recommendations.
"""

import uuid
from datetime import datetime
from pathlib import Path

import pandas as pd
from pydantic import BaseModel, Field
from rapidfuzz import fuzz

from src.agents.spec_compliance.agent import truncate_words
from src.common.llm import GeminiClient
from src.common.quote_verify import verify_quote
from src.common.schema import (
    AgentResponseEnvelope,
    AgentStatus,
    Finding,
    RunMetrics,
    SourceCitation,
)


class RiskDriverAnalysis(BaseModel):
    """LLM explanation of delay drivers and mitigation options."""

    driver_summary: str = Field(..., description="Root cause driver from PO notes (<=35 words)")
    mitigation_action: str = Field(..., description="Actionable mitigation step (<=25 words)")
    confidence: float = Field(..., ge=0.0, le=1.0)


def compute_deterministic_delay_range(
    required_date_str: str,
    expected_date_str: str,
    lead_time_weeks: int,
) -> tuple[int, int, int, int]:
    """Deterministically compute slack/float and P10/P50/P90 delay ranges in days.

    Returns:
        (float_days, p10_delay_days, p50_delay_days, p90_delay_days)
        Negative float_days indicates schedule slip (e.g. -14 days = 14 days late).
    """
    req_dt = datetime.strptime(required_date_str.strip(), "%Y-%m-%d")
    exp_dt = datetime.strptime(expected_date_str.strip(), "%Y-%m-%d")
    float_days = (req_dt - exp_dt).days

    if float_days < 0:
        # Item is already projecting late
        base_slip = abs(float_days)
        p10 = max(1, round(base_slip * 0.75))
        p50 = base_slip
        p90 = round(base_slip * 1.50 + max(3, lead_time_weeks * 0.25))
    elif float_days <= 7:
        # Tight buffer (near-zero float risk)
        p10 = 0
        p50 = max(2, 7 - float_days)
        p90 = round(p50 + max(7, lead_time_weeks * 0.4))
    else:
        # Healthy buffer
        p10 = 0
        p50 = 0
        p90 = max(0, round(lead_time_weeks * 0.3) - float_days)

    return float_days, p10, p50, p90


class DeliveryRiskAgent:
    """Specialist sub-agent for critical-path PO & schedule delay forecasting."""

    def __init__(self, llm_client: GeminiClient | None = None, version: str = "0.1.0"):
        self.llm_client = llm_client or GeminiClient()
        self.version = version

    def assess_risk(
        self,
        schedule_path: str | Path,
        po_path: str | Path,
        run_id: str | None = None,
        match_threshold: float = 65.0,
    ) -> AgentResponseEnvelope:
        """Analyze schedule and PO rows, returning ranked delay ranges."""
        run_id = run_id or f"run-dr-{uuid.uuid4().hex[:8]}"
        sched_file = Path(schedule_path)
        po_file = Path(po_path)

        if not sched_file.exists() or not po_file.exists():
            return AgentResponseEnvelope(
                agent="delivery_risk",
                version=self.version,
                run_id=run_id,
                status=AgentStatus.INSUFFICIENT_EVIDENCE,
                findings=[],
                overall_confidence=0.0,
                needs_human_review=True,
                metrics=RunMetrics(
                    model=self.llm_client.model,
                    latency_s=0.0,
                    tokens_in=0,
                    tokens_out=0,
                    est_cost_usd=0.0,
                ),
            )

        sched_df = pd.read_csv(sched_file)
        po_df = pd.read_csv(po_file)

        po_raw = po_file.read_text(encoding="utf-8")

        findings: list[Finding] = []
        total_latency = 0.0
        total_tokens_in = 0
        total_tokens_out = 0
        total_cost = 0.0

        ranked_items: list[tuple[int, Finding]] = []

        for po_idx, po_row in po_df.iterrows():
            po_id = str(po_row["po_id"])
            po_desc = str(po_row["item_description"])
            po_vendor = str(po_row["vendor"])
            exp_date = str(po_row["expected_delivery_date"])
            lead_weeks = int(po_row.get("lead_time_weeks", 12))
            notes = str(po_row.get("risk_factor_notes", ""))

            # Fuzzy link PO item to Schedule equipment_name
            best_score = 0.0
            best_sched_row = None
            best_sched_idx = -1

            for s_idx, s_row in sched_df.iterrows():
                score = fuzz.token_set_ratio(po_desc.lower(), str(s_row["equipment_name"]).lower())
                if score > best_score:
                    best_score = score
                    best_sched_row = s_row
                    best_sched_idx = int(s_idx)

            po_quote = f"{po_id},{po_vendor},{po_desc},{exp_date}"
            po_valid, _, _ = verify_quote(po_raw, po_quote, threshold=0.80, max_words=25)
            po_citation = SourceCitation(
                file=po_file.name,
                locator=f"{po_file.name}, row {int(po_idx) + 2}",
                quote=truncate_words(po_quote, 25),
            )

            # Flag unmatched PO items
            if best_sched_row is None or best_score < match_threshold:
                finding = Finding(
                    id=f"DR-{po_id}",
                    type="unmatched_po_item",
                    summary=f"{po_id} ({po_desc}): UNMATCHED TO MASTER SCHEDULE",
                    label="unmatched_item",
                    confidence=0.45,
                    sources=[po_citation] if po_valid else [],
                    reasoning=f"PO item '{po_desc}' failed fuzzy schedule linking (best match {best_score:.0f}% < {match_threshold:.0f}%). Requires manual linking.",
                )
                ranked_items.append((50, finding))  # Moderate priority for review
                continue

            req_date = str(best_sched_row["required_on_site_date"])
            act_id = str(best_sched_row["activity_id"])
            equip_name = str(best_sched_row["equipment_name"])
            is_critical = bool(best_sched_row.get("critical_path", False))

            # 100% Deterministic Float & Delay Range Calculation
            float_days, p10, p50, p90 = compute_deterministic_delay_range(
                req_date, exp_date, lead_weeks
            )

            sched_quote = f"{act_id},{equip_name},{req_date}"
            sched_citation = SourceCitation(
                file=sched_file.name,
                locator=f"{sched_file.name}, row {best_sched_idx + 2}",
                quote=truncate_words(sched_quote, 25),
            )

            # LLM used ONLY for semantic explanation & mitigation
            analysis, metrics = self._explain_drivers(
                po_id, po_desc, float_days, p10, p50, p90, notes, run_id
            )
            total_latency += metrics.latency_s
            total_tokens_in += metrics.tokens_in
            total_tokens_out += metrics.tokens_out
            total_cost += metrics.est_cost_usd

            if float_days < 0 and is_critical:
                label = "critical_path_delay"
                severity = 1000 + abs(float_days)
            elif float_days < 0:
                label = "lead_time_variance"
                severity = 500 + abs(float_days)
            elif float_days <= 7:
                label = "zero_float_risk"
                severity = 200 + (7 - float_days)
            else:
                label = "on_track"
                severity = 10

            reasoning = truncate_words(
                f"Float: {float_days}d | Delay Range: P10={p10}d, P50={p50}d, P90={p90}d. "
                f"Driver: {analysis.driver_summary} Mitigation: {analysis.mitigation_action}",
                60,
            )

            finding = Finding(
                id=f"DR-{po_id}",
                type="delivery_delay_risk",
                summary=f"{po_id} ({equip_name}): {label.upper()} | P10={p10}d P50={p50}d P90={p90}d",
                label=label,
                confidence=round(analysis.confidence, 4),
                sources=[po_citation, sched_citation],
                reasoning=reasoning,
            )
            ranked_items.append((severity, finding))

        # Rank items highest risk first
        ranked_items.sort(key=lambda x: x[0], reverse=True)
        findings = [item[1] for item in ranked_items]

        overall_confidence = (
            round(sum(f.confidence for f in findings) / len(findings), 4) if findings else 0.0
        )
        needs_human_review = overall_confidence < 0.60 or any(
            f.confidence < 0.60 or f.label == "unmatched_item" for f in findings
        )
        status = AgentStatus.NEEDS_HUMAN_REVIEW if needs_human_review else AgentStatus.OK

        return AgentResponseEnvelope(
            agent="delivery_risk",
            version=self.version,
            run_id=run_id,
            status=status,
            findings=findings,
            overall_confidence=overall_confidence,
            needs_human_review=needs_human_review,
            metrics=RunMetrics(
                model=self.llm_client.model,
                latency_s=round(total_latency, 4),
                tokens_in=total_tokens_in,
                tokens_out=total_tokens_out,
                est_cost_usd=round(total_cost, 6),
            ),
        )

    def _explain_drivers(
        self,
        po_id: str,
        item: str,
        float_days: int,
        p10: int,
        p50: int,
        p90: int,
        notes: str,
        run_id: str,
    ) -> tuple[RiskDriverAnalysis, RunMetrics]:
        prompt = f"""Explain the delivery risk driver and recommend a mitigation for PO {po_id}.
Item: {item}
Calculated Float: {float_days} days
Delay Range: P10={p10}d, P50={p50}d, P90={p90}d
PO Risk Notes: {notes}
"""
        return self.llm_client.generate_structured(
            prompt=prompt,
            response_schema=RiskDriverAnalysis,
            system_instruction="Summarize root cause from notes and suggest practical construction mitigation.",
            run_id=run_id,
            agent="delivery_risk",
        )
