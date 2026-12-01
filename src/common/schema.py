"""Shared Envelope Schema (Pydantic v2).

All specialist sub-agents (spec_compliance, bid_leveling, delivery_risk) and the
conductor must return responses adhering strictly to this envelope.
"""

from enum import Enum

from pydantic import BaseModel, Field, field_validator, model_validator


class AgentStatus(str, Enum):
    OK = "ok"
    NEEDS_HUMAN_REVIEW = "needs_human_review"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    ERROR = "error"


class SourceCitation(BaseModel):
    """Citation pointing to exact source document, locator, and verbatim quote."""

    file: str = Field(..., description="Source document file path or identifier")
    locator: str = Field(
        ...,
        description="Locator within file (e.g. 'page 4, section 2.1' or 'row 12, cell C')",
    )
    quote: str = Field(
        ...,
        description="Exact quoted span from source text (maximum 25 words)",
    )

    @field_validator("quote")
    @classmethod
    def validate_quote_length(cls, v: str) -> str:
        words = v.strip().split()
        if len(words) > 25:
            raise ValueError(
                f"Quote must be <= 25 words. Received {len(words)} words: '{v[:50]}...'"
            )
        return v.strip()


class Finding(BaseModel):
    """Atomic finding with confidence, source citations, and bounded reasoning."""

    id: str = Field(..., description="Unique finding ID (e.g. 'F-001')")
    type: str = Field(
        ...,
        description="Category of finding (e.g. 'submittal_clause', 'bid_exclusion', 'schedule_float')",
    )
    summary: str = Field(..., description="Concise summary of finding")
    label: str = Field(..., description="Domain-specific label/verdict")
    confidence: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Confidence score in range [0.0, 1.0]",
    )
    sources: list[SourceCitation] = Field(
        default_factory=list,
        description="List of verified source citations grounding this finding",
    )
    reasoning: str = Field(
        ...,
        description="Evidence-grounded rationale (maximum 60 words)",
    )

    @field_validator("reasoning")
    @classmethod
    def validate_reasoning_length(cls, v: str) -> str:
        words = v.strip().split()
        if len(words) > 60:
            raise ValueError(f"Reasoning must be <= 60 words. Received {len(words)} words.")
        return v.strip()


class RunMetrics(BaseModel):
    """Execution cost, latency, and token metrics."""

    model: str = Field(..., description="Model identifier used for inference")
    latency_s: float = Field(..., ge=0.0, description="End-to-end latency in seconds")
    tokens_in: int = Field(default=0, ge=0, description="Input token count")
    tokens_out: int = Field(default=0, ge=0, description="Output token count")
    est_cost_usd: float = Field(default=0.0, ge=0.0, description="Estimated inference cost in USD")


class AgentResponseEnvelope(BaseModel):
    """Shared envelope returned by every Amber sub-agent."""

    agent: str = Field(..., description="Agent identifier (e.g. 'spec_compliance')")
    version: str = Field(..., description="Semantic version of agent (e.g. '0.1.0')")
    run_id: str = Field(..., description="Unique execution run identifier")
    status: AgentStatus = Field(..., description="Execution status")
    findings: list[Finding] = Field(default_factory=list, description="List of findings")
    overall_confidence: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Overall confidence in range [0.0, 1.0]",
    )
    needs_human_review: bool = Field(
        ...,
        description="True if confidence < 0.6, sources conflict, or manual sign-off required",
    )
    metrics: RunMetrics = Field(..., description="Execution metrics")

    @model_validator(mode="after")
    def validate_status_and_review_consistency(self) -> "AgentResponseEnvelope":
        # Rule: If overall_confidence < 0.6 or any finding confidence < 0.6, needs_human_review MUST be True
        low_confidence = self.overall_confidence < 0.60 or any(
            f.confidence < 0.60 for f in self.findings
        )
        if low_confidence and not self.needs_human_review:
            raise ValueError("needs_human_review must be True when confidence is below 0.60.")

        # Rule: If needs_human_review is True, status cannot be 'ok'
        if self.needs_human_review and self.status == AgentStatus.OK:
            raise ValueError(
                "status cannot be 'ok' when needs_human_review is True. Expected 'needs_human_review'."
            )

        # Rule: If status is 'insufficient_evidence', overall_confidence should reflect uncertainty
        if self.status == AgentStatus.INSUFFICIENT_EVIDENCE and self.overall_confidence > 0.50:
            raise ValueError(
                "overall_confidence cannot exceed 0.50 when status is 'insufficient_evidence'."
            )

        return self
