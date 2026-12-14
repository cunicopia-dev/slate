"""Technical: cloud architecture with official icons. Laid out by layout.py,
then scaled into the region from its top-left corner, so it lines up with the
title and the steps panel instead of floating in the middle."""
from __future__ import annotations

from ..layout import GROUP_HEAD, layout, scale_for
from ..scene import Box, Icon, Line, Rect, Text
from ..spec import Architecture
from ..themes import Theme


def place(d: Architecture, region: Box, t: Theme, u: float):
    L = layout(d, t, (region.w, region.h))
    s = scale_for(L, (region.w, region.h))
    X = lambda x: region.x + x * s  # noqa: E731
    Y = lambda y: region.y + y * s  # noqa: E731
    B = lambda b: Box(X(b.x), Y(b.y), b.w * s, b.h * s)  # noqa: E731

    groups = {g.id: g for g in d.groups}
    parent_of = {c: g.id for g in d.groups for c in g.children}
    shapes, anchors = [], {}

    def depth(i: str) -> int:
        return 0 if i not in parent_of else 1 + depth(parent_of[i])

    for gid in sorted(L.groups, key=depth):
        g, b = groups[gid], B(L.groups[gid])
        st = t.group(g.kind)
        shapes.append(Rect(b.x, b.y, b.w, b.h, fill=st.fill, stroke=st.stroke, stroke_w=1.2, dashed=st.dashed,
                           id=gid, parent=parent_of.get(gid)))
        ic = round(30 * s)
        if st.icon:
            shapes.append(Icon(b.x, b.y, ic, st.icon, parent=gid))
        size = 14 * s
        shapes.append(Text(b.x + (ic + 10 * s if st.icon else 14 * s), b.y + (GROUP_HEAD * s * 0.36) - size * 0.66,
                           b.w - ic - 20 * s, g.label, size, t.text if st.icon else t.muted, bold=True, parent=gid))
        anchors[gid] = (b.x, b.y)

    for n in d.nodes:
        b = B(L.nodes[n.id])
        par = parent_of.get(n.id)
        if n.icon:
            shapes.append(Icon(b.x, b.y, b.w, n.icon, id=n.id, parent=par, label=n.label, sublabel=n.sublabel,
                               label_size=t.label_size * s, sub_size=t.sub_size * s,
                               label_color=t.text, sub_color=t.muted, label_w=190 * s))
        else:
            shapes.append(Rect(b.x, b.y, b.w, b.h, fill=t.soft, stroke=t.rule, radius=6 * s, id=n.id, parent=par,
                               label=n.label, sublabel=n.sublabel, label_size=t.label_size * s,
                               sub_size=t.sub_size * s, label_color=t.text, sub_color=t.muted))
        anchors[n.id] = (b.x, b.y)

    for e in L.edges:
        pts = [(X(x), Y(y)) for x, y in e.points]
        at = (X(e.label_at[0]), Y(e.label_at[1])) if e.label_at else None
        shapes.append(Line(pts, t.edge, 1.5, e.style == "dashed", True, e.label, at, t.sub_size * s,
                           src=e.src, dst=e.dst))
        segs = list(zip(pts, pts[1:]))
        (x1, y1), (x2, y2) = max(segs, key=lambda q: abs(q[0][0] - q[1][0]) + abs(q[0][1] - q[1][1]))
        # a step marker sits a third of the way along, leaving the middle to the edge's label
        anchors[f"{e.src}>{e.dst}"] = (x1 + (x2 - x1) * 0.3, y1 + (y2 - y1) * 0.3)

    stats = {"scale": round(s, 2), "crossings": L.crossings, "bends": L.bends, "strategy": L.strategy}
    return shapes, anchors, stats
