"""REST and server-rendered exploration console for a verified Gither index."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from .retrieval import load_index, pattern_bundle, search, verify_bundle
from .auth import ChallengeAuth
from .knowledge import verify_index
from .journal import ReceiptJournal
from .receipts import Receipt


def create_app(index_path: Path) -> FastAPI:
    """Create a read-only console bound to one already verified index export."""
    app = FastAPI(title="Gither", version="0.2.0")
    templates = Jinja2Templates(directory=str(Path(__file__).with_name("templates")))
    auth = ChallengeAuth()
    journal = ReceiptJournal(index_path.parent / "receipts.jsonl")

    def index() -> dict[str, Any]:
        try:
            return load_index(index_path)
        except (OSError, ValueError) as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc

    @app.get("/healthz")
    def health() -> dict[str, str]:
        value = index()
        return {"status": "ok", "index_root": value["root"]}

    @app.post("/v1/auth/challenge")
    def auth_challenge(payload: dict[str, str]) -> dict[str, str | int]:
        actor = payload.get("actor_pub", "")
        if not actor:
            raise HTTPException(status_code=422, detail="actor_pub is required")
        return auth.issue(actor)

    @app.post("/v1/auth/verify")
    def auth_verify(payload: dict[str, str]) -> dict[str, str | int]:
        session = auth.verify(
            actor_pub=payload.get("actor_pub", ""), nonce=payload.get("nonce", ""),
            signature=payload.get("signature", ""),
        )
        if session is None:
            raise HTTPException(status_code=401, detail="invalid or expired challenge signature")
        return {"token": session.token, "actor_pub": session.actor_pub, "expires_at": session.expires_at}

    @app.get("/v1/search")
    def api_search(q: str = Query(min_length=1), limit: int = Query(default=10, ge=1, le=50),
                   language: str | None = None, license_name: str | None = Query(default=None, alias="license")) -> dict[str, Any]:
        value = index()
        return {"index_root": value["root"], "results": search(value, q, limit=limit, language=language, license_name=license_name)}

    @app.get("/v1/bundles/{atom_id}")
    def api_bundle(atom_id: str) -> dict[str, Any]:
        value = index()
        try:
            bundle = pattern_bundle(value, atom_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="unknown atom") from exc
        return bundle

    @app.get("/v1/bundles/{atom_id}/verify")
    def api_verify_bundle(atom_id: str) -> dict[str, Any]:
        value = index()
        try:
            bundle = pattern_bundle(value, atom_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="unknown atom") from exc
        return {"valid": verify_bundle(bundle, value), "bundle_id": bundle["bundle_id"], "index_root": value["root"]}

    @app.post("/v1/reviews")
    def submit_review(payload: dict[str, Any], request: Request) -> dict[str, str]:
        token = request.headers.get("authorization", "").removeprefix("Bearer ").strip()
        actor = auth.actor(token)
        if actor is None:
            raise HTTPException(status_code=401, detail="valid Pulse-key session required")
        try:
            receipt = Receipt.from_record(dict(payload.get("receipt", {})))
        except (ValueError, KeyError, TypeError) as exc:
            raise HTTPException(status_code=422, detail="invalid review receipt") from exc
        if receipt.kind != "review" or receipt.actor_pub != actor or receipt.index_root != index()["root"]:
            raise HTTPException(status_code=403, detail="review actor or index root mismatch")
        return {"receipt_cid": journal.append(receipt)}

    @app.get("/", response_class=HTMLResponse)
    def dashboard(request: Request) -> HTMLResponse:
        value = index()
        return templates.TemplateResponse(request, "dashboard.html", {
            "index": value, "atom_count": len(value.get("atoms", [])),
            "implementation_count": len(value.get("implementations", [])), "edge_count": len(value.get("edges", [])),
        })

    @app.get("/search", response_class=HTMLResponse)
    def search_page(request: Request, q: str = "") -> HTMLResponse:
        value = index()
        return templates.TemplateResponse(request, "search.html", {
            "index": value, "query": q, "results": search(value, q) if q else [],
        })

    @app.get("/partials/search", response_class=HTMLResponse)
    def search_partial(request: Request, q: str = "") -> HTMLResponse:
        value = index()
        return templates.TemplateResponse(request, "search-results.html", {
            "index": value, "query": q, "results": search(value, q) if q else [],
        })

    @app.get("/bundles/{atom_id}", response_class=HTMLResponse)
    def bundle_page(request: Request, atom_id: str) -> HTMLResponse:
        value = index()
        try:
            bundle = pattern_bundle(value, atom_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="unknown atom") from exc
        return templates.TemplateResponse(request, "bundle.html", {"index": value, "bundle": bundle})

    @app.get("/operations", response_class=HTMLResponse)
    def operations(request: Request) -> HTMLResponse:
        value = index()
        return templates.TemplateResponse(request, "operations.html", {
            "index": value, "valid": not bool(verify_index(value)),
        })

    @app.get("/review", response_class=HTMLResponse)
    def review(request: Request) -> HTMLResponse:
        value = index()
        return templates.TemplateResponse(request, "review.html", {
            "index": value, "receipts": journal.receipts(index_root=value["root"]),
        })

    return app
