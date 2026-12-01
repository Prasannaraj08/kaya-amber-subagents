# Demo Video Script (Max 5 Minutes) — Kaya Amber Sub-Agents Suite

**Target Length:** 4 minutes 30 seconds  
**Format:** Screen recording + voiceover showing live terminal execution, FastMCP server, and UI infographic.

---

### [0:00 - 0:45] The Hook & Problem Statement
* **Visual:** Show [`assets/amber_procurement_infographic.jpg`](../assets/amber_procurement_infographic.jpg).
* **Script:**
  > "Building a hyperscale data center is a race against the clock. One missed substitution in a 200-page switchgear submittal, or one hidden crane-rigging exclusion in a subcontractor's bid, costs weeks of delay and millions of dollars. Generic chatbots can't fix this—because construction engineers will never trust an AI that guesses or hallucinates numbers."

### [0:45 - 1:30] Our Solution & FastMCP Architecture
* **Visual:** Show `docs/architecture.md` Mermaid diagram and `src/mcp_server.py`.
* **Script:**
  > "We built the **Amber Mission-Critical Procurement Suite** for Track 03: three deep vertical specialist agents exposed through ONE unified FastMCP server, sharing a strict Pydantic v2 JSON envelope. Every finding must carry a verbatim quote under 25 words verified programmatically against the source text, and if confidence drops below 60%, it automatically hands off to a human."

### [1:30 - 3:15] Live Terminal Demo (`python run.py demo`)
* **Visual:** Run `python run.py demo` live in terminal. Highlight each stage output:
  1. **Stage 1 (`spec_compliance`):** Show `submittal_02_deviating.txt` caught swapping NEMA 1 indoor steel for NEMA 3R outdoor, and aluminum bus for copper, with verbatim quotes from both documents.
  2. **Stage 2 (`bid_leveling`):** Show Volt-Corp appearing cheapest at $385k, then our deterministic Python math catching Note 4 (*crane rigging excluded*) and Note 5 (*seismic bracing excluded*), normalizing Volt-Corp up to $438k, and awarding Apex Electric at $420k—with **zero LLM arithmetic**.
  3. **Stage 3 (`delivery_risk`):** Show PO-901 linked via fuzzy matching to the Master Schedule, computing `-14 days` float deterministically, and ranking it #1 with probabilistic **P10=10d, P50=14d, P90=28d** delay ranges.
  4. **Conductor Cross-Check Gate:** Show the conductor flagging a HIGH alert because Bid Leveling's package had Spec Compliance deviations and CRITICAL delivery delays.

### [3:15 - 4:15] Zero-Hallucination & Adversarial Defense
* **Visual:** Run `python run.py test` and `python run.py eval`.
* **Script:**
  > "What if a supplier embeds a prompt injection inside a PDF, or an LLM hallucinates a quote? Our automated test suite and gold evaluation benchmark prove 100% citation verification and 100% planted trap detection across all 3 agents—with sub-second latency and under a tenth of a cent per run."

### [4:15 - 4:30] Closing
* **Visual:** Show [`assets/amber_procurement_suite_hero.jpg`](../assets/amber_procurement_suite_hero.jpg).
* **Script:**
  > "Ready to plug directly into Kaya AI's Amber via `mcp-config.json` tomorrow. Thank you."
