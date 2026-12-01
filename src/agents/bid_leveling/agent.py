"""Bid Leveling Agent.

Normalizes competing subcontractor bids to a common scope, uncovers hidden
exclusions with verified source quotes, computes leveled totals using 100%
deterministic Python math (zero LLM arithmetic), and recommends an award.
"""

import uuid
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from src.agents.bid_leveling.parser import ParsedBid, parse_bid_file
from src.agents.spec_compliance.agent import truncate_words
from src.agents.spec_compliance.parser import read_document_text
from src.common.llm import GeminiClient
from src.common.quote_verify import verify_quote
from src.common.schema import (
    AgentResponseEnvelope,
    AgentStatus,
    Finding,
    RunMetrics,
    SourceCitation,
)


class ExtractedBidExclusion(BaseModel):
    """Structured extraction of a hidden exclusion or scope gap from a bid."""

    scope_item: str = Field(..., description="Standardized scope item name (e.g. 'Crane Rigging')")
    issue_type: Literal["hidden_exclusion", "unit_mismatch", "scope_gap"]
    quote: str = Field(..., description="Exact verbatim quote <=25 words from bid")
    locator: str = Field(..., description="Page, note, or row locator")
    confidence: float = Field(..., ge=0.0, le=1.0)
    reasoning: str = Field(..., description="Concise explanation <=60 words")


class BidExtractionOutput(BaseModel):
    """LLM extraction of unstructured bid base price and exclusions."""

    vendor: str
    base_total_usd: float = Field(..., ge=0.0)
    findings: list[ExtractedBidExclusion] = Field(default_factory=list)


class BidLevelingAgent:
    """Specialist sub-agent for deterministic multi-bid leveling and award recommendation."""

    def __init__(self, llm_client: GeminiClient | None = None, version: str = "0.1.0"):
        self.llm_client = llm_client or GeminiClient()
        self.version = version

    def level_bids(
        self,
        scope_path: str | Path,
        bid_paths: list[str | Path],
        run_id: str | None = None,
    ) -> AgentResponseEnvelope:
        """Normalize competing bids to a common scope and recommend an award."""
        run_id = run_id or f"run-bl-{uuid.uuid4().hex[:8]}"
        scope_file = Path(scope_path)

        if (
            not scope_file.exists()
            or len(bid_paths) < 2
            or not all(Path(p).exists() for p in bid_paths)
        ):
            return AgentResponseEnvelope(
                agent="bid_leveling",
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

        scope_text, _ = read_document_text(scope_file)
        parsed_bids = [parse_bid_file(p) for p in bid_paths]

        findings: list[Finding] = []
        vendor_ledgers: list[dict] = []
        total_latency = 0.0
        total_tokens_in = 0
        total_tokens_out = 0
        total_cost = 0.0
        finding_idx = 1

        # 1. Extract exclusions & base totals per bid
        for bid in parsed_bids:
            extraction, metrics = self._extract_bid_details(scope_text, bid, run_id)
            total_latency += metrics.latency_s
            total_tokens_in += metrics.tokens_in
            total_tokens_out += metrics.tokens_out
            total_cost += metrics.est_cost_usd

            # Deterministic math for structured CSV/XLSX tables
            if bid.is_structured_table and bid.line_items:
                base_total = round(sum(item.total_price_usd for item in bid.line_items), 2)
            else:
                base_total = round(extraction.base_total_usd, 2)

            excluded_items: list[str] = []
            has_unit_mismatch = False

            for ext in extraction.findings:
                quote = truncate_words(ext.quote, 25)
                is_valid, _score, matched_span = verify_quote(
                    bid.raw_text, quote, threshold=0.88, max_words=25
                )

                conf = ext.confidence
                label = ext.issue_type
                reasoning = truncate_words(ext.reasoning, 60)
                sources: list[SourceCitation] = []

                if is_valid:
                    sources.append(
                        SourceCitation(
                            file=bid.file_name,
                            locator=ext.locator or bid.file_name,
                            quote=matched_span or quote,
                        )
                    )
                else:
                    # Downgrade unverified quote
                    conf = min(conf, 0.50)
                    label = "unclear"
                    reasoning = (
                        "Exclusion/gap claimed but verbatim quote failed programmatic verification."
                    )

                if label == "unit_mismatch":
                    has_unit_mismatch = True
                elif label in ("hidden_exclusion", "scope_gap"):
                    excluded_items.append(ext.scope_item)

                findings.append(
                    Finding(
                        id=f"BL-{finding_idx:03d}",
                        type="bid_discrepancy",
                        summary=f"{bid.vendor} - {ext.scope_item}: {label.replace('_', ' ').upper()}",
                        label=label,
                        confidence=round(conf, 4),
                        sources=sources,
                        reasoning=reasoning,
                    )
                )
                finding_idx += 1

            vendor_ledgers.append(
                {
                    "vendor": bid.vendor,
                    "file": bid.file_name,
                    "raw_text": bid.raw_text,
                    "line_items": bid.line_items,
                    "base_total_usd": base_total,
                    "excluded_items": excluded_items,
                    "has_unit_mismatch": has_unit_mismatch,
                }
            )

        # 2. Deterministic Normalization Math (Peer-Median Plug Calculation)
        # Collect known unit/item prices from compliant structured bids
        peer_item_prices: dict[str, list[float]] = {}
        for ledger in vendor_ledgers:
            for item in ledger["line_items"]:
                if item.total_price_usd > 0:
                    key = item.description.lower()
                    peer_item_prices.setdefault(key, []).append(item.total_price_usd)

        for ledger in vendor_ledgers:
            plug_total = 0.0
            plug_details: list[str] = []
            for ex_item in ledger["excluded_items"]:
                plug_cost = self._lookup_peer_plug(ex_item, peer_item_prices)
                plug_total += plug_cost
                plug_details.append(f"{ex_item} (+${plug_cost:,.0f})")

            ledger["plug_total_usd"] = round(plug_total, 2)
            ledger["leveled_total_usd"] = round(ledger["base_total_usd"] + plug_total, 2)
            ledger["plug_details"] = plug_details

        # 3. Determine Award Recommendation (Exclude non-comparable unit mismatches if possible)
        comparable = [v for v in vendor_ledgers if not v["has_unit_mismatch"]]
        pool = comparable if comparable else vendor_ledgers
        winner = min(pool, key=lambda x: x["leveled_total_usd"])

        any_mismatch = any(v["has_unit_mismatch"] for v in vendor_ledgers)
        rec_conf = 0.55 if any_mismatch else 0.94
        rec_reasoning = (
            f"Recommended {winner['vendor']} with lowest leveled cost ${winner['leveled_total_usd']:,.0f} "
            f"(Base: ${winner['base_total_usd']:,.0f}, Scope Plugs: +${winner['plug_total_usd']:,.0f})."
        )
        if any_mismatch:
            rec_reasoning += (
                " Note: Unit mismatch detected in competing bid; human review required."
            )

        # Ground recommendation in winner's file
        winner_snippet = truncate_words(
            winner["raw_text"].splitlines()[0] if winner["raw_text"] else winner["vendor"], 20
        )
        findings.append(
            Finding(
                id=f"BL-{finding_idx:03d}",
                type="award_recommendation",
                summary=f"Award Recommendation: {winner['vendor']} (${winner['leveled_total_usd']:,.0f} leveled)",
                label="award_recommendation",
                confidence=rec_conf,
                sources=[
                    SourceCitation(
                        file=winner["file"],
                        locator=f"{winner['file']}, total evaluation",
                        quote=winner_snippet,
                    )
                ],
                reasoning=truncate_words(rec_reasoning, 60),
            )
        )

        overall_confidence = (
            round(sum(f.confidence for f in findings) / len(findings), 4) if findings else 0.0
        )
        needs_human_review = overall_confidence < 0.60 or any(
            f.confidence < 0.60 or f.label in ("unit_mismatch", "unclear") for f in findings
        )
        status = AgentStatus.NEEDS_HUMAN_REVIEW if needs_human_review else AgentStatus.OK

        return AgentResponseEnvelope(
            agent="bid_leveling",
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

    def _lookup_peer_plug(self, excluded_item: str, peer_prices: dict[str, list[float]]) -> float:
        """Deterministic median/average plug price from competing bids for missing scope."""
        ex_lower = excluded_item.lower()
        keywords = [w for w in ex_lower.split() if len(w) > 3]
        matched_prices: list[float] = []
        for desc, prices in peer_prices.items():
            if any(kw in desc for kw in keywords):
                matched_prices.extend(prices)

        if matched_prices:
            matched_prices.sort()
            mid = len(matched_prices) // 2
            return round(matched_prices[mid], 2)
        return 25000.0  # Conservative fallback plug if no peer itemized price exists

    def _extract_bid_details(
        self, scope_text: str, bid: ParsedBid, run_id: str
    ) -> tuple[BidExtractionOutput, RunMetrics]:
        """Use LLM strictly for semantic extraction of exclusions/unit mismatches."""
        prompt = f"""You are a Principal Construction Estimator for Kaya AI Amber.
Analyze the following subcontractor bid against the Master Scope of Work.

VENDOR: {bid.vendor}
FILE: {bid.file_name}

MASTER SCOPE OF WORK:
\"\"\"
{scope_text[:2500]}
\"\"\"

SUBCONTRACTOR BID TEXT:
\"\"\"
{bid.raw_text[:3500]}
\"\"\"

INSTRUCTIONS:
1. Extract the base_total_usd stated in the bid.
2. Identify any hidden exclusions, scope gaps (required items omitted or explicitly excluded), or unit mismatches (e.g., Lump Sum without quantity vs Linear Feet).
3. For every discrepancy, provide an exact verbatim quote <= 25 words from the bid text.
"""
        return self.llm_client.generate_structured(
            prompt=prompt,
            response_schema=BidExtractionOutput,
            system_instruction="Never fabricate quotes or exclusions. Quote verbatim from the bid text.",
            run_id=run_id,
            agent="bid_leveling",
        )
