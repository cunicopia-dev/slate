"""Canvas: draw anything. The primitive under every other component.

The region is a grid (24 columns by 12 rows unless the spec says otherwise);
positions and sizes are in grid cells, fractions allowed. Colours and type
sizes come from the theme by name, so a hand-drawn page still looks like the
rest of the deck. Use it for big numbers, timelines, 2x2s, journeys, visual
metaphors: anything a fixed component would make generic.

  {"type": "canvas", "grid": [24, 12], "shapes": [
     {"kind": "text",   "at": [0, 0, 14], "text": "-13%", "size": "hero", "color": "accent", "bold": true},
     {"kind": "rect",   "at": [0, 6, 8, 3], "fill": "soft", "text": "Optional centred label"},
     {"kind": "circle", "at": [12, 6], "r": 0.5, "fill": "accent", "text": "A"},
     {"kind": "icon",   "at": [16, 6], "icon": "aws.lambda", "size": 64, "label": "Solver"},
     {"kind": "line",   "from": [2, 10], "to": [20, 10], "arrow": true},
     {"kind": "line",   "from": "box1", "to": "box2", "dashed": true},
     {"kind": "badge",  "at": [1, 1], "n": 1}]}
"""
from __future__ import annotations

from ..scene import Badge, Box, Circle, Icon, Line, Rect, Text
from ..spec import Canvas, SpecError
from ..themes import Theme

SIZES = {"hero": 150, "display": 84, "title": 48, "heading": 32, "body": 23, "caption": 18, "small": 15}


def colour(name: str | None, t: Theme, default: str) -> str:
    if not name:
        return default
    named = {"accent": t.accent, "text": t.text, "title": t.title, "muted": t.muted, "soft": t.soft,
             "rule": t.rule, "edge": t.edge, "background": t.background, "white": "#FFFFFF", "none": "none"}
    return named.get(name, name)


def place(c: Canvas, region: Box, t: Theme, u: float):
    cols, rows = c.grid
    gx, gy = region.w / cols, region.h / rows
    X = lambda v: region.x + v * gx  # noqa: E731
    Y = lambda v: region.y + v * gy  # noqa: E731
    size = lambda v, d: (SIZES.get(v, d) if isinstance(v, str) or v is None else v) * u  # noqa: E731

    shapes, anchors, boxes = [], {}, {}
    for i, s in enumerate(c.shapes):
        kind, at = s.get("kind"), s.get("at", [0, 0])
        sid = s.get("id")
        if kind == "rect":
            x, y, w, h = X(at[0]), Y(at[1]), at[2] * gx, at[3] * gy
            shapes.append(Rect(x, y, w, h, fill=colour(s.get("fill"), t, t.soft), stroke=colour(s.get("stroke"), t, "none"),
                               stroke_w=s.get("stroke_width", 1.5), dashed=s.get("dashed", False), radius=s.get("radius", 0) * u,
                               id=sid, label=s.get("text"), sublabel=s.get("subtext"),
                               label_size=size(s.get("size"), 23), sub_size=size("caption", 18),
                               label_color=colour(s.get("color"), t, t.text), sub_color=t.muted))
            boxes[sid] = Box(x, y, w, h)
        elif kind == "text":
            x, y = X(at[0]), Y(at[1])
            w = at[2] * gx if len(at) > 2 else region.right - x
            txt = Text(x, y, w, s["text"], size(s.get("size"), 23), colour(s.get("color"), t, t.text),
                       bold=s.get("bold", False), align=s.get("align", "left"))
            shapes.append(txt)
            boxes[sid] = Box(x, y, w, txt.h)
        elif kind == "circle":
            r = s.get("r", 0.5) * min(gx, gy)
            cx, cy = X(at[0]), Y(at[1])
            shapes.append(Circle(cx, cy, r, colour(s.get("fill"), t, t.accent), colour(s.get("stroke"), t, "none"),
                                 s.get("stroke_width", 1.5), s.get("text"), size(s.get("size"), 18),
                                 colour(s.get("color"), t, "#FFFFFF"), sid))
            boxes[sid] = Box(cx - r, cy - r, 2 * r, 2 * r)
        elif kind == "icon":
            px = s.get("size", 64) * u
            x, y = X(at[0]), Y(at[1])
            shapes.append(Icon(x, y, px, s["icon"], id=sid, label=s.get("label"), sublabel=s.get("sublabel"),
                               label_size=size(s.get("label_size"), 17), sub_size=15 * u,
                               label_color=t.text, sub_color=t.muted, label_w=max(px * 2.5, 160 * u)))
            boxes[sid] = Box(x, y, px, px)
        elif kind == "line":
            def end(v, toward):
                if isinstance(v, str):
                    if v not in boxes:
                        raise SpecError(f"canvas line refers to '{v}', which isn't drawn before it")
                    b = boxes[v]
                    cx, cy = b.x + b.w / 2, b.y + b.h / 2
                    dx, dy = toward[0] - cx, toward[1] - cy
                    if abs(dx) * b.h >= abs(dy) * b.w:   # leave through the side facing the other end
                        return (b.right if dx > 0 else b.x, cy)
                    return (cx, b.bottom if dy > 0 else b.y)
                return (X(v[0]), Y(v[1]))
            raw_from, raw_to = s["from"], s["to"]
            centre = lambda v: ((boxes[v].x + boxes[v].w / 2, boxes[v].y + boxes[v].h / 2) if isinstance(v, str)  # noqa: E731
                                else (X(v[0]), Y(v[1])))
            via = [(X(p[0]), Y(p[1])) for p in s.get("via", [])]
            a = end(raw_from, via[0] if via else centre(raw_to))
            b = end(raw_to, via[-1] if via else centre(raw_from))
            shapes.append(Line([a, *via, b], colour(s.get("color"), t, t.edge), s.get("width", 2) * u,
                               s.get("dashed", False), s.get("arrow", True), s.get("text"),
                               None, size("caption", 18)))
            if s.get("text"):
                shapes[-1].label_at = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - 14 * u)
        elif kind == "badge":
            shapes.append(Badge(X(at[0]), Y(at[1]), s["n"], colour(s.get("color"), t, t.badge), 17 * u))
            boxes[sid] = Box(X(at[0]), Y(at[1]), 0, 0)
        else:
            raise SpecError(f"canvas shape {i + 1}: unknown kind '{kind}' (rect, text, circle, icon, line, badge)")
        if sid:
            b = boxes[sid]
            anchors[sid] = (b.x, b.y)
    return shapes, anchors, {"shapes": len(c.shapes)}
