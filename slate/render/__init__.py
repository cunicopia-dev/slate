"""Renderers turn a laid-out page into a file. Each one draws every component type."""
from __future__ import annotations

import base64
from functools import lru_cache

from ..catalog import resolve

MARGIN = 32
HEADER = 64  # title + subtitle band when a page has a title


@lru_cache(maxsize=512)
def icon_b64(icon_id: str) -> str:
    return base64.b64encode(resolve(icon_id).read_bytes()).decode()
