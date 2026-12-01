"""Unit tests for Programmatic Quote Verification Engine (src/common/quote_verify.py)."""

from src.common.quote_verify import verify_quote

SOURCE_DOCUMENT = """
SECTION 26 24 13 - SWITCHBOARDS
PART 2 - PRODUCTS
2.1 ACCEPTABLE MANUFACTURERS
A. Subject to compliance with project requirements, provide products by Eaton,
Square D by Schneider Electric, or ABB.

2.2 RATINGS AND CONSTRUCTION
A. Enclosure shall be NEMA 3R weather-resistant with copper busing and silver-plated contact surfaces.
B. Short circuit withstand rating: minimum 65 kAIC symmetrical at 480/277 volts AC.
C. Integrated surge protective device (SPD) shall meet UL 1449 4th Edition Type 1 standards.
D. Note on site handling: Offloading of 480V switchgear and crane rigging to pad is excluded by supplier.
"""


def test_exact_quote():
    quote = "Enclosure shall be NEMA 3R weather-resistant with copper busing"
    is_valid, score, span = verify_quote(SOURCE_DOCUMENT, quote)
    assert is_valid is True
    assert score >= 0.99
    assert "NEMA 3R weather-resistant" in span


def test_normalized_whitespace():
    # Quote broken over multiple newlines and extra spaces
    quote = "provide products by Eaton,\n\n  Square D by Schneider Electric,   or ABB."
    is_valid, score, _span = verify_quote(SOURCE_DOCUMENT, quote)
    assert is_valid is True
    assert score >= 0.98


def test_near_miss_fuzzy_quote():
    # Minor typo or OCR artifact: "silver-plate contact surfaces" vs "silver-plated contact surfaces"
    near_miss = "copper busing and silver-plate contact surfaces."
    is_valid, score, _span = verify_quote(SOURCE_DOCUMENT, near_miss, threshold=0.90)
    assert is_valid is True
    assert score >= 0.90


def test_fabricated_quote():
    # Fabricated vendor and spec claim completely absent from document
    fabricated = (
        "Manufacturer shall provide Siemens Type R2 explosion-proof enclosure with gold contacts."
    )
    is_valid, score, span = verify_quote(SOURCE_DOCUMENT, fabricated)
    assert is_valid is False
    assert score < 0.60
    assert span == ""


def test_quote_exceeding_max_words():
    # Quote with 26 words (exceeds <= 25 words non-negotiable rule)
    long_quote = (
        "Subject to compliance with project requirements provide products by Eaton "
        "Square D by Schneider Electric or ABB and ensure all enclosures are certified "
        "by third party engineers under UL standards"
    )
    is_valid, _score, err = verify_quote(SOURCE_DOCUMENT, long_quote, max_words=25)
    assert is_valid is False
    assert "Quote exceeds limit of 25 words" in err


def test_empty_inputs():
    assert verify_quote("", "some quote")[0] is False
    assert verify_quote("some text", "")[0] is False
