"""Generate a crystal-clear 1080p MP4 Demo Video (no voiceover required)
for the Kaya AI Grand Challenge (Track 03: Vertical Agents).

Walks through ONE concrete real-world Data Center 4000A Switchboard procurement
example step-by-step using visual side-by-side cards, then proves it with the live
Gemini 2.5 Flash terminal output and 34/34 test scorecard.
"""

from pathlib import Path

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1088  # Divisible by 16 for clean H.264 macroblocks
FPS = 10

# Inspo Dark-Mode Palette
BG = (10, 15, 29)
CARD = (17, 25, 44)
CARD_ALT = (22, 33, 58)
BORDER = (30, 41, 59)
WHITE = (248, 250, 252)
MUTED = (148, 163, 184)
AMBER = (245, 158, 11)
GREEN = (16, 185, 129)
CYAN = (56, 189, 248)
RED = (239, 68, 68)


def load_font(
    size: int, bold: bool = False, mono: bool = False
) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    if mono:
        candidates = ["C:/Windows/Fonts/consolab.ttf", "C:/Windows/Fonts/consola.ttf"]
    elif bold:
        candidates = ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"]
    else:
        candidates = ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


FONT_H1 = load_font(50, bold=True)
FONT_H2 = load_font(34, bold=True)
FONT_H3 = load_font(28, bold=True)
FONT_BODY = load_font(24)
FONT_CAPTION = load_font(24, bold=True)
FONT_MONO = load_font(20, mono=True)


def base_frame(tag: str, title: str, caption: str) -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, W, 8], fill=AMBER)

    draw.rounded_rectangle([70, 34, 520, 76], radius=8, fill=CARD_ALT, outline=CYAN, width=2)
    draw.text((90, 41), tag.upper(), font=FONT_CAPTION, fill=CYAN)
    draw.text((70, 92), title, font=FONT_H1, fill=WHITE)

    draw.rectangle([0, H - 84, W, H], fill=CARD)
    draw.line([(0, H - 84), (W, H - 84)], fill=BORDER, width=2)
    draw.text((70, H - 56), caption, font=FONT_CAPTION, fill=AMBER)
    return img


def draw_card(
    draw: ImageDraw.ImageDraw,
    x1: int,
    y1: int,
    x2: int,
    y2: int,
    badge: str,
    title: str,
    lines: list[tuple[str, tuple[int, int, int]]],
    accent: tuple[int, int, int],
) -> None:
    draw.rounded_rectangle([x1, y1, x2, y2], radius=16, fill=CARD, outline=BORDER, width=2)
    draw.rectangle([x1 + 12, y1, x2 - 12, y1 + 6], fill=accent)
    draw.text((x1 + 32, y1 + 26), badge.upper(), font=FONT_MONO, fill=accent)
    draw.text((x1 + 32, y1 + 62), title, font=FONT_H2, fill=WHITE)
    draw.line([(x1 + 32, y1 + 114), (x2 - 32, y1 + 114)], fill=BORDER, width=1)

    y = y1 + 138
    for text, color in lines:
        draw.text((x1 + 32, y), text, font=FONT_BODY, fill=color)
        y += 46


def paste_centered_image(
    canvas: Image.Image, img_path: str, top: int, max_w: int, max_h: int
) -> None:
    p = Path(img_path)
    if not p.exists():
        return
    pic = Image.open(p).convert("RGB")
    pic.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
    x = (W - pic.width) // 2
    y = top + (max_h - pic.height) // 2
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        [x - 4, y - 4, x + pic.width + 4, y + pic.height + 4], radius=12, outline=CYAN, width=2
    )
    canvas.paste(pic, (x, y))


def render_terminal_frame(
    tag: str,
    title: str,
    caption: str,
    lines: list[tuple[str, tuple[int, int, int]]],
) -> np.ndarray:
    img = base_frame(tag, title, caption)
    draw = ImageDraw.Draw(img)

    tx1, ty1, tx2, ty2 = 70, 175, W - 70, H - 108
    draw.rounded_rectangle(
        [tx1, ty1, tx2, ty2], radius=14, fill=(13, 19, 33), outline=BORDER, width=2
    )
    draw.ellipse([tx1 + 22, ty1 + 18, tx1 + 36, ty1 + 32], fill=RED)
    draw.ellipse([tx1 + 46, ty1 + 18, tx1 + 60, ty1 + 32], fill=AMBER)
    draw.ellipse([tx1 + 70, ty1 + 18, tx1 + 84, ty1 + 32], fill=GREEN)
    draw.text(
        (tx1 + 110, ty1 + 14),
        "PowerShell — D:\\Dev Hackathon (Live Gemini 2.5 Flash)",
        font=FONT_MONO,
        fill=MUTED,
    )
    draw.line([(tx1, ty1 + 48), (tx2, ty1 + 48)], fill=BORDER, width=1)

    y = ty1 + 64
    line_h = 28
    max_lines = (ty2 - y - 20) // line_h
    for text, color in lines[-max_lines:]:
        draw.text((tx1 + 28, y), text[:132], font=FONT_MONO, fill=color)
        y += line_h
    return np.array(img)


def add_frames(writer, frame: np.ndarray, seconds: float) -> None:
    for _ in range(max(1, int(seconds * FPS))):
        writer.append_data(frame)


def main() -> None:
    out_path = Path("docs/Kaya_Amber_Demo_Video.mp4")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    writer = imageio.get_writer(str(out_path), fps=FPS, codec="libx264", quality=8)

    # ------------------------------------------------------------------
    # SCENE 1: TITLE + HERO MOCKUP (7s)
    # ------------------------------------------------------------------
    s1 = base_frame(
        "KAYA AI GRAND CHALLENGE  |  TRACK 03",
        "Amber Mission-Critical Procurement Suite",
        "Three Specialist Agents via ONE FastMCP Server  |  Team: Prasannaraj08 & 24f2004663",
    )
    paste_centered_image(s1, "assets/amber_procurement_suite_hero.jpg", 180, 1500, 780)
    add_frames(writer, np.array(s1), 7.0)

    # ------------------------------------------------------------------
    # SCENE 2: REAL-WORLD SCENARIO SETUP (9s)
    # ------------------------------------------------------------------
    s2 = base_frame(
        "REAL-WORLD EXAMPLE  |  DATA CENTER ALPHA",
        "Scenario: Buying a 4,000A Main Switchboard Package",
        "In a $100M+ data center build, one missed detail in specs, bids, or schedule halts the site.",
    )
    d2 = ImageDraw.Draw(s2)
    draw_card(
        d2,
        70,
        195,
        620,
        920,
        "STEP 1: CHECK SUBMITTAL",
        "Did the vendor match the spec?",
        [
            ("Project Spec Requires:", WHITE),
            ("  • Outdoor NEMA 3R enclosure", GREEN),
            ("  • 100% Copper busbars", GREEN),
            ("", WHITE),
            ("Supplier Volt-Corp Sent:", WHITE),
            ("  • Indoor NEMA 1 steel", RED),
            ("  • Aluminum busbars", RED),
            ("", WHITE),
            ("Risk: Fails site inspection", AMBER),
            ("months later -> weeks of delay!", AMBER),
        ],
        GREEN,
    )
    draw_card(
        d2,
        685,
        195,
        1235,
        920,
        "STEP 2: LEVEL 3 BIDS",
        "Which quote is truly cheapest?",
        [
            ("Volt-Corp Base: $385,000", AMBER),
            ("  Trap! Note 4 excludes crane", RED),
            ("  rigging (+$35k) & seismic (+$18k)", RED),
            ("  -> True Cost: $438,000", WHITE),
            ("", WHITE),
            ("Summit Power: $395,004", AMBER),
            ("  Trap! Excludes NETA test (+$28k)", RED),
            ("  -> True Cost: $423,004", WHITE),
            ("", WHITE),
            ("Apex Electric: $420,000 (WINNER)", GREEN),
        ],
        CYAN,
    )
    draw_card(
        d2,
        1300,
        195,
        1850,
        920,
        "STEP 3: CHECK DELIVERY",
        "Will it arrive on time?",
        [
            ("Master Schedule Needs It:", WHITE),
            ("  • May 15, 2027 (Critical Path)", CYAN),
            ("", WHITE),
            ("Vendor Purchase Order:", WHITE),
            ("  • May 29, 2027 (-14 days late!)", RED),
            ("", WHITE),
            ("Agent Forecast Range:", WHITE),
            ("  • P10: 10d | P50: 14d | P90: 28d", AMBER),
            ("", WHITE),
            ("Action: Expedite BEFORE PO!", RED),
        ],
        AMBER,
    )
    add_frames(writer, np.array(s2), 11.0)

    # ------------------------------------------------------------------
    # SCENE 3: INFOGRAPHIC ARCHITECTURE (8s)
    # ------------------------------------------------------------------
    s3 = base_frame(
        "HOW OUR SYSTEM SOLVES IT",
        "3 Specialist Agents + Programmatic Zero-Hallucination Gates",
        "Deterministic Python handles all math & dates; LLMs handle extraction; every quote is verified.",
    )
    paste_centered_image(s3, "assets/amber_procurement_infographic.jpg", 180, 1500, 780)
    add_frames(writer, np.array(s3), 8.0)

    # ------------------------------------------------------------------
    # SCENE 4: LIVE GEMINI 2.5 FLASH TERMINAL RUN (REAL CAPTURED OUTPUT)
    # ------------------------------------------------------------------
    demo_blocks: list[tuple[list[tuple[str, tuple[int, int, int]]], str, float]] = [
        (
            [
                ("PS D:\\Dev Hackathon> python run.py demo", WHITE),
                (
                    "============================================================================",
                    CYAN,
                ),
                (" KAYA AI AMBER PROCUREMENT SUITE - FULL 3-AGENT CONDUCTOR LIVE DEMO", WHITE),
                (" Inference Mode: LIVE GEMINI API (gemini-2.5-flash)", GREEN),
                (
                    "============================================================================",
                    CYAN,
                ),
            ],
            "Now running the exact 3-step Data Center Switchboard example LIVE on Gemini 2.5 Flash...",
            4.5,
        ),
        (
            [
                ("", WHITE),
                (
                    "[STAGE 1/3] SPEC COMPLIANCE AGENT -> Audited Volt-Corp Switchboard Submittal",
                    AMBER,
                ),
                ("  Status: NEEDS_HUMAN_REVIEW | Findings: 7", AMBER),
                ("   - [DEVIATES] Enclosure Rating: NEMA 1 indoor vs NEMA 3R outdoor spec", RED),
                (
                    '     Spec Quote: "Enclosure: NEMA 3R weather-resistant outdoor construction"',
                    MUTED,
                ),
                ('     Submittal : "Enclosure Construction: NEMA 1 indoor painted steel"', MUTED),
            ],
            "Stage 1 Result: Spec Compliance catches the NEMA 1 substitution with verbatim quotes from BOTH files.",
            8.0,
        ),
        (
            [
                ("", WHITE),
                (
                    "[STAGE 2/3] BID LEVELING AGENT -> Normalized 3 Competing Bids (Pure Python Math)",
                    CYAN,
                ),
                (
                    "   - [HIDDEN_EXCLUSION] VOLT-CORP: Crane Rigging excluded (Note 4 -> +$35,000 plug)",
                    RED,
                ),
                (
                    "   - [HIDDEN_EXCLUSION] VOLT-CORP: Seismic Bracing excluded (Note 5 -> +$18,000 plug)",
                    RED,
                ),
                (
                    "   - [HIDDEN_EXCLUSION] Summit Power: NETA Testing excluded (Row 6 -> +$28,000 plug)",
                    RED,
                ),
                (
                    "   - [AWARD_RECOMMENDATION] Winner: Apex Electric ($420,000 all-inclusive)",
                    GREEN,
                ),
            ],
            "Stage 2 Result: Bid Leveling catches all hidden exclusions and recommends Apex Electric ($420k).",
            9.0,
        ),
        (
            [
                ("", WHITE),
                ("[STAGE 3/3] DELIVERY RISK AGENT -> Linked POs to Master Schedule", AMBER),
                (
                    "   - #1 [CRITICAL_PATH_DELAY] PO-901 Switchboard: Float -14d | P10=10d P50=14d P90=28d",
                    RED,
                ),
                (
                    "   - #2 [CRITICAL_PATH_DELAY] PO-902 Transformer: Float -4d  | P10=3d  P50=4d  P90=12d",
                    RED,
                ),
                (
                    "   - #3 [ZERO_FLOAT_RISK]     PO-903 Chiller:     Float +5d  | P10=0d  P50=2d  P90=9d",
                    AMBER,
                ),
                (
                    "   - #4 [UNMATCHED_ITEM]      PO-904 Spare Kit:   34% match -> Flagged for human review",
                    AMBER,
                ),
                ("", WHITE),
                ("[CONDUCTOR] CROSS-SPECIALIST DISCREPANCY GATE", RED),
                (
                    "   ! [HIGH] Spec Compliance deviations conflict with clean award progression.",
                    RED,
                ),
                (
                    "   ! [CRITICAL] Delivery Risk detected 2 critical-path delays. Expedite before PO!",
                    RED,
                ),
                (" TOTAL SUITE COST / RUN : $0.001172  |  TOTAL ESCALATION REQUIRED : True", GREEN),
            ],
            "Stage 3 + Conductor: Ranks PO-901 late by 10-28 days and blocks PO release until resolved ($0.001172 total)!",
            10.0,
        ),
    ]

    acc_lines: list[tuple[str, tuple[int, int, int]]] = []
    for block, caption, dur in demo_blocks:
        acc_lines.extend(block)
        add_frames(
            writer,
            render_terminal_frame(
                "LIVE TERMINAL EXECUTION",
                "Real-World Switchboard Example — Live Gemini 2.5 Flash Run",
                caption,
                acc_lines,
            ),
            dur,
        )

    # ------------------------------------------------------------------
    # SCENE 5: BENCHMARK SCORECARD & 34/34 TESTS (9s)
    # ------------------------------------------------------------------
    eval_lines: list[tuple[str, tuple[int, int, int]]] = [
        ("PS D:\\Dev Hackathon> python run.py eval", WHITE),
        ("==========================================================================", CYAN),
        ("Agent              | Cases | Accuracy/F1 | Citations | Traps  | Avg Cost  ", WHITE),
        ("--------------------------------------------------------------------------", BORDER),
        ("spec_compliance    | 2     | 1.00        |   100.0% | 100.0% | $0.000088", GREEN),
        ("bid_leveling       | 2     | 1.00        |   100.0% | 100.0% | $0.000155", GREEN),
        ("delivery_risk      | 1     | 1.00        |   100.0% | 100.0% | $0.000066", GREEN),
        ("==========================================================================", CYAN),
        ("", WHITE),
        ("PS D:\\Dev Hackathon> python run.py test", WHITE),
        ("tests/test_adversarial.py::test_prompt_injection_inside_submittal PASSED", GREEN),
        (
            "tests/test_mcp_and_conductor.py::test_mcp_server_registers_all_three_tools PASSED",
            GREEN,
        ),
        ("============================= 34 passed in 4.99s =============================", GREEN),
    ]
    add_frames(
        writer,
        render_terminal_frame(
            "VERIFIED BENCHMARKS & TESTS",
            "100% Citation Grounding & Adversarial Hardening",
            "All 34 automated tests pass, ruff lint is clean, and every citation is verified programmatically.",
            eval_lines,
        ),
        9.0,
    )

    # ------------------------------------------------------------------
    # SCENE 6: CLOSING CARD (6s)
    # ------------------------------------------------------------------
    s6 = base_frame(
        "READY FOR KAYA AI AMBER",
        "github.com/Prasannaraj08/kaya-amber-subagents",
        "Drop-in mcp-config.json ready for Amber  |  Team: Prasannaraj08 & 24f2004663",
    )
    d6 = ImageDraw.Draw(s6)
    draw_card(
        d6,
        140,
        220,
        W - 140,
        H - 150,
        "TRACK 03: VERTICAL AGENTS SUMMARY",
        "Why Amber Can Rely on This Suite Tomorrow",
        [
            (
                "•  ONE FastMCP Server exposing spec_compliance, bid_leveling, and delivery_risk",
                WHITE,
            ),
            ("•  100% Deterministic Python Math — Zero LLM arithmetic hallucinations", GREEN),
            (
                "•  Programmatic Quote Verification (>=0.88 match) + Calibrated Human Abstention",
                GREEN,
            ),
            ("•  Live Gemini 2.5 Flash Cost: $0.001172 per full 3-agent run", CYAN),
            (
                "•  34/34 Automated Tests Passing | 100% Citation Verification | 100% Trap Detection",
                CYAN,
            ),
        ],
        GREEN,
    )
    add_frames(writer, np.array(s6), 6.0)

    writer.close()
    print(f"Generated clear story-driven demo video: {out_path} ({out_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
