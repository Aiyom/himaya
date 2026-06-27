import json

from src.sync.signing import derive_signing_key, sign_payload, verify_signature


def test_derive_signing_key_returns_sha256_hex():
    key = derive_signing_key("hk_live_testkey123")
    assert len(key) == 64
    assert key == derive_signing_key("hk_live_testkey123")


def test_sign_payload_returns_hex():
    payload = json.dumps({"table": "customers", "pii_count": 5})
    sig = sign_payload(payload, "hk_live_testkey123")
    assert isinstance(sig, str)
    assert len(sig) == 64


def test_verify_valid_signature():
    payload = json.dumps({"table": "customers", "pii_count": 5})
    sig = sign_payload(payload, "hk_live_testkey123")
    assert verify_signature(payload, sig, "hk_live_testkey123") is True


def test_verify_tampered_payload():
    payload = json.dumps({"table": "customers", "pii_count": 5})
    sig = sign_payload(payload, "hk_live_testkey123")
    tampered = json.dumps({"table": "customers", "pii_count": 999})
    assert verify_signature(tampered, sig, "hk_live_testkey123") is False


def test_verify_wrong_key():
    payload = json.dumps({"table": "customers", "pii_count": 5})
    sig = sign_payload(payload, "hk_live_testkey123")
    assert verify_signature(payload, sig, "hk_live_wrongkey") is False


def test_deterministic():
    payload = json.dumps({"data": "same"})
    assert sign_payload(payload, "key1") == sign_payload(payload, "key1")


def test_different_payloads_different_sigs():
    assert sign_payload("payload_a", "key1") != sign_payload("payload_b", "key1")
