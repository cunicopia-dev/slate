"""Pages are composed on a grid, then components fill their region.

  ┌──────────────────────────────────────────────┐
  │ Title                                        │  title band: full width, stands alone
  │ Subtitle                                     │
  │                                              │
  │ ┌──────────────────────────────┐ ┌─────────┐ │  body: the component's region and the
  │ │ component                    │ │ 1 step  │ │  steps panel share one top edge; the
  │ │                              │ │ 2 step  │ │  region's left edge is the title's
  │ │                              │ └─────────┘ │
  │ └──────────────────────────────┘             │
  └──────────────────────────────────────────────┘

Sizes scale with the canvas width, so 1280x720 and 1920x1080 read the same.
"""
from __future__ import annotations

import re

from .scene import Badge, Box, Halo, Line, Rect, Scene, Text, line_h
from .spec import Architecture, Canvas, Capabilities, Page, Pillars
from .themes import Theme

SIZES = {
    "1920x1080": (1920, 1080), "16:9": (1920, 1080), "1280x720": (1280, 720),
    "4:3": (1600, 1200), "a4": (1754, 1240), "letter": (1650, 1275),
}


def parse_size(size: str | None) -> tuple[int, int]:
    size = (size or "1920x1080").lower()
    if size in SIZES:
        return SIZES[size]
    m = re.fullmatch(r"(\d+)x(\d+)", size)
    if not m:
        raise ValueError(f"unknown size '{size}'; use {', '.join(SIZES)} or WxH")
    return int(m[1]), int(m[2])


class Grid:
    """The page's measurements, all derived from the canvas width."""

    def __init__(self, w: int, h: int, p: Page) -> None:
        u = w / 1920                       # 1 at 1920 wide
        self.u = u
        self.w, self.h = w, h
        self.margin = round(64 * u)
        self.gutter = round(48 * u)
        self.title_size = round(44 * u)
        self.subtitle_size = round(22 * u)
        self.step_size = round(19 * u)
        self.badge_r = round(17 * u)
        content_w = w - 2 * self.margin

        y = self.margin
        self.title_y = y
        if p.title:
            y += line_h(self.title_size)
            self.subtitle_y = y + round(8 * u)
            if p.subtitle:
                y = self.subtitle_y + line_h(self.subtitle_size)
            y += round(44 * u)
        self.body = Box(self.margin, y, content_w, h - self.margin - y)

        self.panel = None
        if p.steps:
            pw = round(content_w * 0.27)
            self.panel = Box(self.body.right - pw, self.body.y, pw, self.body.h)
            self.region = Box(self.body.x, self.body.y, content_w - pw - self.gutter, self.body.h)
        else:
            self.region = self.body


def place(c, region: Box, t: Theme, u: float):
    """A component's shapes for this region, plus named anchor points for steps."""
    if isinstance(c, Pillars):
        from .components.pillars import place as fn
    elif isinstance(c, Capabilities):
        from .components.capabilities import place as fn
    elif isinstance(c, Architecture):
        from .components.architecture import place as fn
    elif isinstance(c, Canvas):
        from .components.canvas import place as fn
    else:
        raise TypeError(type(c))
    return fn(c, region, t, u)


def editorial_header(p: Page, t: Theme, w: int, h: int, index: int, total: int, deck: str):
    """The editorial frame: an eyebrow, the claim, then what it is and why it matters, side by side.

      DECK · 1 / 3 · FUNCTIONAL
      mcp-audit-chain keeps a record of what an AI agent *did*.
      WHAT                                        WHY
      What it is, glossing any jargon.            The reader's stake in it.
    """
    u = w / 1920
    m = round(96 * u)
    top = round(60 * u)
    full = w - 2 * m
    shapes = [Halo(m + 600 * u, 170 * u, 1300 * u, 360 * u, t.background, 0.94)]
    parts = [f"*{p.eyebrow or deck}*"] if (p.eyebrow or deck) else []
    if not p.eyebrow and total > 1:
        parts.append(f"{index} / {total}")
    if not p.eyebrow and p.view:
        parts.append(p.view)
    common = dict(markup=True, em=t.accent, strong=t.ink or t.title, alarm=t.danger, code_family=t.mono)
    y = top
    if parts:
        eb = Text(m, y, full, "  ·  ".join(parts), 18 * u, t.dim, family=t.mono, weight=500, tracking=3 * u,
                  upper=True, **common)
        shapes.append(eb)
        y += eb.h + 6 * u
    if p.title:
        # a claim reads best on one line: shrink it toward 60px before letting it wrap
        for px in (80, 76, 72, 68, 64, 60, 80):
            claim = Text(m - 4 * u, y, full, p.title, px * u, t.ink or t.title, family=t.display, leading=1.06,
                         em_italic=True, code_color=t.ink or t.title, **common)
            if len(claim.layout()) == 1:
                break
        shapes.append(claim)
        y += claim.h + 18 * u
    bottom = y
    cols = [("What", p.subtitle), ("Why", p.why)]
    cols = [(k, v) for k, v in cols if v]
    if cols:
        gap = round(72 * u)
        widths = [full * 0.56, full * 0.44 - gap] if len(cols) == 2 else [full * 0.72]
        x = m
        for (name, text), cw in zip(cols, widths):
            shapes.append(Text(x, y, cw, name, 14 * u, t.accent, family=t.mono, weight=500, tracking=3 * u, upper=True))
            body = Text(x, y + 26 * u, cw, text, 21 * u, t.muted, family=t.body, leading=1.45, code_color=t.text, **common)
            shapes.append(body)
            bottom = max(bottom, body.y + body.h)
            x += cw + gap
    return shapes, bottom + round(40 * u)


def page_scene(p: Page, t: Theme, index: int = 1, total: int = 1, deck: str = "") -> Scene:
    w, h = parse_size(p.size)
    g = Grid(w, h, p)
    sc = Scene(w, h, t.background)
    if t.editorial:
        if t.texture:
            sc.texture = {"opacity": t.texture, "color": t.texture_color, "family": t.mono, "seed": index}
        head, body_top = editorial_header(p, t, w, h, index, total, deck)
        sc.add(*head)
        m = round(96 * g.u)
        g.margin = m
        g.body = Box(m, body_top, w - 2 * m, h - round(64 * g.u) - body_top)
        if g.panel:
            pw = round(g.body.w * 0.27)
            g.panel = Box(g.body.right - pw, g.body.y, pw, g.body.h)
            g.region = Box(g.body.x, g.body.y, g.body.w - pw - g.gutter, g.body.h)
        else:
            g.region = g.body
    elif p.title:
        sc.add(Text(g.margin, g.title_y, g.body.w, p.title, g.title_size, t.title, bold=True))
        if p.subtitle:
            sc.add(Text(g.margin, g.subtitle_y, g.body.w * 0.75, p.subtitle, g.subtitle_size, t.muted))

    # several components share the region left to right, by span
    total_span = sum(part.span for part in p.parts)
    free = g.region.w - g.gutter * (len(p.parts) - 1)
    x, anchors = g.region.x, {}
    for part in p.parts:
        pw = free * part.span / total_span
        shapes, a, stats = place(part.component, Box(x, g.region.y, pw, g.region.h), t, g.u)
        sc.add(*shapes)
        anchors.update(a)
        sc.stats.update({(f"{part.component.type} {k}" if len(p.parts) > 1 else k): v for k, v in stats.items()})
        x += pw + g.gutter

    if t.editorial:   # components drawn for white pages: their edge-label chips take the page colour
        for sh in sc.shapes:
            if isinstance(sh, Line) and sh.label_bg == "#FFFFFF":
                sh.label_bg, sh.label_color = t.background, t.muted

    ring = t.background if t.editorial else "#FFFFFF"
    num = t.background if t.editorial else "#FFFFFF"
    fam = t.mono if t.editorial else ""
    if g.panel:
        # steps: a light note beside the component, top-aligned with it, only as tall as its steps
        pad = round(28 * g.u)
        r = g.badge_r
        text_x = g.panel.x + pad + 2 * r + round(14 * g.u)
        text_w = g.panel.right - pad - text_x
        y = g.panel.y + pad
        items = []
        for n, s in enumerate(p.steps, 1):
            text = s.get("text", "") if isinstance(s, dict) else s
            if t.editorial:
                body = Text(text_x, y, text_w, text, g.step_size, t.text, family=t.body, leading=1.4, markup=True,
                            em=t.accent, strong=t.ink, alarm=t.danger, code_family=t.mono, code_color=t.ink)
            else:
                body = Text(text_x, y, text_w, text, g.step_size, t.text)
            items.append((n, s, body, y))
            y += max(body.h, 2 * r) + round(22 * g.u)
        panel_h = y - g.panel.y - round(22 * g.u) + pad
        sc.add(Rect(g.panel.x, g.panel.y, g.panel.w, min(panel_h, g.panel.h), fill=t.soft,
                    radius=round(18 * g.u) if t.editorial else 0))
        for n, s, body, top in items:
            sc.add(Badge(g.panel.x + pad + r, top + r * 0.75, n, t.badge, r, ring, num, fam), body)
            at = s.get("at") if isinstance(s, dict) else None
            if at:
                if at not in anchors:
                    raise ValueError(f"step {n} points at '{at}', which isn't on the page")
                ax, ay = anchors[at]
                sc.add(Badge(ax, ay, n, t.badge, r, ring, num, fam))
    if p.note and t.editorial:
        note = Text(w - g.margin - 700 * g.u, 0, 700 * g.u, p.note, 17 * g.u, t.dim, family=t.body, align="right",
                    leading=1.4, markup=True, em=t.accent, strong=t.muted, code_family=t.mono, code_color=t.muted)
        note.y = h - round(40 * g.u) - note.h
        sc.add(note)
    elif p.note:
        sc.add(Text(g.margin, h - g.margin * 0.75, g.body.w, p.note, 15 * g.u, t.muted))
    return sc
