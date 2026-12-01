"""Programmatic Quote Verification Engine.

Enforces Non-Negotiable Rule 3:
Every finding MUST carry sources (file, locator, exact quoted span <= 25 words).
Verifies the quote exists in the source text programmatically before returning it;
drops or downgrades any finding whose quote fails verification.
"""

import re

try:
    from rapidfuzz import fuzz

    HAS_RAPIDFUZZ = True
except ImportError:
    from difflib import SequenceMatcher

    HAS_RAPIDFUZZ = False


def normalize_whitespace(text: str) -> str:
    """Normalize whitespace by collapsing newlines, tabs, and multiple spaces into a single space."""
    if not text:
        return ""
    return re.sub(r"\s+", " ", text).strip()


def calculate_similarity(s1: str, s2: str) -> float:
    """Compute similarity ratio between two strings in range [0.0, 1.0]."""
    if not s1 or not s2:
        return 0.0
    if HAS_RAPIDFUZZ:
        return fuzz.ratio(s1, s2) / 100.0
    else:
        return SequenceMatcher(None, s1, s2).ratio()


def verify_quote(
    source_text: str,
    claimed_quote: str,
    threshold: float = 0.92,
    max_words: int = 25,
) -> tuple[bool, float, str]:
    """Verify whether a claimed quote exists in source_text.

    Args:
        source_text: The complete raw text of the document or extracted page.
        claimed_quote: The exact quoted span cited by the agent.
        threshold: Minimum fuzzy similarity ratio required to pass (default 0.92).
        max_words: Maximum allowed word count for the quote (default 25).

    Returns:
        Tuple of:
          - is_valid (bool): True if verified, False otherwise
          - score (float): Highest match similarity score [0.0, 1.0]
          - matched_span (str): Best matching text span extracted from source, or empty
    """
    norm_quote = normalize_whitespace(claimed_quote)
    norm_source = normalize_whitespace(source_text)

    if not norm_quote:
        return False, 0.0, ""

    # Word count constraint check
    word_count = len(norm_quote.split())
    if word_count > max_words:
        return False, 0.0, f"Quote exceeds limit of {max_words} words ({word_count} words)"

    if not norm_source:
        return False, 0.0, ""

    # 1. Exact substring check (Fast path)
    if norm_quote in norm_source:
        return True, 1.0, norm_quote

    # 2. Case-insensitive exact substring check
    quote_lower = norm_quote.lower()
    source_lower = norm_source.lower()
    idx = source_lower.find(quote_lower)
    if idx != -1:
        matched_span = norm_source[idx : idx + len(norm_quote)]
        return True, 1.0, matched_span

    # 3. Fuzzy Sliding Window
    # Slide a window across the source text of length approx len(norm_quote)
    quote_len = len(norm_quote)
    source_len = len(norm_source)

    if quote_len > source_len:
        score = calculate_similarity(norm_quote, norm_source)
        return (score >= threshold), score, norm_source if score >= threshold else ""

    best_score = 0.0
    best_span = ""

    source_tokens = norm_source.split()
    quote_tokens = norm_quote.split()
    n_tokens = len(quote_tokens)

    for i in range(len(source_tokens) - n_tokens + 1):
        window_tokens = source_tokens[i : i + n_tokens]
        candidate = " ".join(window_tokens)
        score = calculate_similarity(norm_quote.lower(), candidate.lower())
        if score > best_score:
            best_score = score
            best_span = candidate
            if best_score >= 0.99:
                break

    is_valid = best_score >= threshold
    return is_valid, round(best_score, 4), best_span if is_valid else ""
