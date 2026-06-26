from __future__ import annotations

from src.detectors.regex_detector import SAUDI_PATTERNS


def calculate_confidence(
    column_name: str,
    pii_type: str,
    match_count: int,
    total_rows: int,
    sample_match_rate: float,
) -> float:
    score = 0.0
    normalized_column = column_name.lower()

    pattern = SAUDI_PATTERNS.get(pii_type)
    if pattern:
        hints = pattern.get("column_hints", [])
        if any(hint.lower() in normalized_column for hint in hints):
            score += 0.4

    score += min(sample_match_rate * 0.3, 0.3)

    if total_rows > 0:
        density = match_count / total_rows
        score += min(density * 0.2, 0.2)

    score += 0.1

    return min(round(score, 2), 1.0)
