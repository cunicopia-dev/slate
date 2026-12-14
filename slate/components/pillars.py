"""Functional: what something is, why it exists, what you can do with it.

A pillar can lead with one number worth seeing first (its "stat").

One card per pillar, side by side (two rows past four). Cards fill the region;
the type grows until the fullest card is nearly full, so a short page doesn't
float in white space and a dense one still fits.
"""
from __future__ import annotations

import math

from ..scene import Box, Rect, Text, line_h, text_height
from ..spec import Pillars
from ..themes import Theme


def place(c: Pillars, region: Box, t: Theme, u: float):
    n = len(c.items)
    cols = n if n <= 4 else math.ceil(n / 2)
    rows = math.ceil(n / cols)
    gap = 32 * u
    cw = (region.w - (cols - 1) * gap) / cols
    ch = (region.h - (rows - 1) * gap) / rows
    pad, bar = 36 * u, 6 * u
    inner = cw - 2 * pad

    def content_h(k: float, item) -> float:
        h = 0.0
        if item.stat:
            h += line_h(64 * u * k) + text_height(item.stat_label or "", inner, 17 * u * k) + 26 * u * k
        h += text_height(item.title, inner, 30 * u * k, True) + 14 * u * k
        if item.text:
            h += text_height(item.text, inner, 20 * u * k) + 18 * u * k
        for pt in item.points:
            h += text_height(pt, inner - 26 * u * k, 19 * u * k) + 10 * u * k
        return h

    room = ch - 2 * pad - bar
    k = 2.0
    while k > 0.7 and max(content_h(k, i) for i in c.items) > room * 0.97:
        k -= 0.05

    shapes, anchors = [], {}
    for idx, item in enumerate(c.items):
        r, col = divmod(idx, cols)
        x, y = region.x + col * (cw + gap), region.y + r * (ch + gap)
        shapes.append(Rect(x, y, cw, ch, fill=t.soft))
        shapes.append(Rect(x, y, cw, bar, fill=t.accent))
        ty = y + bar + pad
        if item.stat:
            big = Text(x + pad, ty, inner, item.stat, 64 * u * k, t.accent, bold=True)
            shapes.append(big)
            ty += big.h
            if item.stat_label:
                cap = Text(x + pad, ty, inner, item.stat_label, 17 * u * k, t.muted)
                shapes.append(cap)
                ty += cap.h
            ty += 26 * u * k
        title = Text(x + pad, ty, inner, item.title, 30 * u * k, t.title, bold=True)
        shapes.append(title)
        ty += title.h + 14 * u * k
        if item.text:
            body = Text(x + pad, ty, inner, item.text, 20 * u * k, t.text)
            shapes.append(body)
            ty += body.h + 18 * u * k
        for pt in item.points:
            size = 19 * u * k
            sq = 7 * u * k
            shapes.append(Rect(x + pad, ty + line_h(size) / 2 - sq / 2, sq, sq, fill=t.accent))
            line = Text(x + pad + 26 * u * k, ty, inner - 26 * u * k, pt, size, t.muted)
            shapes.append(line)
            ty += line.h + 10 * u * k
        anchors[item.id] = (x, y)
    return shapes, anchors, {"type scale": round(k, 2)}
