from portal.auth import make_token, read_token


def test_token_round_trip():
    assert read_token(make_token(42)) == 42


