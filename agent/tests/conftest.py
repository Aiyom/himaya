import pytest


@pytest.fixture
def sample_saudi_data() -> dict[str, list[str]]:
    return {
        "national_ids": ["1234567890", "2098765432", "1111111111"],
        "phones": ["+966501234567", "00966551234567", "0512345678"],
        "ibans": ["SA0380000000608010167519"],
        "emails": ["test@example.com", "user@domain.sa"],
        "not_pii": ["hello world", "12345", "random text"],
    }
