import pytest
from app.modules.auth.schemas import UserRegisterRequest
from app.modules.auth.service import validate_password_strength

def test_password_too_short():
    with pytest.raises(ValueError, match="at least 12 characters"):
        validate_password_strength("short")

def test_password_valid():
    result = validate_password_strength("correct-horse-battery-staple")
    assert result == "correct-horse-battery-staple"

def test_register_request_validates_email():
    with pytest.raises(Exception):
        UserRegisterRequest(
            email="not-an-email",
            password="correct-horse-battery-staple",
            full_name="Test User",
            company_name="Test Company",
        )

def test_register_request_valid():
    req = UserRegisterRequest(
        email="test@example.com",
        password="correct-horse-battery-staple",
        full_name="Test User",
        company_name="Test Company",
    )
    assert req.email == "test@example.com"
