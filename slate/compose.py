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

from .scene import Badge, Box, Rect, Scene, Text, line_h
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


def page_scene(p: Page, t: Theme) -> Scene:
    w, h = parse_size(p.size)
    g = Grid(w, h, p)
    sc = Scene(w, h, t.background)
    if p.title:
        sc.add(Text(g.margin, g.title_y, g.body.w, p.title, g.title_size, t.title, bold=True))
        if p.subtitle:
            sc.add(Text(g.margin, g.subtitle_y, g.body.w * 0.75, p.subtitle, g.subtitle_size, t.muted))

    # several components share the region left to right, by span
    total = sum(part.span for part in p.parts)
    free = g.region.w - g.gutter * (len(p.parts) - 1)
    x, anchors = g.region.x, {}
    for part in p.parts:
        w = free * part.span / total
        shapes, a, stats = place(part.component, Box(x, g.region.y, w, g.region.h), t, g.u)
        sc.add(*shapes)
        anchors.update(a)
        sc.stats.update({(f"{part.component.type} {k}" if len(p.parts) > 1 else k): v for k, v in stats.items()})
        x += w + g.gutter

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
            body = Text(text_x, y, text_w, text, g.step_size, t.text)
            items.append((n, s, body, y))
            y += max(body.h, 2 * r) + round(22 * g.u)
        panel_h = y - g.panel.y - round(22 * g.u) + pad
        sc.add(Rect(g.panel.x, g.panel.y, g.panel.w, min(panel_h, g.panel.h), fill=t.soft))
        for n, s, body, top in items:
            sc.add(Badge(g.panel.x + pad + r, top + r * 0.75, n, t.badge, r), body)
            at = s.get("at") if isinstance(s, dict) else None
            if at:
                if at not in anchors:
                    raise ValueError(f"step {n} points at '{at}', which isn't on the page")
                ax, ay = anchors[at]
                sc.add(Badge(ax, ay, n, t.badge, r))
    return sc
