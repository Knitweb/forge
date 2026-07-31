from gither.auth import ChallengeAuth
from gither.receipts import public_from_private, sign_record


def test_pulse_key_challenge_is_single_use_and_short_lived():
    private = "2".zfill(64)
    public = public_from_private(private)
    auth = ChallengeAuth(ttl_seconds=10)
    challenge = auth.issue(public, now=100)
    session = auth.verify(actor_pub=public, nonce=challenge["nonce"],
                          signature=sign_record(private, challenge), now=101)
    assert session is not None
    assert auth.actor(session.token, now=102) == public
    assert auth.verify(actor_pub=public, nonce=challenge["nonce"],
                       signature=sign_record(private, challenge), now=102) is None
    assert auth.actor(session.token, now=111) is None
