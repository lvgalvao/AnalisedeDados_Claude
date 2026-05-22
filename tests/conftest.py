"""Pytest config — garante que a raiz do projeto esteja no sys.path para imports do pacote `dashboard`."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
