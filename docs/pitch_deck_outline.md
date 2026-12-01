# Pitch Deck Outline (10 Slides) — Kaya AI Grand Challenge

**Track:** Track 03: Vertical Agents (Amber Sub-Agents)  
**Product:** Amber Mission-Critical Procurement Suite (FastMCP)

---

### Slide 1: Title Slide
* **Title:** Amber Mission-Critical Procurement Suite
* **Subtitle:** Zero-Hallucination Vertical Sub-Agents for Construction & Data Center Procurement
* **Visual:** [`assets/amber_procurement_suite_hero.jpg`](../assets/amber_procurement_suite_hero.jpg)

### Slide 2: The Million-Dollar Problem in Data Center Builds
* **3 Fatal Failure Modes:**
  1. Unnoticed substitutions in 200+ page submittals (e.g., NEMA 1 vs NEMA 3R, Aluminum vs Copper).
  2. Hidden exclusions in low subcontractor bids (e.g., *"crane rigging excluded"*).
  3. Disconnected POs & schedules causing sudden zero-float squeezes.
* **Why Chatbots Fail:** Construction teams reject AI that hallucinates math or invents citations.

### Slide 3: Our Solution — 3 Specialists + 1 FastMCP Server
* **Visual:** [`assets/amber_procurement_infographic.jpg`](../assets/amber_procurement_infographic.jpg)
* **Architecture:** One unified `FastMCP` server (`src/mcp_server.py`) exposing `spec_compliance`, `bid_leveling`, and `delivery_risk`, plus `conductor.py` chaining them end-to-end.

### Slide 4: Specialist 1 — `spec_compliance` (Clause Auditor)
* Parses CSI MasterFormat specs into atomic requirements.
* Verifies submittals line-by-line (`complies` / `deviates` / `missing`).
* **Dual-Quote Invariant:** Any deviation without verified verbatim quotes from *both* spec and submittal is auto-downgraded to `needs_human_review`.

### Slide 5: Specialist 2 — `bid_leveling` (Scope & Exclusion Hunter)
* Ingests competing bids (CSV, XLSX, PDF, TXT).
* **Zero LLM Arithmetic:** All base totals, peer-median scope plugs, and leveled prices are computed in deterministic Python.
* Flags non-comparable scope (unit mismatches like Lump Sum vs Linear Feet) instead of guessing.

### Slide 6: Specialist 3 — `delivery_risk` (Float & Delay Forecaster)
* Fuzzy-links Purchase Orders to Master Schedules (`rapidfuzz`).
* Deterministic float math (`required_date - expected_delivery_date`).
* Outputs probabilistic **P10 / P50 / P90 delay ranges** ranked by critical-path impact, and flags unmatched POs.

### Slide 7: Trustworthiness & Anti-Hallucination Guardrails
* Programmatic Quote Verification Engine (normalized whitespace + fuzzy ratio $\ge 0.88$, max 25 words).
* Calibrated Abstention: Any confidence $< 0.60$ forces `needs_human_review: true`.
* Adversarial Defense: Resistant to prompt injection inside PDFs and fabricated citations.

### Slide 8: The Conductor — Cross-Specialist Discrepancy Gate
* Chains `compliance -> leveling -> risk` in a single workflow.
* Catches cross-agent conflicts (e.g., flagging when an awarded vendor's equipment submittal has unresolved spec deviations or critical-path delays).

### Slide 9: Evaluation Benchmarks & Economics
* Present the exact `python run.py eval` scorecard:
  * **100%** Citation Verification Rate
  * **100%** Planted Trap Detection Rate
  * **1.00** Accuracy / F1 on held-out gold traps
  * **< $0.002 / run** using Gemini 2.5 Flash structured output

### Slide 10: Ready for Amber Integration & Roadmap
* Drop-in `mcp-config.json` ready for Kaya AI's Amber orchestrator.
* Open-source, reproducible (`make setup && make test && make demo`), zero confidential data.
