"""Generate a 1080p MP4 Demo Video (under 5 minutes, no voiceover required)
for the Kaya AI Grand Challenge (Track 03: Vertical Agents).

Renders:
1. Title & Hero UI Mockup
2. Problem -> Solution -> Users Infographic
3. Live Terminal Walkthrough: python run.py demo (Real Gemini 2.5 Flash output)
4. Live Terminal Walkthrough: python run.py eval & python run.py test
5. Closing Summary & GitHub / FastMCP Integration Card
"""

from pathlib import Path

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
FPS = 10  # Crisp terminal & slide pacing, fast encoding

# Inspo Dark-Mode Palette
BG = (10, 15, 29)
CARD = (17, 25, 44)
BORDER = (30, 41, 59)
WHITE = (248, 250, 252)
MUTED = (148, 163, 184)
AMBER = (245, 158, 11)
GREEN = (16, 185, 129)
CYAN = (56, 189, 248)
RED = (239, 68, 68)


def load_font(size: int, mono: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        ["C:/Windows/Fonts/consolab.ttf", "C:/Windows/Fonts/consola.ttf"]
        if mono
        else [
            "C:/Windows/Fonts/segoeuib.ttf",
            "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/arial.ttf",
        ]
    )
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


FONT_H1 = load_font(54)
FONT_H2 = load_font(36)
FONT_BODY = load_font(26)
FONT_CAPTION = load_font(24)
FONT_MONO = load_font(22, mono=True)
FONT_MONO_SM = load_font(20, mono=True)


def base_frame(header_tag: str, header_title: str, caption: str) -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    # Top accent bar
    draw.rectangle([0, 0, W, 8], fill=AMBER)

    # Tag pill
    draw.rounded_rectangle([70, 36, 460, 78], radius=8, fill=CARD, outline=CYAN, width=2)
    draw.text((90, 44), header_tag.upper(), font=FONT_CAPTION, fill=CYAN)

    # Title
    draw.text((70, 95), header_title, font=FONT_H1, fill=WHITE)

    # Bottom caption bar (replaces voiceover)
    draw.rectangle([0, H - 84, W, H], fill=CARD)
    draw.line([(0, H - 84), (W, H - 84)], fill=BORDER, width=2)
    draw.text((70, H - 56), caption, font=FONT_CAPTION, fill=AMBER)
    return img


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
    header_tag: str,
    header_title: str,
    caption: str,
    lines: list[tuple[str, tuple[int, int, int]]],
) -> np.ndarray:
    img = base_frame(header_tag, header_title, caption)
    draw = ImageDraw.Draw(img)

    # Terminal window
    tx1, ty1, tx2, ty2 = 70, 175, W - 70, H - 108
    draw.rounded_rectangle(
        [tx1, ty1, tx2, ty2], radius=14, fill=(13, 19, 33), outline=BORDER, width=2
    )

    # Window dots
    draw.ellipse([tx1 + 22, ty1 + 18, tx1 + 36, ty1 + 32], fill=RED)
    draw.ellipse([tx1 + 46, ty1 + 18, tx1 + 60, ty1 + 32], fill=AMBER)
    draw.ellipse([tx1 + 70, ty1 + 18, tx1 + 84, ty1 + 32], fill=GREEN)
    draw.text(
        (tx1 + 110, ty1 + 14),
        "PowerShell — D:\\Dev Hackathon (uv / Python 3.14)",
        font=FONT_MONO_SM,
        fill=MUTED,
    )
    draw.line([(tx1, ty1 + 48), (tx2, ty1 + 48)], fill=BORDER, width=1)

    y = ty1 + 64
    line_h = 28
    max_lines = (ty2 - y - 20) // line_h
    visible = lines[-max_lines:]

    for text, color in visible:
        draw.text((tx1 + 28, y), text[:130], font=FONT_MONO_SM, fill=color)
        y += line_h

    return np.array(img)


def add_frames(writer, frame: np.ndarray, seconds: float) -> None:
    count = max(1, int(seconds * FPS))
    for _ in range(count):
        writer.append_data(frame)


def main() -> None:
    out_path = Path("docs/Kaya_Amber_Demo_Video.mp4")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    writer = imageio.get_writer(str(out_path), fps=FPS, codec="libx264", quality=8)

    # ------------------------------------------------------------------
    # SCENE 1: TITLE & HERO MOCKUP (8s)
    # ------------------------------------------------------------------
    s1 = base_frame(
        "KAYA AI GRAND CHALLENGE  |  TRACK 03",
        "Amber Mission-Critical Procurement Suite",
        "3 Vertical Specialist Agents via ONE FastMCP Server  |  Team: Prasannaraj08 & 24f2004663",
    )
    paste_centered_image(s1, "assets/amber_procurement_suite_hero.jpg", 180, 1500, 780)
    add_frames(writer, np.array(s1), 8.0)

    # ------------------------------------------------------------------
    # SCENE 2: PROBLEM & ARCHITECTURE INFOGRAPHIC (10s)
    # ------------------------------------------------------------------
    s2 = base_frame(
        "01 / PROBLEM & SOLUTION",
        "Eliminating Million-Dollar Construction Procurement Errors",
        "Solves: Hidden Spec Deviations, Surprise Bid Exclusions, and Critical-Path Schedule Delays.",
    )
    paste_centered_image(s2, "assets/amber_procurement_infographic.jpg", 180, 1500, 780)
    add_frames(writer, np.array(s2), 10.0)

    # ------------------------------------------------------------------
    # SCENE 3: LIVE 3-AGENT CONDUCTOR DEMO (REAL GEMINI 2.5 FLASH OUTPUT)
    # ------------------------------------------------------------------
    demo_blocks: list[tuple[list[tuple[str, tuple[int, int, int]]], str, float]] = [
        (
            [
                ("PS D:\\Dev Hackathon> python run.py demo", WHITE),
                ("[RUN] uv run python src/conductor.py", MUTED),
                (
                    "============================================================================",
                    CYAN,
                ),
                (" KAYA AI AMBER PROCUREMENT SUITE - FULL 3-AGENT CONDUCTOR LIVE DEMO", WHITE),
                (
                    "============================================================================",
                    CYAN,
                ),
                (" Inference Mode: LIVE GEMINI API (gemini-2.5-flash)", GREEN),
            ],
            "Step 1: Launching AmberConductor live against Gemini 2.5 Flash structured JSON mode...",
            5.0,
        ),
        (
            [
                ("", WHITE),
                ("[STAGE 1/3] SPEC COMPLIANCE AGENT", AMBER),
                ("  Status: NEEDS_HUMAN_REVIEW | Findings: 7", AMBER),
                ("   - [COMPLIES] System Voltage: COMPLIES (100% confidence)", GREEN),
                (
                    '     Source (spec_01_switchboard.txt): "System Voltage: 480Y/277 Volts, 3-phase, 4-wire, 60 Hertz."',
                    MUTED,
                ),
                (
                    '     Source (submittal_02_deviating.txt): "Nominal Voltage: 480Y/277V, 3-phase, 4-wire."',
                    MUTED,
                ),
                ("   - [DEVIATES] Enclosure Rating: DEVIATES (96% confidence)", RED),
                (
                    '     Source (spec_01_switchboard.txt): "Enclosure: NEMA 3R weather-resistant outdoor construction"',
                    MUTED,
                ),
                (
                    '     Source (submittal_02_deviating.txt): "Enclosure Construction: NEMA 1 indoor painted steel"',
                    MUTED,
                ),
            ],
            "Stage 1 (spec_compliance): Dual-Quote Verification catches NEMA 1 indoor vs NEMA 3R outdoor swap.",
            9.0,
        ),
        (
            [
                ("", WHITE),
                ("[STAGE 2/3] BID LEVELING AGENT (100% Deterministic Math)", CYAN),
                ("  Status: OK | Findings: 4", GREEN),
                (
                    "   - [HIDDEN_EXCLUSION] VOLT-CORP ELECTRICAL CONTRACTORS - Crane Rigging: HIDDEN EXCLUSION",
                    RED,
                ),
                (
                    "     Rationale: Offloading and crane rigging to pad explicitly excluded in Note 4 (+$35k plug).",
                    MUTED,
                ),
                (
                    "   - [HIDDEN_EXCLUSION] VOLT-CORP ELECTRICAL CONTRACTORS - Seismic Bracing: HIDDEN EXCLUSION",
                    RED,
                ),
                (
                    "     Rationale: Seismic bracing and anchorage hardware explicitly excluded in Note 5 (+$18k plug).",
                    MUTED,
                ),
                (
                    "   - [HIDDEN_EXCLUSION] Summit Power - NETA Acceptance Testing: HIDDEN EXCLUSION",
                    RED,
                ),
                (
                    "     Rationale: Summit Power excluded mandatory NETA third-party testing (+$28k plug).",
                    MUTED,
                ),
                (
                    "   - [AWARD_RECOMMENDATION] Award Recommendation: Apex Electric ($420,000 leveled)",
                    GREEN,
                ),
                (
                    "     Rationale: Lowest leveled cost $420,000 (Base: $420,000, Scope Plugs: +$0).",
                    WHITE,
                ),
            ],
            "Stage 2 (bid_leveling): Deterministic Python math normalizes $385k Volt-Corp -> $438k, awarding Apex ($420k).",
            10.0,
        ),
        (
            [
                ("", WHITE),
                (
                    "[STAGE 3/3] DELIVERY RISK AGENT (Ranked Critical-Path Float + P10/P50/P90)",
                    AMBER,
                ),
                ("  Status: NEEDS_HUMAN_REVIEW | Needs Human Review: True", AMBER),
                (
                    "   - [CRITICAL_PATH_DELAY] PO-901 (4000A 480V Main Switchboard): P10=10d P50=14d P90=28d",
                    RED,
                ),
                (
                    "     Detail: Float: -14d | Driver: Submittal revision delayed busbar fabrication by 2 weeks.",
                    MUTED,
                ),
                (
                    "   - [CRITICAL_PATH_DELAY] PO-902 (2500 kVA Transformer): P10=3d P50=4d P90=12d",
                    RED,
                ),
                (
                    "     Detail: Float: -4d | Driver: FAT delayed due to utility scheduling backlog.",
                    MUTED,
                ),
                (
                    "   - [ZERO_FLOAT_RISK] PO-903 (500-Ton Water Chiller): P10=0d P50=2d P90=9d",
                    AMBER,
                ),
                (
                    "   - [UNMATCHED_ITEM] PO-904 (Unmatched Spare Breaker Kit): UNMATCHED TO MASTER SCHEDULE",
                    AMBER,
                ),
                (
                    "     Detail: Failed fuzzy schedule linking (34% < 65%). Flagged for human review.",
                    MUTED,
                ),
            ],
            "Stage 3 (delivery_risk): Fuzzy-links POs to Master Schedule, outputting P10/P50/P90 delay ranges.",
            10.0,
        ),
        (
            [
                ("", WHITE),
                ("[CONDUCTOR] CROSS-SPECIALIST DISCREPANCY GATE", RED),
                (
                    "   ! [HIGH] (Apex Electric): Spec Compliance flagged 4 deviation(s)/omission(s) in submittal.",
                    RED,
                ),
                (
                    "   ! [CRITICAL] (Apex Electric): Delivery Risk identified 2 critical-path schedule delay(s).",
                    RED,
                ),
                (
                    "----------------------------------------------------------------------------",
                    BORDER,
                ),
                (" TOTAL ESCALATION REQUIRED : True", AMBER),
                (" TOTAL SUITE COST / RUN    : $0.001172  (< 0.12 cents for all 3 agents!)", GREEN),
                (" TOTAL SUITE LATENCY       : 60.9009s", CYAN),
                (
                    "============================================================================",
                    CYAN,
                ),
            ],
            "Conductor Cross-Check Gate catches inter-agent conflicts before PO release — at $0.001172 total cost!",
            9.0,
        ),
    ]

    acc_lines: list[tuple[str, tuple[int, int, int]]] = []
    for block, caption, dur in demo_blocks:
        acc_lines.extend(block)
        frame = render_terminal_frame(
            "02 / LIVE END-TO-END DEMO",
            "Live 3-Agent Conductor Run (Gemini 2.5 Flash)",
            caption,
            acc_lines,
        )
        add_frames(writer, frame, dur)

    # ------------------------------------------------------------------
    # SCENE 4: GOLD BENCHMARK EVAL & 34/34 TESTS (16s)
    # ------------------------------------------------------------------
    eval_lines: list[tuple[str, tuple[int, int, int]]] = [
        ("PS D:\\Dev Hackathon> python run.py eval", WHITE),
        ("Loaded 5 total gold evaluation cases.", MUTED),
        ("==========================================================================", CYAN),
        (" KAYA AMBER SUB-AGENTS - GOLD BENCHMARK EVALUATION SCORECARD", WHITE),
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
        ("tests/test_adversarial.py::test_contradictory_bid_unverified_quote PASSED", GREEN),
        (
            "tests/test_mcp_and_conductor.py::test_mcp_server_registers_all_three_tools PASSED",
            GREEN,
        ),
        ("tests/test_mcp_and_conductor.py::test_conductor_pipeline_and_cross_check PASSED", GREEN),
        ("============================= 34 passed in 4.99s =============================", GREEN),
    ]
    f_eval = render_terminal_frame(
        "03 / VERIFICATION & HARDENING",
        "100% Citation Verification & 34/34 Automated Tests",
        "Ruff clean, adversarial prompt-injection defense verified, 1.00 Accuracy/F1 across all 3 agents.",
        eval_lines,
    )
    add_frames(writer, f_eval, 12.0)

    # ------------------------------------------------------------------
    # SCENE 5: CLOSING CARD (7s)
    # ------------------------------------------------------------------
    s5 = base_frame(
        "READY FOR AMBER INTEGRATION",
        "github.com/Prasannaraj08/kaya-amber-subagents",
        "Thank you! Drop-in mcp-config.json ready for Kaya AI Amber.",
    )
    draw5 = ImageDraw.Draw(s5)
    draw5.rounded_rectangle(
        [140, 230, W - 140, H - 150], radius=20, fill=CARD, outline=GREEN, width=3
    )
    bullets = [
        ("Track 03: Vertical Agents (Amber Sub-Agents)", AMBER),
        (
            "•  ONE Unified FastMCP Server exposing spec_compliance, bid_leveling, delivery_risk",
            WHITE,
        ),
        ("•  100% Deterministic Python Math — Zero LLM Arithmetic Hallucinations", WHITE),
        (
            "•  Programmatic Quote Verification (>=0.88 match, <=25 words) + Calibrated Abstention",
            WHITE,
        ),
        (
            "•  Live Gemini 2.5 Flash Cost: $0.001172 / full 3-agent run  |  34/34 Tests Passing",
            GREEN,
        ),
        ("•  Team: Prasannaraj08 & 24f2004663", CYAN),
    ]
    by = 290
    for txt, col in bullets:
        draw5.text((200, by), txt, font=FONT_H2, fill=col)
        by += 95

    add_frames(writer, np.array(s5), 7.0)
    writer.close()
    print(f"Generated demo video: {out_path} ({out_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
