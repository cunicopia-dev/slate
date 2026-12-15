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

Drawn objects, for pages that show a thing instead of naming it:

     {"kind": "glyph", "at": [4, 5], "name": "envelope", "size": 110,      at is the centre
      "label": "The tool runs", "sublabel": "the email goes out", "glow": "accent"}
     {"kind": "chain", "id": "ledger", "at": [0, 9], "links": 10, "size": 62,    at: left end, centreline
      "labels": ["call", "result"], "captions": [...], "broken": [4], "lit": [9], "ghost": [10],
      "vertical": false}                    a line can join "ledger.3", the fourth link
     {"kind": "halo", "at": [12, 6], "r": [6, 3], "color": "danger", "opacity": 0.22}

Text takes `font` (display, body, mono), `style` (label, code, claim), `weight`,
`italic`, and markup: *emphasis*, **strong**, `code`, !!alarm!!. A rect takes
`radius: "pill"`, `stroke: "metal"` and `glow`. A line takes `curve`, `bend`,
`glow` and `dash`. Colours: accent, danger, ink, text, muted, dim, surface,
line, metal, or any hex.
"""
from __future__ import annotations

import math
import random

from ..scene import Badge, Box, Circle, Glyph, Halo, Icon, Line, Path, Rect, Text
from ..spec import Canvas, SpecError
from ..themes import Theme

SIZES = {"hero": 150, "claim": 92, "display": 84, "title": 48, "heading": 32, "body": 23, "caption": 18,
         "label": 16, "small": 15}


def colour(name: str | None, t: Theme, default: str) -> str:
    if name == "metal":
        return t.metal[1]
    return t.colour(name, default)


def _rich(t: Theme, **kw) -> dict:
    """Markup colours for a text in this theme."""
    return dict(markup=True, em=t.accent, strong=t.ink or t.title, alarm=t.danger,
                code_family=t.mono or "", code_color=t.ink or t.title) | kw


def text_shape(s: dict, x: float, y: float, w: float, t: Theme, size, default_size: float = 23) -> Text:
    style = s.get("style")
    font = s.get("font") or {"label": "mono", "code": "mono", "claim": "display"}.get(style, "body")
    fam = t.family(font) if t.editorial or s.get("font") or style else ""
    if not t.editorial and not s.get("font") and not style:
        fam = ""
    preset = {"label": dict(color="accent", size=16, weight=500, tracking=2.5, upper=True),
              "code": dict(color="text", size=18, weight=500),
              "claim": dict(color="ink", size=92)}.get(style, {})
    sz = size(s.get("size", preset.get("size")), default_size)
    k = sz / max(size("body", 23), 1)
    return Text(x, y, w, s["text"], sz, colour(s.get("color", preset.get("color")), t, t.text),
                bold=s.get("bold", False), align=s.get("align", "left"), family=fam,
                weight=s.get("weight", preset.get("weight", 0)), italic=s.get("italic", False),
                tracking=s.get("tracking", preset.get("tracking", 0)) * k, upper=s.get("upper", preset.get("upper", False)),
                leading=s.get("leading", 1.04 if font == "display" else 1.45 if t.editorial and font == "body" else 1.32),
                **_rich(t, em_italic=(font == "display")))


def chain(s: dict, X, Y, t: Theme, u: float, rnd: random.Random):
    """Links of drawn metal along a line; returns shapes, its box and each link's box."""
    n = s.get("links", 6)
    h = s.get("size", 62) * u
    L = h * 2.4
    pitch = s.get("pitch", 0) * u or L + h * 0.58
    vertical = s.get("vertical", False)
    x0, y0 = X(s["at"][0]), Y(s["at"][1])
    sw, cw = h * 0.19, h * 0.15
    broken, lit, ghost = set(s.get("broken", [])), set(s.get("lit", [])), set(s.get("ghost", []))
    labels, captions = s.get("labels", []), s.get("captions", [])
    shapes, links = [], []

    def link_box(i):
        if vertical:
            return Box(x0 - h / 2, y0 + pitch * i, h, L)
        return Box(x0 + pitch * i, y0 - h / 2, L, h)

    for i in range(n - 1):   # connectors behind the links
        if i in ghost or i + 1 in ghost:
            continue
        a, b = link_box(i), link_box(i + 1)
        if vertical:
            y1, y2 = a.bottom - h * 0.58, b.y + h * 0.58
            shapes.append(Rect(x0 - h * 0.24, y1, h * 0.48, y2 - y1, stroke=t.metal[1], stroke_w=cw,
                               radius=h * 0.24, paint=t.metal, opacity=0.5))
        else:
            x1, x2 = a.right - h * 0.58, b.x + h * 0.58
            shapes.append(Rect(x1, y0 - h * 0.24, x2 - x1, h * 0.48, stroke=t.metal[1], stroke_w=cw,
                               radius=h * 0.24, paint=t.metal, opacity=0.5))
    for i in range(n):
        b = link_box(i)
        links.append(b)
        r = min(b.w, b.h) / 2
        if i in broken:
            cx, cy = b.x + b.w / 2, b.y + b.h / 2
            g = h * 0.12
            if vertical:
                top = f"M{b.x:.1f},{cy - g:.1f} L{b.x:.1f},{b.y + r:.1f} A{r:.1f},{r:.1f} 0 0 1 {b.right:.1f},{b.y + r:.1f} L{b.right:.1f},{cy - g:.1f}"
                bot = f"M{b.x:.1f},{cy + g:.1f} L{b.x:.1f},{b.bottom - r:.1f} A{r:.1f},{r:.1f} 0 0 0 {b.right:.1f},{b.bottom - r:.1f} L{b.right:.1f},{cy + g:.1f}"
                tr = (f"translate({h * 0.2:.1f},{-h * 0.3:.1f}) rotate(-9 {cx:.1f} {cy:.1f})",
                      f"translate({-h * 0.15:.1f},{h * 0.3:.1f}) rotate(8 {cx:.1f} {cy:.1f})")
            else:
                top = f"M{cx - g:.1f},{b.y:.1f} L{b.x + r:.1f},{b.y:.1f} A{r:.1f},{r:.1f} 0 0 0 {b.x + r:.1f},{b.bottom:.1f} L{cx - g:.1f},{b.bottom:.1f}"
                bot = f"M{cx + g:.1f},{b.y:.1f} L{b.right - r:.1f},{b.y:.1f} A{r:.1f},{r:.1f} 0 0 1 {b.right - r:.1f},{b.bottom:.1f} L{cx + g:.1f},{b.bottom:.1f}"
                tr = (f"translate({-h * 0.3:.1f},{h * 0.15:.1f}) rotate(-9 {cx:.1f} {cy:.1f})",
                      f"translate({h * 0.3:.1f},{-h * 0.1:.1f}) rotate(8 {cx:.1f} {cy:.1f})")
            bb = (b.x - h, b.y - h, b.w + 2 * h, b.h + 2 * h)
            shapes.append(Halo(cx, cy, L * 1.4, h * 2.6, t.danger, 0.2))
            shapes += [Path(top, t.danger, sw, transform=tr[0], glow=t.danger, bbox=bb),
                       Path(bot, t.danger, sw, transform=tr[1], glow=t.danger, bbox=bb)]
            for k in range(8):
                ang = rnd.uniform(-1.1, 1.1) + (0 if k % 2 else math.pi) + (math.pi / 2 if vertical else 0)
                r1 = rnd.uniform(0.35, 0.6) * h
                r2 = r1 + rnd.uniform(0.3, 0.8) * h
                shapes.append(Path(f"M{cx + r1 * math.cos(ang):.1f},{cy + r1 * math.sin(ang):.1f} "
                                   f"L{cx + r2 * math.cos(ang):.1f},{cy + r2 * math.sin(ang):.1f}",
                                   "#FFB199" if t.background < "#8" else t.danger, max(1.5, h * 0.045), bbox=bb))
        elif i in ghost:
            shapes.append(Rect(b.x, b.y, b.w, b.h, stroke=t.dim, stroke_w=sw * 0.8, radius=r, dashed=False))
            shapes[-1].opacity = 0.6
        else:
            shapes.append(Rect(b.x, b.y, b.w, b.h, stroke=t.accent if i in lit else t.metal[1], stroke_w=sw, radius=r,
                               paint=None if i in lit else t.metal, glow=t.accent if i in lit else None))
    mono = t.mono or ""
    for i, b in enumerate(links):
        tone = t.danger if i in broken else t.accent if i in lit else t.muted
        for j, (items, below) in enumerate(((labels, True), (captions, False))):
            if i >= len(items) or not items[i]:
                continue
            size = 16 * u * max(1, h / (62 * u)) ** 0.5
            if vertical:
                tx = Text(b.right + h * 0.5, 0, 420 * u, items[i], size, tone, family=mono, **_rich(t))
                tx.y = b.y + b.h / 2 - tx.h / 2
                if not below:
                    tx.x, tx.align = b.x - h * 0.5 - 420 * u, "right"
            else:
                tx = Text(b.x + b.w / 2 - pitch / 2, 0, pitch, items[i], size, tone, family=mono, align="center", **_rich(t))
                tx.y = b.bottom + h * 0.4 if below else b.y - h * 0.4 - tx.h
            shapes.append(tx)
    first, last = links[0], links[-1]
    box = Box(first.x, first.y, last.right - first.x, last.bottom - first.y)
    return shapes, box, links


def place(c: Canvas, region: Box, t: Theme, u: float):
    if c.grid == "px":
        gx = gy = u
    else:
        cols, rows = c.grid
        gx, gy = region.w / cols, region.h / rows
    X = lambda v: region.x + v * gx  # noqa: E731
    Y = lambda v: region.y + v * gy  # noqa: E731
    size = lambda v, d: (SIZES.get(v, d) if isinstance(v, str) or v is None else v) * u  # noqa: E731
    rnd = random.Random(11)

    def glow_of(s, fallback):
        g = s.get("glow")
        return None if not g else colour(fallback if g is True else g, t, t.accent)

    shapes, anchors, boxes = [], {}, {}
    for i, s in enumerate(c.shapes):
        kind, at = s.get("kind"), s.get("at", [0, 0])
        sid = s.get("id")
        if kind == "rect":
            x, y, w, h = X(at[0]), Y(at[1]), at[2] * gx, at[3] * gy
            radius = h / 2 if s.get("radius") == "pill" else s.get("radius", 0) * u
            metal = s.get("stroke") == "metal"
            editorial_label = t.editorial and s.get("text")
            stroke = colour(s.get("stroke"), t, "none")
            shapes.append(Rect(x, y, w, h, fill=colour(s.get("fill"), t, t.soft), stroke=stroke,
                               stroke_w=s.get("stroke_width", 1.5) * (u if t.editorial else 1), dashed=s.get("dashed", False),
                               radius=radius, id=sid, label=None if editorial_label else s.get("text"),
                               sublabel=None if editorial_label else s.get("subtext"),
                               label_size=size(s.get("size"), 23), sub_size=size("caption", 18),
                               label_color=colour(s.get("color"), t, t.text), sub_color=t.muted,
                               glow=glow_of(s, s.get("stroke") or "accent"), paint=t.metal if metal else None))
            if editorial_label:
                inner = w - 2 * max(22 * u, radius * 0.3)
                head = text_shape({"text": s["text"], "size": s.get("size", 26), "weight": 600, "color": s.get("color", "ink"),
                                   "align": "center"}, x + (w - inner) / 2, 0, inner, t, size)
                parts = [head]
                if s.get("subtext"):
                    parts.append(text_shape({"text": s["subtext"], "font": "mono", "size": 17,
                                             "color": s.get("subcolor", "accent" if s.get("glow") else "muted"),
                                             "align": "center"}, x + (w - inner) / 2, 0, inner, t, size))
                total = sum(p.h for p in parts) + 4 * u * (len(parts) - 1)
                yy = y + (h - total) / 2
                for p in parts:
                    p.y = yy
                    yy += p.h + 4 * u
                shapes += parts
            boxes[sid] = Box(x, y, w, h)
        elif kind == "text":
            x, y = X(at[0]), Y(at[1])
            w = at[2] * gx if len(at) > 2 else region.right - x
            if t.editorial or s.get("font") or s.get("style"):
                txt = text_shape(s, x, y, w, t, size)
            else:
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
        elif kind == "glyph":
            px = s.get("size", 110) * u
            cx, cy = X(at[0]), Y(at[1])
            x, y = cx - px / 2, cy - px / 2
            col = colour(s.get("color", "metal"), t, t.metal[1])
            shapes.append(Glyph(x, y, px, s["name"], col, colour(s.get("fill", "surface"), t, t.soft),
                                colour(s.get("accent", "accent"), t, t.accent), sid, glow_of(s, s.get("color") or "accent")))
            lw = max(px * 2.4, s.get("label_width", 330) * u)
            ly = y + px + 18 * u
            if s.get("label"):
                lab = text_shape({"text": s["label"], "size": s.get("label_size", 26), "weight": 600, "color": "ink",
                                  "align": "center"}, cx - lw / 2, ly, lw, t, size)
                shapes.append(lab)
                ly += lab.h + 2 * u
            if s.get("sublabel"):
                shapes.append(text_shape({"text": s["sublabel"], "font": "mono", "size": 17, "color": "muted",
                                          "align": "center"}, cx - lw / 2, ly, lw, t, size))
            boxes[sid] = Box(x, y, px, px)
        elif kind == "chain":
            parts, box, links = chain(s, X, Y, t, u, rnd)
            shapes += parts
            boxes[sid] = box
            if sid:
                for k, b in enumerate(links):
                    boxes[f"{sid}.{k}"] = b
        elif kind == "halo":
            r = s.get("r", [4, 2])
            shapes.insert(0, Halo(X(at[0]), Y(at[1]), r[0] * gx, r[1] * gy, colour(s.get("color", "accent"), t, t.accent),
                                  s.get("opacity", 0.2)))
            boxes[sid] = Box(X(at[0]), Y(at[1]), 0, 0)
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
            curve = s.get("curve", False)
            if s.get("bend") and not via:
                mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
                dx, dy = b[0] - a[0], b[1] - a[1]
                via = [(mx - dy * s["bend"], my + dx * s["bend"])]
                curve = True
            col = colour(s.get("color"), t, t.edge)
            width = s.get("width", 3 if t.editorial else 2) * u
            line = Line([a, *via, b], col, width, s.get("dashed", False), s.get("arrow", True), s.get("text"),
                        None, size("caption", 18), curve=curve, glow=glow_of(s, s.get("color") or "accent"),
                        dash=s.get("dash"))
            if t.editorial:
                line.label_bg, line.label_family = "none", t.mono
                line.label_color = col if s.get("color") not in (None, "line", "edge") else t.muted
                line.label_size = size(s.get("size", "label"), 16)
            shapes.append(line)
            if s.get("text"):
                pts = line.points
                k = len(pts) // 2
                p1, p2 = (pts[k - 1], pts[k]) if len(pts) % 2 == 0 else (pts[k], pts[k])
                lx, ly = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
                off = s.get("text_offset", [0, -22 if t.editorial else -14])
                line.label_at = (lx + off[0] * u, ly + off[1] * u)
        elif kind == "badge":
            ring = t.background if t.editorial else "#FFFFFF"
            shapes.append(Badge(X(at[0]), Y(at[1]), s["n"], colour(s.get("color"), t, t.badge), 17 * u, ring,
                                t.background if t.editorial else "#FFFFFF", t.mono if t.editorial else ""))
            boxes[sid] = Box(X(at[0]), Y(at[1]), 0, 0)
        else:
            raise SpecError(f"canvas shape {i + 1}: unknown kind '{kind}' "
                            "(rect, text, circle, icon, line, badge, glyph, chain, halo)")
        if sid:
            b = boxes[sid]
            anchors[sid] = (b.x, b.y)
    return shapes, anchors, {"shapes": len(c.shapes)}
