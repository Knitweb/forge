import json
from pathlib import Path

from gither.chemfield import verify_chemfield_release


def _write_release(root: Path, *, count: int = 1, secret: bool = False) -> None:
    root.mkdir()
    manifest = {"schema": "molgang.chemfield-release.v1", "asserted_fact_count": count,
                "minimum_satisfied": count >= 1, "release_channel": "publisher_attested",
                "gither_index_root": "sha256:test"}
    fact = {"kind": "chemfield-fact-atom", "authority": "asserted", "source_content_sha256": "a" * 64}
    if secret:
        fact["private_key"] = "forbidden"
    graph = [{"record": {"kind": "chemfield-source-snapshot"}}]
    graph.extend({"record": fact} for _ in range(count))
    (root / "manifest.json").write_text(json.dumps(manifest))
    (root / "fabric.jsonld").write_text(json.dumps({"@graph": graph}))


def test_chemfield_gate_checks_source_atoms_and_secrets(tmp_path: Path):
    valid = tmp_path / "valid"; _write_release(valid)
    assert verify_chemfield_release(valid, require_minimum=True) == []
    leaked = tmp_path / "leaked"; _write_release(leaked, secret=True)
    assert "release exposes private wallet material" in verify_chemfield_release(leaked)
