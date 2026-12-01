# Architectural & Engineering Decisions

## DEC-001: Cross-Platform Execution Harness (Makefile & run.py)
* **Context:** The workspace specification calls for a `Makefile` with targets `setup`, `test`, `demo`, and `eval`. On native Windows developer workstations, GNU `make` is frequently not installed by default.
* **Decision:** We maintain the official `Makefile` for Linux/macOS/CI and add a zero-dependency `run.py` script (`python run.py [setup|test|demo|eval]`) delegating to `uv`. Both invoke identical commands under the hood.

## DEC-002: Dual-Layer Quote Verification & Entailment
* **Context:** In construction procurement, string matching guarantees quote existence but does not guarantee the quote supports the finding (e.g. attaching a real quote to a false "complies" finding).
* **Decision:** `src/common/quote_verify.py` provides:
  1. Programmatic fuzzy string verification (normalized whitespace, character-level Levenshtein ratio >= 0.92, maximum length <= 25 words).
  2. Structured semantic entailment validation gate to ensure the quoted evidence mathematically/logically supports the assigned label.

## DEC-003: Abstention-First Calibration
* **Context:** Judging rubric heavily penalizes hallucinations. The rules state: *"An agent that explicitly replies 'Not sure, hand off to human' scores higher than one that delivers a confident hallucination."*
* **Decision:** Findings with confidence < 0.6 or with conflicting source extractions set `needs_human_review: true` and status `needs_human_review`.
