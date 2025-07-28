import time

from webhooks.signing import sign, verify


def test_signature_round_trip():
    body = b'{"id":"evt_1"}'
    header = sign("whsec_test", body)
    assert verify("whsec_test", body, header)


