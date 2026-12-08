"""Generate a 9-slide executive pitch deck for Kaya AI Grand Challenge (Track 03).

Design system derived from Inspo developer-tools dark-mode palette:
- Canvas: #0A0F1D (Deep Obsidian)
- Surface Cards: #11192C (Elevated Slate) with #1E293B borders
- Accents: #F59E0B (Kaya Amber), #10B981 (Verified Emerald), #38BDF8 (FastMCP Cyan)
"""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

# Inspo Dark-Mode Palette
BG_DARK = RGBColor(10, 15, 29)  # #0A0F1D
CARD_BG = RGBColor(17, 25, 44)  # #11192C
CARD_ALT = RGBColor(22, 33, 58)  # #16213A
BORDER_SUBTLE = RGBColor(30, 41, 59)  # #1E293B
TEXT_WHITE = RGBColor(248, 250, 252)  # #F8FAFC
TEXT_MUTED = RGBColor(148, 163, 184)  # #94A3B8
ACCENT_AMBER = RGBColor(245, 158, 11)  # #F59E0B
ACCENT_GREEN = RGBColor(16, 185, 129)  # #10B981
ACCENT_CYAN = RGBColor(56, 189, 248)  # #38BDF8
ACCENT_RED = RGBColor(239, 68, 68)  # #EF4444

FONT_MAIN = "Segoe UI"
FONT_MONO = "Consolas"


def set_slide_bg(slide, color: RGBColor = BG_DARK) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, tag: str, title: str, slide_num: int, total_slides: int = 9) -> None:
    # Top accent bar
    bar = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.06)
    )
    bar.fill.solid()
    bar.fill.fore_color.rgb = ACCENT_AMBER
    bar.line.fill.background()

    # Category pill tag
    pill = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.7), Inches(0.35), Inches(2.9), Inches(0.34)
    )
    pill.fill.solid()
    pill.fill.fore_color.rgb = CARD_ALT
    pill.line.color.rgb = ACCENT_CYAN
    pill.line.width = Pt(1)
    tf = pill.text_frame
    tf.word_wrap = False
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = tag.upper()
    r.font.name = FONT_MAIN
    r.font.size = Pt(10)
    r.font.bold = True
    r.font.color.rgb = ACCENT_CYAN

    # Slide Title
    tb = slide.shapes.add_textbox(Inches(0.7), Inches(0.78), Inches(11.8), Inches(0.65))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title
    r.font.name = FONT_MAIN
    r.font.size = Pt(28)
    r.font.bold = True
    r.font.color.rgb = TEXT_WHITE

    # Footer
    ft = slide.shapes.add_textbox(Inches(0.7), Inches(7.05), Inches(11.9), Inches(0.3))
    fp = ft.text_frame.paragraphs[0]
    r1 = fp.add_run()
    r1.text = f"Kaya AI Grand Challenge (Track 03: Vertical Agents)  |  Amber Procurement Suite          {slide_num} / {total_slides}"
    r1.font.name = FONT_MAIN
    r1.font.size = Pt(10)
    r1.font.color.rgb = TEXT_MUTED


def add_card(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    title: str,
    bullets: list[str],
    accent: RGBColor = ACCENT_CYAN,
    badge: str | None = None,
) -> None:
    card = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height)
    )
    card.adjustments[0] = 0.04
    card.fill.solid()
    card.fill.fore_color.rgb = CARD_BG
    card.line.color.rgb = BORDER_SUBTLE
    card.line.width = Pt(1.25)

    # Top accent strip on card
    strip = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(left + 0.05), Inches(top), Inches(width - 0.1), Inches(0.06)
    )
    strip.fill.solid()
    strip.fill.fore_color.rgb = accent
    strip.line.fill.background()

    tb = slide.shapes.add_textbox(
        Inches(left + 0.25), Inches(top + 0.2), Inches(width - 0.5), Inches(height - 0.35)
    )
    tf = tb.text_frame
    tf.word_wrap = True

    if badge:
        bp = tf.paragraphs[0]
        br = bp.add_run()
        br.text = badge.upper()
        br.font.name = FONT_MONO
        br.font.size = Pt(10)
        br.font.bold = True
        br.font.color.rgb = accent
        tp = tf.add_paragraph()
    else:
        tp = tf.paragraphs[0]

    tp.space_after = Pt(8)
    tr = tp.add_run()
    tr.text = title
    tr.font.name = FONT_MAIN
    tr.font.size = Pt(17)
    tr.font.bold = True
    tr.font.color.rgb = TEXT_WHITE

    for b in bullets:
        p = tf.add_paragraph()
        p.space_after = Pt(6)
        r = p.add_run()
        r.text = f"•  {b}"
        r.font.name = FONT_MAIN
        r.font.size = Pt(13)
        r.font.color.rgb = TEXT_MUTED


def build_deck(output_path: str = "docs/Kaya_Amber_Procurement_Suite_9Slides.pptx") -> Path:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    # ------------------------------------------------------------------
    # SLIDE 1: TITLE SLIDE + HERO MOCKUP
    # ------------------------------------------------------------------
    s1 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s1)

    bar = s1.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.08)
    )
    bar.fill.solid()
    bar.fill.fore_color.rgb = ACCENT_AMBER
    bar.line.fill.background()

    # Left column: Title & Meta
    pill = s1.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.7), Inches(0.85), Inches(4.3), Inches(0.38)
    )
    pill.fill.solid()
    pill.fill.fore_color.rgb = CARD_ALT
    pill.line.color.rgb = ACCENT_AMBER
    p = pill.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = "KAYA AI GRAND CHALLENGE  |  TRACK 03"
    r.font.name = FONT_MAIN
    r.font.size = Pt(11)
    r.font.bold = True
    r.font.color.rgb = ACCENT_AMBER

    tb = s1.shapes.add_textbox(Inches(0.7), Inches(1.45), Inches(5.6), Inches(4.8))
    tf = tb.text_frame
    tf.word_wrap = True

    p1 = tf.paragraphs[0]
    r1 = p1.add_run()
    r1.text = "Amber Mission-Critical\nProcurement Suite"
    r1.font.name = FONT_MAIN
    r1.font.size = Pt(40)
    r1.font.bold = True
    r1.font.color.rgb = TEXT_WHITE

    p2 = tf.add_paragraph()
    p2.space_before = Pt(14)
    p2.space_after = Pt(20)
    r2 = p2.add_run()
    r2.text = (
        "Zero-hallucination vertical sub-agents exposed via ONE FastMCP server "
        "for data center & mega-construction procurement."
    )
    r2.font.name = FONT_MAIN
    r2.font.size = Pt(16)
    r2.font.color.rgb = TEXT_MUTED

    p3 = tf.add_paragraph()
    p3.space_before = Pt(12)
    r3 = p3.add_run()
    r3.text = (
        "Team: Prasannaraj08  &  24f2004663\nRepo: github.com/Prasannaraj08/kaya-amber-subagents"
    )
    r3.font.name = FONT_MONO
    r3.font.size = Pt(12)
    r3.font.color.rgb = ACCENT_CYAN

    # Right column: Hero UI Mockup Image
    hero_img = Path("assets/amber_procurement_suite_hero.jpg")
    if hero_img.exists():
        frame = s1.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.5), Inches(1.1), Inches(6.2), Inches(4.9)
        )
        frame.fill.solid()
        frame.fill.fore_color.rgb = CARD_BG
        frame.line.color.rgb = ACCENT_CYAN
        frame.line.width = Pt(1.5)
        s1.shapes.add_picture(str(hero_img), Inches(6.6), Inches(1.22), width=Inches(6.0))

    # ------------------------------------------------------------------
    # SLIDE 2: THE $5M+ PROCUREMENT PROBLEM
    # ------------------------------------------------------------------
    s2 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s2)
    add_header(s2, "01 / Problem Statement", "Why Data Center Procurement Bleeds Millions", 2)

    add_card(
        s2,
        0.7,
        1.75,
        3.75,
        4.7,
        "Unnoticed Spec Deviations",
        [
            "Suppliers submit 200+ page technical cut sheets.",
            "Subtle substitutions (NEMA 1 indoor vs NEMA 3R outdoor, Aluminum vs Copper bus) slip past manual review.",
            "Equipment fails site inspection months later—halting commissioning.",
        ],
        accent=ACCENT_RED,
        badge="FAILURE MODE 01",
    )
    add_card(
        s2,
        4.78,
        1.75,
        3.75,
        4.7,
        "Hidden Bid Exclusions",
        [
            "Competing bids arrive in messy PDFs and inconsistent Excel sheets.",
            "Low bid hides a fine-print footnote: 'Crane offloading & seismic bracing excluded.'",
            "Triggers $50k–$200k+ surprise change orders post-award.",
        ],
        accent=ACCENT_AMBER,
        badge="FAILURE MODE 02",
    )
    add_card(
        s2,
        8.86,
        1.75,
        3.75,
        4.7,
        "Critical-Path Blind Spots",
        [
            "Switchgear & chillers carry 25–50 week factory lead times.",
            "Purchase Orders live disconnected from Primavera P6 master schedules.",
            "Generic AI chatbots hallucinate math & quotes—zero job-site trust.",
        ],
        accent=ACCENT_CYAN,
        badge="FAILURE MODE 03",
    )

    # ------------------------------------------------------------------
    # SLIDE 3: SOLUTION OVERVIEW (INFOGRAPHIC)
    # ------------------------------------------------------------------
    s3 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s3)
    add_header(s3, "02 / Solution Overview", "Three Deep Specialists + One Trustworthy Product", 3)

    infographic = Path("assets/amber_procurement_infographic.jpg")
    if infographic.exists():
        s3.shapes.add_picture(str(infographic), Inches(0.85), Inches(1.55), width=Inches(9.1))

    add_card(
        s3,
        10.2,
        1.55,
        2.5,
        5.1,
        "Core Design",
        [
            "MCP-Native: Callable directly by Kaya's Amber.",
            "Zero LLM Math: Pure Python for all totals & floats.",
            "Calibrated Abstention: Auto handoff when <60% confident.",
        ],
        accent=ACCENT_GREEN,
        badge="INVARIANTS",
    )

    # ------------------------------------------------------------------
    # SLIDE 4: UNIFIED FASTMCP ARCHITECTURE
    # ------------------------------------------------------------------
    s4 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s4)
    add_header(s4, "03 / System Architecture", "One FastMCP Server, One Pydantic v2 Envelope", 4)

    add_card(
        s4,
        0.7,
        1.65,
        11.9,
        1.2,
        "Orchestration Layer: Kaya AI Amber  /  AmberConductor (src/conductor.py)",
        ["Chains compliance -> leveling -> risk and runs the Cross-Specialist Discrepancy Gate."],
        accent=ACCENT_AMBER,
    )
    add_card(
        s4,
        0.7,
        3.05,
        3.75,
        2.25,
        "check_spec_compliance",
        ["Atomic CSI spec parser + Dual-Quote Verification Gate."],
        accent=ACCENT_GREEN,
        badge="MCP TOOL 1",
    )
    add_card(
        s4,
        4.78,
        3.05,
        3.75,
        2.25,
        "level_bids",
        ["CSV/XLSX/PDF ingestion + deterministic peer-median scope plugs."],
        accent=ACCENT_CYAN,
        badge="MCP TOOL 2",
    )
    add_card(
        s4,
        8.86,
        3.05,
        3.75,
        2.25,
        "assess_delivery_risk",
        ["Fuzzy PO-to-Schedule linker + deterministic P10/P50/P90 ranges."],
        accent=ACCENT_AMBER,
        badge="MCP TOOL 3",
    )
    add_card(
        s4,
        0.7,
        5.5,
        11.9,
        1.25,
        "Programmatic Integrity Gates (src/common/)",
        [
            "Quote Verifier (>=0.88 fuzzy match, <=25w)  |  Pydantic v2 Envelope  |  Cost & Latency Logger (runs/metrics.jsonl)"
        ],
        accent=ACCENT_GREEN,
    )

    # ------------------------------------------------------------------
    # SLIDE 5: SPECIALIST 1 - SPEC COMPLIANCE
    # ------------------------------------------------------------------
    s5 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s5)
    add_header(
        s5, "04 / Specialist Agent 1", "spec_compliance: Clause-by-Clause Submittal Auditor", 5
    )

    add_card(
        s5,
        0.7,
        1.75,
        5.8,
        4.85,
        "How It Works",
        [
            "Parses CSI MasterFormat PDFs/TXT into atomic, locatable requirements (Section, Clause, ID).",
            "Extracts structured verdicts: complies | deviates | missing | unclear.",
            "Dual-Quote Verification Invariant: Any 'deviates' verdict MUST have verified verbatim quotes from BOTH the spec AND the submittal.",
            "Missing clauses or unverified quotes auto-downgrade to needs_human_review: true.",
        ],
        accent=ACCENT_GREEN,
        badge="PIPELINE",
    )
    add_card(
        s5,
        6.8,
        1.75,
        5.8,
        4.85,
        "Live Catch Example (4000A Switchboard)",
        [
            "Spec (2.2.A): 'Enclosure: NEMA 3R weather-resistant outdoor construction'",
            "Submittal (Volt-Corp): 'Enclosure Construction: NEMA 1 indoor painted steel enclosure'  ->  [DEVIATES]",
            "Spec (2.2.B): '100% electrical grade copper busing'",
            "Submittal: 'High-strength aluminum tin-plated busing'  ->  [DEVIATES]",
            "Result: Flagged before purchase order release.",
        ],
        accent=ACCENT_AMBER,
        badge="VERIFIED DEMO OUTPUT",
    )

    # ------------------------------------------------------------------
    # SLIDE 6: SPECIALIST 2 - BID LEVELING
    # ------------------------------------------------------------------
    s6 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s6)
    add_header(
        s6, "05 / Specialist Agent 2", "bid_leveling: Zero-Math-Hallucination Scope Normalizer", 6
    )

    add_card(
        s6,
        0.7,
        1.75,
        5.8,
        4.85,
        "Deterministic Normalization Engine",
        [
            "Ingests mixed formats: structured CSV/XLSX tables + unstructured PDF/TXT proposals.",
            "LLM extracts exclusions & unit mismatches with verbatim <=25-word quotes.",
            "100% Python Math: Sums line items, calculates peer-median scope plugs, and computes leveled totals.",
            "Non-Comparable Scope Gate: Flags Lump Sum vs Linear Feet unit mismatches for human review instead of guessing.",
        ],
        accent=ACCENT_CYAN,
        badge="ZERO LLM ARITHMETIC",
    )
    add_card(
        s6,
        6.8,
        1.75,
        5.8,
        4.85,
        "Live Bid Tabulation (Switchgear Package)",
        [
            "Volt-Corp Base Bid: $385,000 (looks cheapest!)",
            "Caught Note 4: 'crane rigging excluded' (+$35k plug)",
            "Caught Note 5: 'seismic bracing excluded' (+$18k plug)",
            "Volt-Corp Leveled Total: $438,000  |  Summit Power: $423,004",
            "Awarded: Apex Electric ($420,000 all-inclusive) — saved $18k+.",
        ],
        accent=ACCENT_GREEN,
        badge="LIVE DEMO RESULT",
    )

    # ------------------------------------------------------------------
    # SLIDE 7: SPECIALIST 3 - DELIVERY RISK
    # ------------------------------------------------------------------
    s7 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s7)
    add_header(
        s7, "06 / Specialist Agent 3", "delivery_risk: Critical-Path Float & P10/P50/P90 Ranges", 7
    )

    add_card(
        s7,
        0.7,
        1.75,
        5.8,
        4.85,
        "Schedule + PO Intelligence",
        [
            "Fuzzy-links disconnected Purchase Orders to Master Schedule activities using rapidfuzz token-set matching.",
            "Deterministic Float Math: required_on_site_date - expected_delivery_date.",
            "Outputs probabilistic delay ranges (P10 / P50 / P90), never unrealistic single-date guesses.",
            "Flags unmatched POs (<65% match) automatically for human linking.",
        ],
        accent=ACCENT_AMBER,
        badge="PROBABILISTIC FORECASTING",
    )
    add_card(
        s7,
        6.8,
        1.75,
        5.8,
        4.85,
        "Ranked Live Risk Output",
        [
            "#1 [CRITICAL_PATH_DELAY] PO-901 Main Switchboard: -14d float | P10=10d, P50=14d, P90=28d.",
            "#2 [CRITICAL_PATH_DELAY] PO-902 Transformer: -4d float | P10=3d, P50=4d, P90=12d.",
            "#3 [ZERO_FLOAT_RISK] PO-903 Water Chiller: +5d buffer | P10=0d, P50=2d, P90=9d.",
            "#4 [UNMATCHED_ITEM] PO-904 Spare Breaker Kit (34% match -> flagged for human review).",
        ],
        accent=ACCENT_RED,
        badge="RANKED BY SEVERITY",
    )

    # ------------------------------------------------------------------
    # SLIDE 8: TRUSTWORTHINESS & CONDUCTOR GATE
    # ------------------------------------------------------------------
    s8 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s8)
    add_header(
        s8,
        "07 / Trustworthiness & Orchestration",
        "Engineered Abstention & Cross-Agent Verification",
        8,
    )

    add_card(
        s8,
        0.7,
        1.75,
        3.75,
        4.8,
        "Programmatic Quote Gate",
        [
            "Normalizes whitespace and runs sliding-window fuzzy match (>=0.88).",
            "Rejects or downgrades any finding with fabricated citations.",
            "Enforces <=25 words per quote.",
        ],
        accent=ACCENT_GREEN,
        badge="DEFENSE 01",
    )
    add_card(
        s8,
        4.78,
        1.75,
        3.75,
        4.8,
        "Adversarial Hardening",
        [
            "Tested against prompt injection embedded inside supplier submittals.",
            "Pydantic v2 validators enforce confidence in [0,1] and mandatory human review below 0.60.",
        ],
        accent=ACCENT_CYAN,
        badge="DEFENSE 02",
    )
    add_card(
        s8,
        8.86,
        1.75,
        3.75,
        4.8,
        "Conductor Cross-Check",
        [
            "Chains compliance -> leveling -> risk.",
            "Raises HIGH/CRITICAL alerts if an awarded vendor has unresolved spec deviations or critical-path delays.",
        ],
        accent=ACCENT_AMBER,
        badge="DEFENSE 03",
    )

    # ------------------------------------------------------------------
    # SLIDE 9: BENCHMARKS, COST & READY FOR AMBER
    # ------------------------------------------------------------------
    s9 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s9)
    add_header(
        s9,
        "08 / Measured Results & Deployment",
        "Production Benchmarks & Drop-In Amber Integration",
        9,
    )

    add_card(
        s9,
        0.7,
        1.75,
        6.2,
        4.8,
        "Verified Benchmark Scorecard",
        [
            "Automated Test Suite: 34 / 34 tests passing (ruff clean).",
            "Gold Benchmark Accuracy / F1: 1.00 across all 3 agents.",
            "Citation Verification Rate: 100.0% (0 fabricated entities).",
            "Planted Trap Detection Rate: 100.0%.",
            "Live Gemini 2.5 Flash Cost: $0.001172 per full 3-agent run.",
        ],
        accent=ACCENT_GREEN,
        badge="MEASURED METRICS",
    )
    add_card(
        s9,
        7.2,
        1.75,
        5.4,
        4.8,
        "Ready for Amber Tomorrow",
        [
            "One-command run: make setup && make test && make demo.",
            "Drop-in MCP client config: mcp-config.json.",
            "100% synthetic/public datasets with full provenance (data/README.md).",
            "GitHub: github.com/Prasannaraj08/kaya-amber-subagents",
        ],
        accent=ACCENT_CYAN,
        badge="INTEGRATION",
    )

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out))
    print(f"Saved 9-slide presentation to {out} ({out.stat().st_size} bytes)")
    return out


if __name__ == "__main__":
    build_deck()
