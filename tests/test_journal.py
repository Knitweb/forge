from gither.journal import ReceiptJournal
from gither.receipts import Receipt


def test_journal_persists_only_valid_signed_receipts(tmp_path):
    receipt = Receipt.issue("5".zfill(64), kind="review", subject="atom:x", index_root="sha256:r", occurred_at=1)
    journal = ReceiptJournal(tmp_path / "receipts.jsonl")
    assert journal.append(receipt) == receipt.cid
    assert [item.cid for item in journal.receipts(index_root="sha256:r")] == [receipt.cid]
