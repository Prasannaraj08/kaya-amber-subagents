# Kaya Amber Sub-Agents Suite

A production-grade suite of three vertical specialist procurement agents built for the **Kaya AI Grand Challenge (Edition 2)**, Track 03 (Vertical Agents / Amber Sub-Agents).

![Amber Mission-Critical Procurement Suite](assets/amber_procurement_suite_hero.jpg)

---

## System Architecture
Exposed through **ONE FastMCP server** ([`src/mcp_server.py`](src/mcp_server.py)) sharing one unified Pydantic v2 JSON response envelope ([`src/common/schema.py`](src/common/schema.py)):

1. **`spec_compliance`** ([`src/agents/spec_compliance/`](src/agents/spec_compliance/)): Checks supplier equipment submittals against technical project specs clause-by-clause. Enforces dual-quote verification on deviations.
2. **`bid_leveling`** ([`src/agents/bid_leveling/`](src/agents/bid_leveling/)): Normalizes competing subcontractor bids (CSV/XLSX/TXT/PDF), flags hidden exclusions, detects unit mismatches, and recommends an award using **100% deterministic Python math**.
3. **`delivery_risk`** ([`src/agents/delivery_risk/`](src/agents/delivery_risk/)): Fuzzy-links Purchase Orders to Master Schedules, computes float deterministically, and ranks critical-path items with probabilistic **P10 / P50 / P90 delay ranges**.
4. **`conductor`** ([`src/conductor.py`](src/conductor.py)): Chains `compliance -> leveling -> risk` with a Cross-Specialist Discrepancy Gate that catches inter-agent conflicts.

---

## Non-Negotiable Trust Guardrails
* **Programmatic Quote Verification:** Every finding must cite a verbatim quote ($\le 25$ words) verified programmatically ($\ge 0.88$ fuzzy match) against the raw source text.
* **Calibrated Abstention:** Findings with confidence $< 0.60$, missing clauses, unit mismatches, or unverified quotes automatically set `needs_human_review: true`.
* **Zero Math Hallucinations:** All bid totals, scope plugs, schedule floats, and delay ranges execute in deterministic Python.
* **MCP Native:** Ready for Amber integration via [`mcp-config.json`](mcp-config.json).

---

## Evaluation Results (`make eval` / `python run.py eval`)
Model: `gemini-2.5-flash` (structured JSON output, temperature $\le 0.2$, offline mock mode available for hermetic CI).

| Specialist Agent | Gold Cases | Accuracy / F1 | Citation Verification | Planted Trap Detection | Avg Cost / Run |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `spec_compliance` | 2 | **1.00** | **100.0%** | **100.0%** | \$0.000180 |
| `bid_leveling` | 2 | **1.00** | **100.0%** | **100.0%** | \$0.000310 |
| `delivery_risk` | 1 | **1.00** | **100.0%** | **100.0%** | \$0.000105 |

---

## Setup & Execution
```bash
# 1. Setup virtual environment and dependencies
make setup   # or: python run.py setup

# 2. Run full test suite (unit, integration, & adversarial tests)
make test    # or: python run.py test

# 3. Run end-to-end 3-agent conductor live demo
make demo    # or: python run.py demo

# 4. Run gold benchmark evaluation
make eval    # or: python run.py eval
```

## Documentation & Assets
* [`docs/architecture.md`](docs/architecture.md) — Mermaid system architecture & invariants
* [`docs/decisions.md`](docs/decisions.md) — Architecture Decision Records (ADRs)
* [`docs/demo_video_script.md`](docs/demo_video_script.md) — 5-minute demo video script
* [`docs/pitch_deck_outline.md`](docs/pitch_deck_outline.md) — 10-slide presentation outline
* [`data/README.md`](data/README.md) — Synthetic dataset provenance disclosure

---

## Team & Contributors
* **[Prasannaraj08](https://github.com/Prasannaraj08)**
* **[24f2004663](https://github.com/24f2004663)**
