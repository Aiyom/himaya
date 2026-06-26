from src.detectors.base import BaseDetector
from src.detectors.regex_detector import RegexDetector, SAUDI_PATTERNS


def test_regex_detector_is_base_detector():
    assert issubclass(RegexDetector, BaseDetector)


def test_patterns_has_required_types():
    required = [
        "saudi_national_id",
        "iqama_number",
        "phone_sa",
        "iban_sa",
        "email",
        "credit_card",
        "passport",
        "date_of_birth",
    ]
    for pii_type in required:
        assert pii_type in SAUDI_PATTERNS, f"Missing pattern: {pii_type}"
        assert "regex" in SAUDI_PATTERNS[pii_type]
        assert "nca_level" in SAUDI_PATTERNS[pii_type]
        assert "column_hints" in SAUDI_PATTERNS[pii_type]


def test_valid_saudi_national_id():
    types = [m.pii_type for m in RegexDetector().detect(["1234567890"])]
    assert "saudi_national_id" in types


def test_invalid_national_id_starting_with_zero():
    types = [m.pii_type for m in RegexDetector().detect(["0123456789"])]
    assert "saudi_national_id" not in types


def test_phone_sa_variants():
    detector = RegexDetector()
    for value in ["+966501234567", "00966551234567", "0512345678"]:
        types = [m.pii_type for m in detector.detect([value])]
        assert "phone_sa" in types


def test_non_phone():
    types = [m.pii_type for m in RegexDetector().detect(["hello world"])]
    assert "phone_sa" not in types


def test_valid_sa_iban():
    types = [m.pii_type for m in RegexDetector().detect(["SA0380000000608010167519"])]
    assert "iban_sa" in types


def test_non_sa_iban():
    types = [m.pii_type for m in RegexDetector().detect(["GB29NWBK60161331926819"])]
    assert "iban_sa" not in types


def test_email():
    detector = RegexDetector()
    assert "email" in [m.pii_type for m in detector.detect(["user@example.com"])]
    assert "email" not in [m.pii_type for m in detector.detect(["not an email"])]


def test_supported_types():
    types = RegexDetector().supported_types()
    assert len(types) >= 8
    assert "saudi_national_id" in types
    assert "phone_sa" in types


def test_batch_values():
    matches = RegexDetector().detect(
        [
            "+966501234567",
            "hello",
            "user@test.com",
            "SA0380000000608010167519",
        ]
    )
    types = {m.pii_type for m in matches}
    assert "phone_sa" in types
    assert "email" in types
    assert "iban_sa" in types
