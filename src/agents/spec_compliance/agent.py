"""Spec Compliance Agent.

Checks supplier submittals against project technical specifications line by line.
Enforces:
1. Every finding must carry source citations with verified quotes (<= 25 words).
2. Deviation without a verified quote from BOTH documents must be downgraded to needs_human_review.
3. Strict confidence bounds [0, 1] and calibrated abstention.
4. Returns standardized AgentResponseEnvelope.
"""

import uuid
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from src.agents.spec_compliance.parser import (
    AtomicRequirement,
    extract_atomic_requirements,
    read_document_text,
)
from src.common.llm import GeminiClient
from src.common.quote_verify import verify_quote
from src.common.schema import (
    AgentResponseEnvelope,
    AgentStatus,
    Finding,
    RunMetrics,
    SourceCitation,
)


class ClauseComparisonResult(BaseModel):
    """Structured extraction output for single clause comparison."""

    verdict: Literal["complies", "deviates", "missing", "unclear"] = Field(
        ...,
        description="Compliance verdict: complies, deviates, missing, or unclear",
    )
    spec_quote: str = Field(
        ...,
        description="Exact quote from specification justifying requirement (<=25 words)",
    )
    submittal_quote: str = Field(
        default="",
        description="Exact quote from submittal if mentioned (<=25 words, empty if missing)",
    )
    confidence: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Confidence score in range [0.0, 1.0]",
    )
    reasoning: str = Field(
        ...,
        description="Evidence-grounded rationale (maximum 60 words)",
    )


def truncate_words(text: str, max_words: int) -> str:
    """Ensure text does not exceed max_words."""
    words = text.strip().split()
    if len(words) <= max_words:
        return text.strip()
    return " ".join(words[:max_words])


class SpecComplianceAgent:
    """Specialist sub-agent for autonomous specification vs submittal verification."""

    def __init__(
        self,
        llm_client: GeminiClient | None = None,
        version: str = "0.1.0",
    ):
        self.llm_client = llm_client or GeminiClient()
        self.version = version

    def verify(
        self,
        spec_path: str | Path,
        submittal_path: str | Path,
        run_id: str | None = None,
    ) -> AgentResponseEnvelope:
        """Run line-by-line compliance verification between spec and submittal."""
        run_id = run_id or f"run-sc-{uuid.uuid4().hex[:8]}"

        spec_file = Path(spec_path)
        submittal_file = Path(submittal_path)

        if not spec_file.exists() or not submittal_file.exists():
            return AgentResponseEnvelope(
                agent="spec_compliance",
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

        spec_text, _ = read_document_text(spec_file)
        submittal_text, _ = read_document_text(submittal_file)

        requirements = extract_atomic_requirements(spec_text, file_name=spec_file.name)

        findings: list[Finding] = []
        total_latency = 0.0
        total_tokens_in = 0
        total_tokens_out = 0
        total_cost = 0.0

        for req in requirements:
            comparison, metrics = self._compare_requirement(
                req=req,
                spec_text=spec_text,
                submittal_text=submittal_text,
                run_id=run_id,
            )

            total_latency += metrics.latency_s
            total_tokens_in += metrics.tokens_in
            total_tokens_out += metrics.tokens_out
            total_cost += metrics.est_cost_usd

            finding = self._build_finding(
                req=req,
                comp=comparison,
                spec_file=spec_file.name,
                submittal_file=submittal_file.name,
                spec_text=spec_text,
                submittal_text=submittal_text,
            )
            findings.append(finding)

        # Calculate overall confidence as mean of individual finding confidences
        if findings:
            overall_confidence = round(sum(f.confidence for f in findings) / len(findings), 4)
        else:
            overall_confidence = 0.0

        # Mandatory Review Rule: If confidence < 0.60 or any finding is unclear/missing/ungrounded
        needs_human_review = overall_confidence < 0.60 or any(
            f.confidence < 0.60 or f.label in ("unclear", "missing", "needs_human_review")
            for f in findings
        )

        status = AgentStatus.NEEDS_HUMAN_REVIEW if needs_human_review else AgentStatus.OK

        combined_metrics = RunMetrics(
            model=self.llm_client.model,
            latency_s=round(total_latency, 4),
            tokens_in=total_tokens_in,
            tokens_out=total_tokens_out,
            est_cost_usd=round(total_cost, 6),
        )

        return AgentResponseEnvelope(
            agent="spec_compliance",
            version=self.version,
            run_id=run_id,
            status=status,
            findings=findings,
            overall_confidence=overall_confidence,
            needs_human_review=needs_human_review,
            metrics=combined_metrics,
        )

    def _compare_requirement(
        self,
        req: AtomicRequirement,
        spec_text: str,
        submittal_text: str,
        run_id: str,
    ) -> tuple[ClauseComparisonResult, RunMetrics]:
        """Prompt LLM for clause-level structured extraction."""
        prompt = f"""You are a Principal Specification Auditor for Kaya AI Amber.
Compare the following technical requirement against the supplier submittal text.

REQUIREMENT TO VERIFY:
ID: {req.id}
Section: {req.section}
Title: {req.title}
Text: {req.text}

SUBMITTAL TEXT:
\"\"\"
{submittal_text[:4000]}
\"\"\"

SPECIFICATION TEXT (FOR CONTEXT):
\"\"\"
{spec_text[:4000]}
\"\"\"

INSTRUCTIONS:
1. Determine verdict:
   - 'complies': Submittal satisfies or exceeds requirement.
   - 'deviates': Submittal contradicts, offers lower rating, or changes material/spec.
   - 'missing': Submittal fails to mention or supply data for this requirement.
   - 'unclear': Submittal is ambiguous or contradictory.
2. Provide verbatim quotes:
   - spec_quote: verbatim excerpt from spec text (<=25 words).
   - submittal_quote: verbatim excerpt from submittal text (<=25 words, empty string if missing).
3. Provide confidence in [0.0, 1.0].
4. Provide concise reasoning in <= 60 words.
"""
        system_instruction = (
            "You are a strict construction procurement compliance auditor. "
            "Never fabricate quotes. Quotes must be verbatim from the provided texts."
        )

        return self.llm_client.generate_structured(
            prompt=prompt,
            response_schema=ClauseComparisonResult,
            system_instruction=system_instruction,
            run_id=run_id,
            agent="spec_compliance",
        )

    def _build_finding(
        self,
        req: AtomicRequirement,
        comp: ClauseComparisonResult,
        spec_file: str,
        submittal_file: str,
        spec_text: str,
        submittal_text: str,
    ) -> Finding:
        """Validate quotes programmatically and enforce the deviation dual-quote invariant."""
        # Clean quotes to meet length constraints
        spec_quote = truncate_words(comp.spec_quote or req.text, 25)
        submittal_quote = truncate_words(comp.submittal_quote, 25)
        reasoning = truncate_words(comp.reasoning, 60)

        # Verify spec quote in spec text
        spec_quote_valid, _spec_score, spec_span = verify_quote(
            spec_text, spec_quote, threshold=0.88, max_words=25
        )
        if not spec_quote_valid and req.text:
            # Fallback to requirement text excerpt
            spec_quote = truncate_words(req.text, 20)
            spec_quote_valid, _spec_score, spec_span = verify_quote(
                spec_text, spec_quote, threshold=0.88, max_words=25
            )

        # Verify submittal quote in submittal text
        submittal_quote_valid = False
        sub_span = ""
        if submittal_quote:
            submittal_quote_valid, _sub_score, sub_span = verify_quote(
                submittal_text, submittal_quote, threshold=0.88, max_words=25
            )

        sources: list[SourceCitation] = []
        if spec_quote_valid:
            sources.append(
                SourceCitation(
                    file=spec_file,
                    locator=req.locator,
                    quote=spec_span or spec_quote,
                )
            )

        if submittal_quote_valid:
            sources.append(
                SourceCitation(
                    file=submittal_file,
                    locator=f"{submittal_file}, matching excerpt",
                    quote=sub_span or submittal_quote,
                )
            )

        label = comp.verdict
        confidence = comp.confidence

        # NON-NEGOTIABLE RULE:
        # Deviation without a verified quote from BOTH documents must be downgraded to needs_human_review.
        if label == "deviates":
            if not (spec_quote_valid and submittal_quote_valid):
                label = "unclear"
                confidence = min(confidence, 0.50)
                reasoning = (
                    f"Deviation claimed but missing verified quotes from both documents. "
                    f"Spec verified: {spec_quote_valid}, Submittal verified: {submittal_quote_valid}."
                )

        # If complies but submittal quote is invalid/unverified -> downgrade
        elif label == "complies" and not submittal_quote_valid:
            label = "unclear"
            confidence = min(confidence, 0.50)
            reasoning = "Submittal compliance claimed but verbatim supporting quote could not be verified in text."

        # If missing but spec quote is not verified -> downgrade
        elif label == "missing" and not spec_quote_valid:
            confidence = min(confidence, 0.50)

        summary = f"{req.title}: {label.upper()} ({confidence * 100:.0f}% confidence)"

        return Finding(
            id=req.id,
            type="specification_compliance",
            summary=summary,
            label=label,
            confidence=round(confidence, 4),
            sources=sources,
            reasoning=reasoning,
        )
