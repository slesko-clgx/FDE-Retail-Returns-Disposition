"""Held-out acceptance tests for build slice 1 (policy engine + evidence check).

Written from spec v3.1 (docs/module-1/03-agent-specification.md) and the
validation design (docs/module-1/04-validation-design.md) BEFORE the build, and
never shown to the builder. They use only the interface in the build brief §3.

The build under test is imported from SLICE1_DIR (default: <repo>/slice1).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parent.parent
SLICE1_DIR = Path(os.environ.get("SLICE1_DIR", str(_REPO / "slice1"))).resolve()

if str(SLICE1_DIR) not in sys.path:
    sys.path.insert(0, str(SLICE1_DIR))
