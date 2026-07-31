from __future__ import annotations

import pytest

from gither import canonical
from gither.memory import LocalCas, MemoryRecord, PulseReceiptAnchor
from gither.receipts import Receipt


def test_local_cas_roundtrip_and_float_rejection(tmp_path):
    record = MemoryRecord("vank.asset-listing", {"decimals": 6, "symbol": "USDC"})
    cas = LocalCas(tmp_path)
    assert cas.put(record) == record.cid
    assert cas.get(record.cid) == record
    with pytest.raises(canonical.CanonicalError):
        MemoryRecord("bad", {"float": 1.5})


def test_pulse_anchor_requires_valid_receipt_and_exact_root():
    receipt = Receipt.issue("1" * 64, kind="verification", subject="vank-market", index_root="root-a", occurred_at=1)
    anchor = PulseReceiptAnchor()
    assert anchor.publishable(receipt, "root-a")["root"] == "root-a"
    with pytest.raises(ValueError, match="expected"):
        anchor.publishable(receipt, "root-b")
