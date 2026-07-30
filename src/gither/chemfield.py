"""Gither's deterministic release gate for ChemField Knowledge Assets."""
from __future__ import annotations

import json
from pathlib import Path

from .design import DesignAtom, make_design_atom, verifies_edge
from .knowledge import GraphEdge


def verify_chemfield_release(directory: Path, *, require_minimum: bool = False) -> list[str]:
    """Validate release structure without trusting a browser projection or LLM."""
    errors: list[str] = []
    try:
        manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
        fabric = json.loads((directory / "fabric.jsonld").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"unreadable release: {type(exc).__name__}"]
    if manifest.get("schema") != "molgang.chemfield-release.v1":
        errors.append("unexpected release schema")
    graph = fabric.get("@graph")
    if not isinstance(graph, list):
        errors.append("Fabric JSON-LD graph missing")
        return errors
    facts = [item for item in graph if item.get("record", {}).get("kind") == "chemfield-fact-atom"]
    sources = [item for item in graph if item.get("record", {}).get("kind") == "chemfield-source-snapshot"]
    if len(facts) != manifest.get("asserted_fact_count"):
        errors.append("asserted fact count does not match Fabric atoms")
    if facts and not sources:
        errors.append("facts lack source snapshots")
    for item in facts:
        record = item["record"]
        if record.get("authority") != "asserted" or not record.get("source_content_sha256"):
            errors.append("FactAtom is not source-backed asserted knowledge")
            break
    serialised = json.dumps({"manifest": manifest, "fabric": fabric}, sort_keys=True).casefold()
    if '"priv"' in serialised or "private_key" in serialised:
        errors.append("release exposes private wallet material")
    if require_minimum and not manifest.get("minimum_satisfied"):
        errors.append("minimum source-fact threshold is not satisfied")
    if manifest.get("release_channel") == "reviewed" and manifest.get("gither_index_root") in {None, "", "unavailable"}:
        errors.append("reviewed release lacks a Gither index root")
    return errors


def chemfield_design_atoms() -> tuple[DesignAtom, DesignAtom, GraphEdge]:
    """DesignAtoms for the chemfield producer/gatekeeper relationship.

    ``molgang.chemfield_release`` (producer, in molgang-knitweb) and
    ``gither.chemfield`` (this module, the gatekeeper) have no Python import
    or call between them — the relationship exists only through the shared
    release-schema string ``"molgang.chemfield-release.v1"``, checked above
    on line 16 and defined as molgang's own release ``SCHEMA`` constant. An
    AST/call-graph indexer can never discover this as a hard edge, so it is
    modeled as a curated ``VERIFIES`` edge with that shared literal as its
    grep-able evidence.
    """
    producer = make_design_atom(
        layer="component", name="molgang.chemfield_release",
        goal="Build a signed, source-backed ChemField release (manifest + Fabric JSON-LD) anchored on Pulse.",
        interface="manifest.json + fabric.jsonld on schema molgang.chemfield-release.v1",
        provenance={"repo": "molgang-knitweb", "path": "src/molgang/chemfield_release.py"},
    )
    gatekeeper = make_design_atom(
        layer="component", name="gither.chemfield",
        goal="Validate a ChemField release's structure without trusting a browser projection or an LLM.",
        interface="verify_chemfield_release(directory) -> list[str]",
        provenance={"repo": "gither", "path": "src/gither/chemfield.py"},
    )
    edge = verifies_edge(
        gatekeeper.atom_id, producer.atom_id,
        evidence=(
            "shared-schema-string:molgang.chemfield-release.v1@gither/chemfield.py:19",
            "shared-schema-string:molgang.chemfield-release.v1@molgang/chemfield_release.py:27",
        ),
    )
    return producer, gatekeeper, edge
