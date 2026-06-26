import pytest
from unittest.mock import patch


def test_config_loads_from_env():
    env = {
        "HIMAYA_API_URL": "https://api.test.himaya.sa",
        "HIMAYA_AGENT_KEY": "hk_live_testkey123",
        "SCAN_TARGET_1_TYPE": "postgresql",
        "SCAN_TARGET_1_HOST": "10.0.1.5",
        "SCAN_TARGET_1_PORT": "5432",
        "SCAN_TARGET_1_DB": "production",
        "SCAN_TARGET_1_USER": "reader",
        "SCAN_TARGET_1_PASSWORD": "secret",
        "SCAN_TARGET_1_SSL": "require",
    }
    with patch.dict("os.environ", env, clear=False):
        from src.config import Settings

        settings = Settings()
        assert settings.himaya_api_url == "https://api.test.himaya.sa"
        assert settings.himaya_agent_key == "hk_live_testkey123"
        assert len(settings.scan_targets) == 1
        target = settings.scan_targets[0]
        assert target.type == "postgresql"
        assert target.host == "10.0.1.5"
        assert target.port == 5432
        assert target.db == "production"


def test_config_requires_agent_key():
    env = {"HIMAYA_API_URL": "https://api.test.himaya.sa"}
    with patch.dict("os.environ", env, clear=True):
        from src.config import Settings

        with pytest.raises(Exception):
            Settings()


def test_config_defaults():
    env = {
        "HIMAYA_API_URL": "https://api.test.himaya.sa",
        "HIMAYA_AGENT_KEY": "hk_live_testkey123",
    }
    with patch.dict("os.environ", env, clear=False):
        from src.config import Settings

        settings = Settings()
        assert settings.scan_schedule == "0 2 * * *"
        assert settings.monitor_interval == 60
        assert settings.scan_targets == []
