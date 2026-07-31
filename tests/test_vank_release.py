from __future__ import annotations

import json

from gither.canonical import cid
from gither.vank_release import verify_vank_market_release


def test_vank_market_release_gate_accepts_consistent_enabled_document(tmp_path):
    listings = [
        {"active": True, "contract": "0x1111111111111111111111111111111111111111", "symbol": "USDC"},
        {"active": True, "contract": "0x2222222222222222222222222222222222222222", "symbol": "WETH"},
    ]
    root = cid({"kind": "vank.base-asset-registry-root.v1", "listings": sorted(listings, key=lambda item: item["contract"])})
    release = {"registry_root": root, "base_contract": listings[0]["contract"], "quote_contract": listings[1]["contract"], "audit_reference": "audit:1", "gither_release_root": "root:1", "escrow_bytecode_sha256": "sha256:" + "a" * 64, "finality_confirmations": 12, "enabled": True}
    path = tmp_path / "market.json"; path.write_text(json.dumps({"schema": "vank.base-market-release.v1", "release": release, "listings": listings}))
    assert verify_vank_market_release(path, require_enabled=True) == []


def test_vank_market_release_gate_rejects_incomplete_document(tmp_path):
    path = tmp_path / "market.json"; path.write_text(json.dumps({"schema": "vank.base-market-release.v1", "release": {}, "listings": []}))
    assert verify_vank_market_release(path)
