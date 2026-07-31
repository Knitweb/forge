from pathlib import Path

from gither.knowledge import index_python_repository, index_repository, merge_indices, verify_index, write_index


def test_python_index_is_content_addressed_and_verifiable(tmp_path: Path):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "example.py").write_text("import json\n\ndef encode(value):\n    return json.dumps(value)\n", encoding="utf-8")
    index = index_python_repository(repo, repo_name="example", license_name="Apache-2.0")
    assert len(index["atoms"]) == 2
    assert any(edge["relation"] == "DEFINES" and edge["authority"] == "hard" for edge in index["edges"])
    assert any(edge["relation"] == "CALLS" for edge in index["edges"])
    assert verify_index(index) == []
    graph = write_index(index, tmp_path / "index")
    assert graph.exists()
    assert len(index["implementations"]) == 2
    assert len(list((tmp_path / "index" / "objects").glob("*.json"))) == 4


def test_merge_indices_combines_two_repo_graphs_without_id_collisions(tmp_path: Path):
    repo_a = tmp_path / "repo_a"
    repo_a.mkdir()
    (repo_a / "shared_name.py").write_text("def handler():\n    return 1\n", encoding="utf-8")
    repo_b = tmp_path / "repo_b"
    repo_b.mkdir()
    (repo_b / "shared_name.py").write_text("def handler():\n    return 2\n", encoding="utf-8")

    index_a = index_python_repository(repo_a, repo_name="repo_a")
    index_b = index_python_repository(repo_b, repo_name="repo_b")
    merged = merge_indices(index_a, index_b)

    assert len(merged["atoms"]) == len(index_a["atoms"]) + len(index_b["atoms"])
    atom_ids = {atom["atom_id"] for atom in merged["atoms"]}
    assert len(atom_ids) == len(merged["atoms"])  # no collisions despite identical function name
    assert verify_index(merged) == []


def test_merge_indices_is_idempotent_for_overlapping_input(tmp_path: Path):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "example.py").write_text("def handler():\n    return 1\n", encoding="utf-8")
    index = index_python_repository(repo, repo_name="repo")

    merged_once = merge_indices(index)
    merged_twice = merge_indices(index, index)

    assert merged_once["atoms"] == merged_twice["atoms"]
    assert merged_once["root"] == merged_twice["root"]


def test_pilot_language_modules_are_admitted_without_fake_semantic_edges(tmp_path: Path):
    repo = tmp_path / "polyglot"
    repo.mkdir()
    for suffix in ("ts", "go", "rs", "java"):
        (repo / f"example.{suffix}").write_text("// source fixture\n", encoding="utf-8")
    index = index_repository(repo, repo_name="polyglot")
    languages = {atom["language"] for atom in index["atoms"]}
    assert {"typescript", "go", "rust", "java"} <= languages
    assert index["parser_capabilities"]["typescript"] is True
    assert verify_index(index) == []
