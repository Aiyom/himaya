from src.detectors.classifier import NCAClassifier, NCA_LEVELS


def test_nca_levels_defined():
    assert 4 in NCA_LEVELS
    assert 3 in NCA_LEVELS
    assert 2 in NCA_LEVELS
    assert 1 in NCA_LEVELS


def test_classify_national_id():
    assert NCAClassifier().classify("saudi_national_id") == 4


def test_classify_phone():
    assert NCAClassifier().classify("phone_sa") == 3


def test_classify_email():
    assert NCAClassifier().classify("email") == 2


def test_classify_unknown_defaults_to_1():
    assert NCAClassifier().classify("unknown_type") == 1


def test_get_category_arabic():
    assert NCAClassifier().get_category("saudi_national_id") == "بيانات حساسة للغاية"


def test_get_pdpl_articles():
    articles = NCAClassifier().get_pdpl_articles("saudi_national_id")
    assert "art-14" in articles
    assert "art-22" in articles


def test_all_pattern_types_classifiable():
    from src.detectors.regex_detector import SAUDI_PATTERNS

    classifier = NCAClassifier()
    for pii_type in SAUDI_PATTERNS:
        level = classifier.classify(pii_type)
        assert 1 <= level <= 4, f"{pii_type} got level {level}"
