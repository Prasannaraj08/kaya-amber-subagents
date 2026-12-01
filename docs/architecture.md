# System Architecture: Kaya Amber Sub-Agents Suite

## Overview
A production-grade suite of three vertical specialist procurement agents built for the **Kaya AI Grand Challenge (Edition 2)**. The system is designed to plug directly into Kaya's primary procurement agent **Amber** via the official **Model Context Protocol (MCP)** or run autonomously via a thin orchestrator (`conductor.py`).

```mermaid
flowchart TD
    subgraph ClientLayer ["Invocation Layer"]
        amber["Kaya Amber / Conductor"]
        mcp_client["MCP Client (IDE / Workflow)"]
    end

    subgraph FastMCP_Server ["Unified FastMCP Server (src/mcp_server.py)"]
        direction TB
        tool_compliance["tool: check_spec_compliance"]
        tool_leveling["tool: level_bids"]
        tool_risk["tool: assess_delivery_risk"]
    end

    subgraph AgentsSuite ["Specialist Agents Suite (src/agents/)"]
        subgraph SpecAgent ["Spec Compliance Agent"]
            p_spec["PDF / Spec Parser"]
            c_extract["Clause Matcher"]
            q_spec["Quote Verifier"]
            v_spec["Labeler (Complies/Deviates/Missing)"]
        end

        subgraph BidAgent ["Bid Leveling Agent"]
            p_bid["Bid Ingestion (CSV/PDF)"]
            m_norm["Deterministic Math Normalizer"]
            e_hunt["Exclusion & Scope Gap Hunter"]
            v_bid["Audited Award Recommendation"]
        end

        subgraph RiskAgent ["Delivery Risk Agent"]
            f_match["Fuzzy Schedule/PO Matcher"]
            f_calc["Deterministic Float Calculator"]
            d_range["Delay Range Forecast (P10/P50/P90)"]
            v_risk["Critical Path Delay Ranking"]
        end
    end

    subgraph DefenseGates ["Programmatic Integrity Gates (src/common/)"]
        direction LR
        quote_engine["Quote Verification Engine (>=0.92 Fuzzy Match)"]
        schema_validator["Pydantic v2 Envelope Validator"]
        abstention_gate["Abstention / Human Review Gate (Conf < 0.60)"]
        metrics_logger["Token, Latency & Cost Logger (metrics.jsonl)"]
    end

    amber --> tool_compliance & tool_leveling & tool_risk
    mcp_client --> tool_compliance & tool_leveling & tool_risk

    tool_compliance --> SpecAgent
    tool_leveling --> BidAgent
    tool_risk --> RiskAgent

    SpecAgent --> DefenseGates
    BidAgent --> DefenseGates
    RiskAgent --> DefenseGates

    DefenseGates --> SharedEnvelope["Standard JSON Response Envelope"]
```

## Non-Negotiable Architectural Invariants
1. **Zero Mathematical Hallucinations:** All cost summations, variances, schedule float subtractions, and date arithmetic are executed strictly in deterministic Python code. The LLM is restricted to semantic reasoning and clause extraction.
2. **Programmatic Citation Grounding:** Every finding must cite a quote <= 25 words verified with fuzzy matching ratio $\ge 0.92$ against the raw source document. Unverified quotes are rejected or downgraded.
3. **Abstention as an Engineered Feature:** If confidence $< 0.60$ or sources conflict, the agent sets `needs_human_review: true`.
4. **Structured JSON Envelope:** Every tool returns the identical `AgentResponseEnvelope` model, ensuring unified telemetry and downstream consumption by Amber.
