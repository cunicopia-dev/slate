"""Renderers draw a Scene. They know shapes, not components."""
from __future__ import annotations

import base64
from functools import lru_cache

from ..catalog import resolve


@lru_cache(maxsize=512)
def icon_b64(icon_id: str) -> str:
    return base64.b64encode(resolve(icon_id).read_bytes()).decode()
