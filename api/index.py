"""Vercel entrypoint alias.

Vercel's Flask preset loads ``wsgi.py`` at the project root. This file keeps
the ``/api/index.py`` path working too by re-exporting the same app.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from wsgi import app  # noqa: E402,F401
