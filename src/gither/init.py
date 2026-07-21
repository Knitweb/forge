"""Bootstrap the local metadata required by a Gither-managed Git repository."""

from __future__ import annotations

import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path


def _git_root(repo_path: Path) -> Path:
    """Resolve the Git worktree root and reject non-Git directories."""
    candidate = repo_path.expanduser().resolve()
    result = subprocess.run(
        ["git", "-C", str(candidate), "rev-parse", "--show-toplevel"],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise ValueError(f"not a Git repository: {candidate}")
    return Path(result.stdout.strip()).resolve()


def initialize_repository(repo_path: Path, name: str | None = None) -> dict[str, str]:
    """Create `.gither/config.json` and the versioned change-note directory.

    The operation is idempotent: an existing config is preserved, which keeps
    agent reruns from silently replacing repository identity or policy.
    """
    root = _git_root(repo_path)
    metadata = root / ".gither"
    changes = metadata / "changes"
    config_path = metadata / "config.json"
    metadata.mkdir(exist_ok=True)
    changes.mkdir(exist_ok=True)

    if config_path.exists():
        config = json.loads(config_path.read_text(encoding="utf-8"))
    else:
        config = {
            "schema": "gither.repository.v1",
            "name": name or root.name,
            "authority": "gither-local",
            "git_object_store": True,
            "review_required_before_mirror": True,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        config_path.write_text(
            f"{json.dumps(config, indent=2, sort_keys=True)}\n",
            encoding="utf-8",
        )

    return {"repo": str(root), "config": str(config_path), "changes": str(changes)}
