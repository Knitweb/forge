from gither.economy import settle_testnet_usage
from gither.receipts import Receipt


def test_usage_credits_are_integer_deterministic_and_disputes_block_them():
    private = "4".zfill(64)
    usage = Receipt.issue(
        private, kind="usage", subject="app:demo", index_root="sha256:root", occurred_at=1,
        payload={"dependencies": ["atom:b", "atom:a", "atom:a"], "credits": 5},
    )
    first = settle_testnet_usage([usage, usage], index_root="sha256:root")
    assert first["allocations"] == {"atom:a": 3, "atom:b": 2}
    dispute = Receipt.issue(
        private, kind="dispute", subject="app:demo", index_root="sha256:root", occurred_at=2,
        payload={"status": "open"},
    )
    assert settle_testnet_usage([usage, dispute], index_root="sha256:root")["allocations"] == {}
