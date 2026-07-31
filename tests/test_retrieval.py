from pathlib import Path

from gither.knowledge import index_python_repository
from gither.retrieval import pattern_bundle, search, verify_bundle


def test_search_returns_a_citable_bundle(tmp_path: Path):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "sample.py").write_text("def render_bundle(value):\n    return value\n", encoding="utf-8")
    index = index_python_repository(repo, repo_name="example", license_name="Apache-2.0")
    results = search(index, "render bundle")
    assert len(results) == 1
    bundle = pattern_bundle(index, results[0]["atom"]["atom_id"])
    assert bundle["index_root"] == index["root"]
    assert verify_bundle(bundle, index)
    bundle["atoms"][0]["symbol"] = "forged"
    assert not verify_bundle(bundle, index)
