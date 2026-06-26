from src.detectors.confidence import calculate_confidence


def test_high_confidence_column_hint_plus_high_match():
    score = calculate_confidence(
        column_name="phone",
        pii_type="phone_sa",
        match_count=11000,
        total_rows=12400,
        sample_match_rate=0.95,
    )
    assert score >= 0.8


def test_medium_confidence_no_hint_good_match():
    score = calculate_confidence(
        column_name="contact_info",
        pii_type="phone_sa",
        match_count=8000,
        total_rows=12400,
        sample_match_rate=0.7,
    )
    assert 0.3 <= score < 0.8


def test_low_confidence_no_hint_low_match():
    score = calculate_confidence(
        column_name="notes",
        pii_type="phone_sa",
        match_count=5,
        total_rows=12400,
        sample_match_rate=0.01,
    )
    assert score < 0.5


def test_score_never_exceeds_1():
    score = calculate_confidence(
        column_name="phone",
        pii_type="phone_sa",
        match_count=12400,
        total_rows=12400,
        sample_match_rate=1.0,
    )
    assert score <= 1.0


def test_score_with_zero_rows():
    score = calculate_confidence(
        column_name="phone",
        pii_type="phone_sa",
        match_count=0,
        total_rows=0,
        sample_match_rate=0.0,
    )
    assert score >= 0.0


def test_arabic_column_hint():
    score = calculate_confidence(
        column_name="جوال",
        pii_type="phone_sa",
        match_count=500,
        total_rows=1000,
        sample_match_rate=0.5,
    )
    assert score >= 0.5
