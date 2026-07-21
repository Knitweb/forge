from pathlib import Path

import pytest

from gither.init import initialize_repository


def test_initialize_repository_is_idempotent(tmp_path: Path) -> None:
    (tmp_path / ".git").mkdir()
    # A lightweight fake Git executable is not appropriate here; use the
    # repository itself so the test exercises the real Git root resolution.
    import subprocess

    subprocess.run(["git", "-C", str(tmp_path), "init", "-q"], check=True)
    first = initialize_repository(tmp_path, name="demo")
    config_before = Path(first["config"]).read_text(encoding="utf-8")
    second = initialize_repository(tmp_path, name="changed-name")

    assert first == second
    assert Path(second["config"]).read_text(encoding="utf-8") == config_before
    assert Path(second["changes"]).is_dir()


def test_initialize_repository_rejects_non_git_directory(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="not a Git repository"):
        initialize_repository(tmp_path)
