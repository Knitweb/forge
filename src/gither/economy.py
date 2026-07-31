"""Deterministic, non-custodial testnet-credit allocation from usage receipts."""
from __future__ import annotations

from collections import defaultdict
from typing import Iterable

from . import canonical
from .receipts import Receipt


def settle_testnet_usage(receipts: Iterable[Receipt], *, index_root: str) -> dict:
    """Allocate integer test credits across verified, undisputed dependencies.

    A usage receipt carries ``payload.dependencies`` and integer ``payload.credits``.
    The closed settlement deliberately refuses malformed, duplicate, foreign-root
    and disputed usage. Remainders go lexicographically to keep every outcome
    replayable without floating-point economics.
    """
    receipt_list = list(receipts)
    disputed = {
        receipt.subject for receipt in receipt_list
        if receipt.kind == "dispute" and receipt.index_root == index_root and receipt.verifies()
        and receipt.payload.get("status", "open") == "open"
    }
    allocations: dict[str, int] = defaultdict(int)
    accepted: list[str] = []
    seen: set[str] = set()
    for receipt in receipt_list:
        if receipt.kind != "usage" or receipt.index_root != index_root or not receipt.verifies():
            continue
        if receipt.cid in seen or receipt.subject in disputed:
            continue
        seen.add(receipt.cid)
        dependencies = receipt.payload.get("dependencies")
        credits = receipt.payload.get("credits")
        if (not isinstance(dependencies, list) or not dependencies or not all(isinstance(item, str) and item for item in dependencies)
                or not isinstance(credits, int) or isinstance(credits, bool) or credits < 0):
            continue
        unique = sorted(set(dependencies))
        each, remainder = divmod(credits, len(unique))
        for position, atom_id in enumerate(unique):
            allocations[atom_id] += each + (1 if position < remainder else 0)
        accepted.append(receipt.cid)
    statement = {
        "kind": "gither.testnet-royalty-statement.v1", "index_root": index_root,
        "usage_receipts": sorted(accepted), "allocations": dict(sorted(allocations.items())),
    }
    statement["statement_cid"] = canonical.cid(statement)
    return statement
