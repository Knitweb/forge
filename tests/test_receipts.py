from gither.receipts import Receipt, public_from_private


def test_receipt_is_signed_and_tamper_evident():
    private = "1".zfill(64)
    receipt = Receipt.issue(
        private, kind="review", subject="sha256:atom", index_root="sha256:root",
        occurred_at=1, evidence=("cid:build-log",), payload={"decision": "accept"},
    )
    assert receipt.actor_pub == public_from_private(private)
    assert receipt.verifies()
    forged = Receipt(
        kind=receipt.kind, subject=receipt.subject, index_root=receipt.index_root,
        actor_pub=receipt.actor_pub, occurred_at=receipt.occurred_at,
        evidence=receipt.evidence, payload={"decision": "reject"}, signature=receipt.signature,
    )
    assert not forged.verifies()
