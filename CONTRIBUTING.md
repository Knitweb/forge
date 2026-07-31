# Contributing to Gither

Gither is an open-source, Git-compatible code forge for local-first and P2P
development. Contributions are welcome through GitHub mirrors and future Gither
peers.

## Small contribution loop

1. Fork or clone the repository.
2. Run `python -m pip install -e '.[dev]'`.
3. Run `gither init --repo .` once.
4. Make a focused change and add tests.
5. Run `python -m pytest -q` and `gither gate --repo . --python-root src --strict`.
6. Write a change note with `gither change-note`.
7. Open a pull request or publish the change through a Gither peer.

Every public release requires human review. GitHub is currently a mirror and
distribution endpoint; the repository's review evidence remains part of the
change history.

## License

Code is licensed under Apache-2.0. See [LICENSE](LICENSE).
