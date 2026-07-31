"""MCP tools backed by the exact same verified index as REST and the web UI."""
from __future__ import annotations

from pathlib import Path

from mcp.server.fastmcp import FastMCP

from .retrieval import load_index, pattern_bundle, search, verify_bundle


def create_mcp(index_path: Path) -> FastMCP:
    server = FastMCP(
        "gither",
        instructions="Search verified Gither CodeAtoms. Vector-like candidates are never facts; cite bundle and index root.",
    )

    @server.tool()
    def search_code(query: str, limit: int = 10) -> dict:
        """Find lexical candidates in the current verified Gither index."""
        index = load_index(index_path)
        return {"index_root": index["root"], "results": search(index, query, limit=limit)}

    @server.tool()
    def get_pattern_bundle(atom_id: str) -> dict:
        """Return a citation-first atom bundle and its local graph neighbourhood."""
        return pattern_bundle(load_index(index_path), atom_id)

    @server.tool()
    def verify_pattern_bundle(atom_id: str) -> dict:
        """Verify the pattern bundle against the current content-addressed index."""
        index = load_index(index_path)
        bundle = pattern_bundle(index, atom_id)
        return {"valid": verify_bundle(bundle, index), "bundle_id": bundle["bundle_id"], "index_root": index["root"]}

    return server
