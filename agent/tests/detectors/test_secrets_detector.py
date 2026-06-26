from src.detectors.base import BaseDetector
from src.detectors.secrets_detector import SecretsDetector


def test_secrets_detector_is_base_detector():
    assert issubclass(SecretsDetector, BaseDetector)


def test_detect_aws_access_key():
    types = [m.pii_type for m in SecretsDetector().detect(["AKIAIOSFODNN7EXAMPLE"])]
    assert "aws_access_key" in types


def test_detect_jwt_token():
    jwt = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U"
    types = [m.pii_type for m in SecretsDetector().detect([jwt])]
    assert "jwt_token" in types


def test_detect_private_key():
    types = [m.pii_type for m in SecretsDetector().detect(["-----BEGIN RSA PRIVATE KEY-----"])]
    assert "private_key" in types


def test_detect_password_in_url():
    types = [
        m.pii_type
        for m in SecretsDetector().detect(["postgresql://admin:secret123@db.internal:5432/prod"])
    ]
    assert "password_in_url" in types


def test_detect_generic_api_key():
    types = [m.pii_type for m in SecretsDetector().detect(["api_key=sk_live_abc123def456ghi789jkl"])]
    assert "generic_api_key" in types


def test_no_false_positive_on_normal_text():
    assert SecretsDetector().detect(["Hello, this is a normal sentence."]) == []


def test_supported_types():
    types = SecretsDetector().supported_types()
    assert "aws_access_key" in types
    assert "jwt_token" in types
    assert "private_key" in types
