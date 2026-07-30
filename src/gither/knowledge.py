"""Content-addressed code-knowledge assets and a deterministic Python indexer.

This is deliberately a substrate, not an LLM search engine.  Parsers produce
hard edges; agents may add curated or learned edges later, but their authority
is explicit.  Every exported identity is reproducible from canonical JSON and
the index root can be anchored by Pulse/a ledger without putting source on it.
"""
from __future__ import annotations

import ast
import hashlib
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Iterable, Literal

Authority = Literal["hard", "curated", "learned"]


def canonical_hash(value: object) -> str:
    """Return a stable SHA-256 CID-like identity for JSON-compatible values."""
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return "sha256:" + hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _normalised_ast(source: str, filename: str) -> str:
    return ast.dump(ast.parse(source, filename=filename), annotate_fields=True, include_attributes=False)


@dataclass(frozen=True)
class CodeAtom:
    """Smallest retrievable implementation unit with immutable identity."""
    atom_id: str
    raw_source_hash: str
    normalized_ast_hash: str
    repo: str
    path: str
    language: str
    kind: str
    symbol: str | None
    signature: str | None
    imports: tuple[str, ...] = ()
    calls: tuple[str, ...] = ()
    tests: tuple[str, ...] = ()
    license: str | None = None
    build_status: str = "unknown"
    security_flags: tuple[str, ...] = ()
    domain_tags: tuple[str, ...] = ()
    pattern_tags: tuple[str, ...] = ()
    provenance: dict[str, Any] = field(default_factory=dict)

    def identity(self) -> dict[str, Any]:
        value = asdict(self)
        value.pop("atom_id", None)
        value.pop("provenance", None)
        return value


def _make_atom(*, provenance: dict[str, Any], **values: Any) -> CodeAtom:
    """Attach non-identity provenance after deriving the immutable CodeAtom id."""
    draft = CodeAtom(atom_id="", provenance=provenance, **values)
    return CodeAtom(atom_id=canonical_hash(draft.identity()), provenance=provenance, **values)


@dataclass(frozen=True)
class GraphEdge:
    """Typed relationship with evidence authority separated from its identity."""
    source: str
    target: str
    relation: str
    authority: Authority
    evidence: tuple[str, ...] = ()
    confidence: float | None = None

    def identity(self) -> str:
        return canonical_hash({"source": self.source, "target": self.target,
                               "relation": self.relation, "authority": self.authority})


@dataclass(frozen=True)
class ProofObligation:
    """A contract to be discharged by Lean, a type checker, tests, or a review."""
    obligation_id: str
    subject: str
    contract: str
    verifier: str
    status: Literal["open", "proved", "failed"] = "open"


@dataclass(frozen=True)
class ProofReceipt:
    """A checked receipt; Lean source alone is never treated as proof."""
    receipt_id: str
    obligation_id: str
    verifier: str
    result: Literal["passed", "failed"]
    artifact_hash: str
    checker_version: str | None = None
    axioms_used: tuple[str, ...] = ()


def _imports_and_calls(tree: ast.AST) -> tuple[tuple[str, ...], tuple[str, ...]]:
    imports: set[str] = set()
    calls: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.add(node.module)
        elif isinstance(node, ast.Call):
            target = node.func
            if isinstance(target, ast.Name):
                calls.add(target.id)
            elif isinstance(target, ast.Attribute):
                calls.add(target.attr)
    return tuple(sorted(imports)), tuple(sorted(calls))


def _signature(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    names = [arg.arg for arg in node.args.posonlyargs + node.args.args]
    if node.args.vararg:
        names.append("*" + node.args.vararg.arg)
    names.extend(arg.arg for arg in node.args.kwonlyargs)
    if node.args.kwarg:
        names.append("**" + node.args.kwarg.arg)
    return f"{node.name}({', '.join(names)})"


def index_python_repository(repo: Path, *, repo_name: str | None = None,
                            license_name: str | None = None) -> dict[str, Any]:
    """Index Python files into CodeAtoms and deterministic parser-derived edges."""
    repo = repo.resolve()
    repo_name = repo_name or repo.name
    atoms: list[CodeAtom] = []
    edges: list[GraphEdge] = []
    files = sorted(path for path in repo.rglob("*.py") if ".git" not in path.parts and ".gither" not in path.parts)
    for path in files:
        rel = path.relative_to(repo).as_posix()
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=rel)
        imports, calls = _imports_and_calls(tree)
        raw_hash = "sha256:" + hashlib.sha256(source.encode("utf-8")).hexdigest()
        ast_hash = "sha256:" + hashlib.sha256(_normalised_ast(source, rel).encode("utf-8")).hexdigest()
        base = {"raw_source_hash": raw_hash, "normalized_ast_hash": ast_hash, "repo": repo_name,
                "path": rel, "language": "python", "kind": "module", "symbol": None,
                "signature": None, "imports": imports, "calls": calls, "license": license_name}
        module = _make_atom(provenance={"parser": "python-ast"}, **base)
        atoms.append(module)
        for imported in imports:
            imported_id = canonical_hash({"repo": repo_name, "external_module": imported})
            edges.append(GraphEdge(module.atom_id, imported_id, "IMPORTS", "hard", ("python-ast",)))
        for node in tree.body:
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            kind = "class" if isinstance(node, ast.ClassDef) else "function"
            child_source = ast.get_source_segment(source, node) or ""
            child_tree = ast.Module(body=[node], type_ignores=[])
            child_imports, child_calls = _imports_and_calls(child_tree)
            child = {"raw_source_hash": "sha256:" + hashlib.sha256(child_source.encode("utf-8")).hexdigest(),
                     "normalized_ast_hash": "sha256:" + hashlib.sha256(ast.dump(child_tree, include_attributes=False).encode("utf-8")).hexdigest(),
                     "repo": repo_name, "path": rel, "language": "python", "kind": kind,
                     "symbol": node.name, "signature": _signature(node) if kind == "function" else None,
                     "imports": child_imports, "calls": child_calls, "license": license_name}
            atom = _make_atom(provenance={"parser": "python-ast", "line": node.lineno}, **child)
            atoms.append(atom)
            edges.append(GraphEdge(module.atom_id, atom.atom_id, "DEFINES", "hard", ("python-ast",)))
            for call in child_calls:
                call_id = canonical_hash({"repo": repo_name, "symbol_reference": call})
                edges.append(GraphEdge(atom.atom_id, call_id, "CALLS", "hard", ("python-ast",)))
    atom_payload = [asdict(atom) for atom in atoms]
    edge_payload = [{**asdict(edge), "edge_id": edge.identity()} for edge in edges]
    root = canonical_hash({"atoms": sorted(atom.atom_id for atom in atoms),
                           "edges": sorted(edge["edge_id"] for edge in edge_payload)})
    return {"schema": "gither.code-knowledge.v1", "repo": repo_name, "root": root,
            "atoms": atom_payload, "edges": edge_payload,
            "proof_obligations": [], "proof_receipts": []}


def merge_indices(*indices: dict[str, Any]) -> dict[str, Any]:
    """Combine independently generated per-repo indices into one content-addressed graph.

    Atom ids are already globally unique (identity includes ``repo`` + ``path`` +
    source hashes), so merging is a pure union of atoms/edges followed by
    recomputing ``root`` with the same formula ``index_python_repository`` uses.
    ``index_python_repository`` itself is untouched by this function.
    """
    if not indices:
        raise ValueError("merge_indices requires at least one index")
    atoms_by_id: dict[str, dict[str, Any]] = {}
    edges_by_id: dict[str, dict[str, Any]] = {}
    for index in indices:
        for atom in index.get("atoms", []):
            atoms_by_id.setdefault(atom["atom_id"], atom)
        for edge in index.get("edges", []):
            edges_by_id.setdefault(edge["edge_id"], edge)
    atoms = list(atoms_by_id.values())
    edges = list(edges_by_id.values())
    root = canonical_hash({"atoms": sorted(atoms_by_id),
                           "edges": sorted(edges_by_id)})
    return {"schema": "gither.code-knowledge.v1", "repo": "merged", "root": root,
            "atoms": atoms, "edges": edges,
            "proof_obligations": [], "proof_receipts": []}


def verify_index(index: dict[str, Any]) -> list[str]:
    """Return invariant failures; an empty list means the graph is self-consistent."""
    errors: list[str] = []
    atom_ids = {item["atom_id"] for item in index.get("atoms", [])}
    for atom in index.get("atoms", []):
        expected = canonical_hash({key: value for key, value in atom.items() if key not in {"atom_id", "provenance"}})
        if atom["atom_id"] != expected:
            errors.append(f"atom identity mismatch: {atom.get('path')}:{atom.get('symbol')}")
    for edge in index.get("edges", []):
        if edge.get("authority") not in {"hard", "curated", "learned"}:
            errors.append(f"invalid edge authority: {edge.get('authority')}")
        if edge.get("source") not in atom_ids:
            errors.append(f"edge source is not an atom: {edge.get('source')}")
    expected_root = canonical_hash({"atoms": sorted(atom_ids),
                                    "edges": sorted(edge["edge_id"] for edge in index.get("edges", []))})
    if index.get("root") != expected_root:
        errors.append("index root mismatch")
    return errors


def write_index(index: dict[str, Any], destination: Path) -> Path:
    """Write one reproducible graph plus individual content-addressed atom envelopes."""
    destination.mkdir(parents=True, exist_ok=True)
    objects = destination / "objects"
    objects.mkdir(exist_ok=True)
    for atom in index["atoms"]:
        (objects / f"{atom['atom_id'].split(':', 1)[1]}.json").write_text(
            json.dumps(atom, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    out = destination / "code-graph.json"
    out.write_text(json.dumps(index, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return out
