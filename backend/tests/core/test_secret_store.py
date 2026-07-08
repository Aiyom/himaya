from app.core.secret_store import decrypt_secret, encrypt_secret


def test_secret_round_trip_and_random_nonce():
    first = encrypt_secret("https://hooks.slack.com/services/example")
    second = encrypt_secret("https://hooks.slack.com/services/example")

    assert first != second
    assert first.startswith("enc:v2:")
    assert decrypt_secret(first) == "https://hooks.slack.com/services/example"


def test_legacy_plaintext_can_be_read_during_rotation():
    assert decrypt_secret("legacy-secret") == "legacy-secret"
