from gither import runstate


def test_checkpoint_is_resumable(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path))
    runstate.checkpoint("index", {"root": "sha256:x"})
    assert runstate.load_state()["checkpoints"]["index"]["root"] == "sha256:x"
