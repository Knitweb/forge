import re
from pathlib import Path

from knitweb_knitfield import VERIFICATION_UNIFORM, job_class

from gither.chemfield import chemfield_design_atoms
from gither.design import (
    DESIGN_ATOM_JOB_CLASS,
    ensure_registered,
    make_design_atom,
    refines_edge,
    verifies_edge,
    verify_design_graph,
)


def test_design_atom_identity_is_stable_and_content_addressed():
    first = make_design_atom(layer="component", name="x", goal="do a thing")
    same = make_design_atom(layer="component", name="x", goal="do a thing")
    assert first.atom_id == same.atom_id

    changed = make_design_atom(layer="component", name="x", goal="do a different thing")
    assert first.atom_id != changed.atom_id

    # Provenance is excluded from identity, like CodeAtom.
    with_provenance = make_design_atom(layer="component", name="x", goal="do a thing",
                                        provenance={"created_by": "agent"})
    assert first.atom_id == with_provenance.atom_id


def test_unknown_layer_is_rejected():
    import pytest
    with pytest.raises(ValueError, match="unknown design layer"):
        make_design_atom(layer="galaxy", name="x", goal="y")


def test_verify_design_graph_rejects_dangling_refines():
    child = make_design_atom(layer="component", name="child", goal="child goal")
    edge = refines_edge(child.atom_id, "cid:does-not-exist", evidence=("manual review",))
    errors = verify_design_graph([child], [edge])
    assert any("unknown parent atom" in error for error in errors)


def test_verify_design_graph_accepts_a_valid_refines_chain():
    parent = make_design_atom(layer="subsystem", name="parent", goal="parent goal")
    child = make_design_atom(layer="component", name="child", goal="child goal")
    edge = refines_edge(child.atom_id, parent.atom_id, evidence=("manual review",))
    assert verify_design_graph([parent, child], [edge]) == []


def test_chemfield_producer_is_linked_to_gatekeeper_via_verifies_edge():
    """The core claim: chemfield's producer/gatekeeper relationship is now an
    explicit, machine-checked curated edge in the design graph."""
    producer, gatekeeper, edge = chemfield_design_atoms()

    assert edge.relation == "VERIFIES"
    assert edge.authority == "curated"
    assert edge.source == gatekeeper.atom_id
    assert edge.target == producer.atom_id
    assert verify_design_graph([producer, gatekeeper], [edge]) == []

    schema_literal = "molgang.chemfield-release.v1"
    assert any(schema_literal in item for item in edge.evidence)


def test_chemfield_evidence_literal_actually_appears_at_the_claimed_lines():
    """Guard against the curated edge silently going stale: for each evidence
    entry ``shared-schema-string:<literal>@<path>:<line>``, resolve <path>
    relative to the repo root implied by chemfield_design_atoms()'s own
    provenance and assert <literal> is actually on <line>. This fails loudly
    if either source file is edited without updating the evidence."""
    producer, gatekeeper, edge = chemfield_design_atoms()
    schema_literal = "molgang.chemfield-release.v1"
    assert schema_literal in producer.interface

    repo_src_roots = {
        "gither": Path(__file__).resolve().parent.parent / "src" / "gither",
        "molgang": Path("/media/knight2/EDS2/projects/molgang-knitweb/src/molgang"),
    }
    checked = 0
    for item in edge.evidence:
        match = re.match(rf"shared-schema-string:{re.escape(schema_literal)}@([^/]+)/(.+):(\d+)$", item)
        assert match, f"unexpected evidence format: {item}"
        repo_name, rel_path, line_no = match.group(1), match.group(2), int(match.group(3))
        source_path = repo_src_roots[repo_name] / rel_path
        if not source_path.is_file():
            continue  # sibling repo not checked out in this environment; best-effort only
        lines = source_path.read_text(encoding="utf-8").splitlines()
        assert schema_literal in lines[line_no - 1], f"{item} no longer matches {source_path}:{line_no}"
        checked += 1
    assert checked >= 1, "at least gither's own side of the evidence must be checkable"


def test_design_atom_job_class_is_registered_on_the_shared_knitfield_registry():
    """DesignAtom is the fourth domain on knitfield's shared registry, alongside
    Pulse's synaptic-compile, Vank's pq-path-integral, and RTS's rts-pathfind."""
    ensure_registered()  # idempotent; also exercises the import-time seam
    assert job_class(DESIGN_ATOM_JOB_CLASS).verification == VERIFICATION_UNIFORM
