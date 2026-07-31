from __future__ import annotations

import hashlib
import json

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from gither.bt_ingest import import_bt_artifact, import_bt_message, verified_bt_artifact, verified_bt_message
from gither.memory import BinaryCas, LocalCas


def _message() -> dict:
    private = Ed25519PrivateKey.generate()
    public = private.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex()
    sender = "bt:" + hashlib.sha256(bytes.fromhex(public)).hexdigest()[:32]
    unsigned = {"created_at": 100, "message_type": "presence", "nonce": "one", "payload": {"channel": "#market/PLS"}, "protocol": "bt.bluetooth.v1", "sender": sender}
    wire = json.dumps(unsigned, ensure_ascii=True, separators=(",", ":"), sort_keys=True).encode()
    return {**unsigned, "public_key": public, "signature": private.sign(wire).hex(), "message_id": "btmsg_" + hashlib.sha256(wire).hexdigest()[:32]}


def test_bt_signed_message_is_independently_verified_and_cas_backed(tmp_path):
    message = _message()
    record = verified_bt_message(message)
    assert record.kind == "bt.signed-message.v1"
    stored = import_bt_message(message, cas=LocalCas(tmp_path / "records"))
    assert stored.stored_cid == record.cid
    message["payload"] = {"channel": "#game/forged"}
    with pytest.raises(ValueError, match="signature"):
        verified_bt_message(message)


def test_bt_artifact_checks_manifest_bytes_and_keeps_binary_separate(tmp_path):
    payload = b"integer-only-series"
    manifest = {"cid": "sha256:" + hashlib.sha256(payload).hexdigest(), "media_type": "application/cbor", "schema": "series.v1", "numeric_mode": "integer", "producer": "bt:test", "created_at": 1, "byte_length": len(payload)}
    record = verified_bt_artifact(manifest, payload)
    result = import_bt_artifact(manifest, payload, cas=LocalCas(tmp_path / "records"), payload_cas=BinaryCas(tmp_path / "payloads"))
    assert result.payload_cid == manifest["cid"]
    assert result.record == record
    with pytest.raises(ValueError, match="digest"):
        verified_bt_artifact(manifest, b"modified")
