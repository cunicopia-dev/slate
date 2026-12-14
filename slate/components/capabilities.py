"""Hybrid: each thing you can do, and the systems that make it work.

A row per capability: what it is in plain words on the left, the official
icons of what delivers it on the right. Rows share the region's height and
the type grows to fill them.
"""
from __future__ import annotations

from ..scene import Box, Icon, Line, Rect, Text, line_h, text_height
from ..spec import Capabilities
from ..themes import Theme


def place(c: Capabilities, region: Box, t: Theme, u: float):
    head = line_h(17 * u) + 18 * u
    n = len(c.rows)
    rh = (region.h - head) / n
    left_w = region.w * 0.44
    arrow_w = 90 * u
    right_x = region.x + left_w + arrow_w
    right_w = region.right - right_x
    pad = 22 * u

    def need(k: float, row) -> float:
        h_text = text_height(row.title, left_w - 2 * pad, 26 * u * k, True) + 8 * u * k
        if row.text:
            h_text += text_height(row.text, left_w - 2 * pad, 18 * u * k)
        icon = 56 * u * k
        h_sys = icon + 8 * u + 2 * line_h(15 * u * k)
        fits = len(row.systems) * max(130 * u * k, icon + 40 * u) <= right_w
        return max(h_text, h_sys) if fits else 1e9

    k = 1.6
    while k > 0.6 and max(need(k, r) for r in c.rows) > rh - 2 * pad:
        k -= 0.05

    most = max(len(r.systems) for r in c.rows) or 1
    shapes, anchors = [], {}
    hs = 17 * u
    shapes.append(Text(region.x, region.y, left_w, c.left, hs, t.muted, bold=True))
    shapes.append(Text(right_x, region.y, right_w, c.right, hs, t.muted, bold=True))
    shapes.append(Rect(region.x, region.y + head - 8 * u, region.w, 2 * u, fill=t.title))
    for i, row in enumerate(c.rows):
        y = region.y + head + i * rh
        if i:
            shapes.append(Rect(region.x, y, region.w, 1, fill=t.rule))
        title = Text(region.x + pad, y + pad, left_w - 2 * pad, row.title, 26 * u * k, t.title, bold=True)
        shapes.append(title)
        if row.text:
            shapes.append(Text(region.x + pad, y + pad + title.h + 8 * u * k, left_w - 2 * pad, row.text, 18 * u * k, t.text))
        mid = y + rh / 2
        shapes.append(Line([(region.x + left_w, mid), (right_x - 18 * u, mid)], t.muted, 1.5 * u, arrow=True))
        icon = 56 * u * k
        per = min(right_w / most, 300 * u)  # systems spread across the column, aligned row to row
        sy = y + (rh - (icon + 8 * u + line_h(15 * u * k))) / 2
        for j, sys in enumerate(row.systems):
            cx = right_x + j * per + per / 2
            shapes.append(Icon(cx - icon / 2, sy, icon, sys.icon, label=sys.label, label_size=15 * u * k,
                               label_color=t.text, label_w=per - 10 * u))
        anchors[row.id] = (region.x, y + pad)
    return shapes, anchors, {"type scale": round(k, 2)}
