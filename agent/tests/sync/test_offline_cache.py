import pytest

from src.sync.offline_cache import OfflineCache


@pytest.fixture
def cache(tmp_path):
    db_path = str(tmp_path / "cache.db")
    return OfflineCache(db_path=db_path, encryption_key="test_key_32bytes_long_enough_ok!")


def test_store_and_retrieve(cache):
    cache.store("scan_report", '{"agent_id": "a1"}')
    items = cache.get_pending()
    assert len(items) == 1
    assert items[0]["type"] == "scan_report"
    assert items[0]["payload"] == '{"agent_id": "a1"}'


def test_delete_after_sync(cache):
    cache.store("scan_report", '{"agent_id": "a1"}')
    items = cache.get_pending()
    cache.delete(items[0]["id"])
    assert len(cache.get_pending()) == 0


def test_multiple_items_ordered(cache):
    cache.store("scan_report", '{"n": 1}')
    cache.store("event", '{"n": 2}')
    cache.store("compliance", '{"n": 3}')
    items = cache.get_pending()
    assert len(items) == 3
    assert items[0]["payload"] == '{"n": 1}'
    assert items[2]["payload"] == '{"n": 3}'


def test_encryption_roundtrip(cache):
    payload = '{"sensitive": "данные на арабском العربية"}'
    cache.store("test", payload)
    items = cache.get_pending()
    assert items[0]["payload"] == payload
