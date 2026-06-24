from portal.auth import make_token, read_token


def test_token_round_trip():
    assert read_token(make_token(42)) == 42


def test_tampered_token_rejected():
    token = make_token(42)
    assert read_token(token[:-1] + ("0" if token[-1] != "0" else "1")) is None


def test_expired_token_rejected():
    assert read_token(make_token(42, ttl=-10)) is None
