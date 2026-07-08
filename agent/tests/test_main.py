from unittest.mock import patch

from src.main import create_agent_components


def test_create_components_postgresql():
    with patch.dict(
        "os.environ",
        {
            "HIMAYA_API_URL": "https://api.test.himaya.sa",
            "HIMAYA_AGENT_KEY": "hk_live_testkey",
            "OFFLINE_CACHE_PATH": "/tmp/himaya-test-cache.db",
            "SCAN_TARGET_1_TYPE": "postgresql",
            "SCAN_TARGET_1_HOST": "localhost",
            "SCAN_TARGET_1_PORT": "5432",
            "SCAN_TARGET_1_DB": "testdb",
            "SCAN_TARGET_1_USER": "reader",
            "SCAN_TARGET_1_PASSWORD": "secret",
        },
    ):
        components = create_agent_components()
        assert components["connector"] is not None
        assert len(components["detectors"]) >= 1
        assert components["auth_client"] is not None


def test_create_components_mysql():
    with patch.dict(
        "os.environ",
        {
            "HIMAYA_API_URL": "https://api.test.himaya.sa",
            "HIMAYA_AGENT_KEY": "hk_live_testkey",
            "OFFLINE_CACHE_PATH": "/tmp/himaya-test-cache.db",
            "SCAN_TARGET_1_TYPE": "mysql",
            "SCAN_TARGET_1_HOST": "localhost",
            "SCAN_TARGET_1_PORT": "3306",
            "SCAN_TARGET_1_DB": "testdb",
            "SCAN_TARGET_1_USER": "reader",
            "SCAN_TARGET_1_PASSWORD": "secret",
        },
    ):
        components = create_agent_components()
        assert components["connector"] is not None


def test_create_components_simple_db_env():
    with patch.dict(
        "os.environ",
        {
            "HIMAYA_API_URL": "https://api.test.himaya.sa",
            "HIMAYA_AGENT_KEY": "hk_live_testkey",
            "OFFLINE_CACHE_PATH": "/tmp/himaya-test-cache.db",
            "DB_HOST": "10.0.0.5",
            "DB_PORT": "5432",
            "DB_NAME": "production",
            "DB_USER": "himaya_reader",
            "DB_PASS": "secret",
            "DB_SSL": "require",
            "CLIENT_TIMEZONE": "Asia/Riyadh",
            "BUSINESS_HOURS_START": "7",
            "BUSINESS_HOURS_END": "19",
            "EXPORT_WATCH_PATHS": "/exports,/backups",
        },
    ):
        components = create_agent_components()
        assert components["connector"] is not None
        settings = components["settings"]
        target = settings.scan_targets[0]
        assert target.host == "10.0.0.5"
        assert target.db == "production"
        assert target.ssl == "require"
        assert target.type == "postgresql"
        assert settings.client_timezone == "Asia/Riyadh"
        assert settings.business_hours_start == 7
        assert settings.business_hours_end == 19
        assert settings.export_paths == ["/exports", "/backups"]
