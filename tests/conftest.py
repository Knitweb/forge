"""Test-only path setup.

Adds the sibling knitweb source tree to sys.path when present, so
test_canonical.py can run its golden-vector check against the real
knitweb.core.canonical.cid() instead of only the hard-coded literal. This is
best-effort: if the sibling checkout is missing, knitweb.core stays
unimportable and the affected test skips instead of failing.
"""
import sys
from pathlib import Path

_KNITWEB_SRC = Path("/media/knight2/EDS2/projects/knitweb/src")
if _KNITWEB_SRC.is_dir() and str(_KNITWEB_SRC) not in sys.path:
    sys.path.insert(0, str(_KNITWEB_SRC))
