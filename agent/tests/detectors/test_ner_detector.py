from src.detectors.ner_detector import ArabicNERDetector


def test_local_arabic_ner_detects_person_address_and_medical_metadata():
    detector = ArabicNERDetector()
    detector._recognizer = None
    matches = detector.detect(["محمد يسكن في حي النخيل ولديه سجل طبي"])
    types = {match.pii_type for match in matches}
    assert {"arabic_person_name", "arabic_address", "medical_data"} <= types
    assert all(match.detector == "arabic_ner_local" for match in matches)


def test_local_arabic_ner_ignores_unrelated_text():
    detector = ArabicNERDetector()
    detector._recognizer = None
    assert detector.detect(["تقرير عام للنظام"]) == []
