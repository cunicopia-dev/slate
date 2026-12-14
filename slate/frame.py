"""The page frame: canvas size, title band, the steps panel, and where the
diagram sits. The diagram is laid out at its natural size, then scaled to fit
the space left over, so a 1920x1080 slide always comes out 1920x1080.

  size      "1920x1080" (default), "1280x720", "4:3", "a4", "letter", any "WxH", or "auto" (fit the diagram)
  steps     numbered notes in a gray panel on the right; each can point at a node
            ("at": "api") or an edge ("at": "cf>api") and gets a matching marker
"""
from __future__ import annotations

import re
import textwrap
from dataclasses import dataclass

from .layout import Box, Layout
from .spec import Page

SIZES = {
    "1920x1080": (1920, 1080), "16:9": (1920, 1080), "1280x720": (1280, 720),
    "4:3": (1600, 1200), "a4": (1754, 1240), "letter": (1650, 1275),
}
MARGIN = 48
MAX_SCALE = 1.6      # don't blow a small diagram up past this
PANEL_SHARE = 0.25   # steps panel width, as a share of the canvas
STEP_FONT = 17
STEP_LINE = 24
BADGE_R = 15


@dataclass
class Step:
    n: int
    text: str
    lines: list[str]
    at: tuple[float, float] | None   # marker position on the page, if it points at something
    y: float = 0                     # where its text starts in the panel


@dataclass
class Frame:
    w: float
    h: float
    title_y: float
    title_size: int
    subtitle_size: int
    area: Box            # where the diagram goes
    scale: float
    ox: float
    oy: float
    panel: Box | None
    steps: list[Step]

    def pt(self, x: float, y: float) -> tuple[float, float]:
        """A layout point on the page."""
        return self.ox + x * self.scale, self.oy + y * self.scale

    def box(self, b: Box) -> Box:
        x, y = self.pt(b.x, b.y)
        return Box(x, y, b.w * self.scale, b.h * self.scale)


def parse_size(size: str | None) -> tuple[int, int] | None:
    size = (size or "1920x1080").lower()
    if size == "auto":
        return None
    if size in SIZES:
        return SIZES[size]
    m = re.fullmatch(r"(\d+)x(\d+)", size)
    if not m:
        raise ValueError(f"unknown size '{size}'; use {', '.join(SIZES)}, WxH or auto")
    return int(m[1]), int(m[2])


def _anchor(at: str, L: Layout) -> tuple[float, float] | None:
    if ">" in at:
        a, b = at.split(">", 1)
        for e in L.edges:
            if e.src == a.strip() and e.dst == b.strip() and len(e.points) > 1:
                segs = list(zip(e.points, e.points[1:]))
                (x1, y1), (x2, y2) = max(segs, key=lambda s: abs(s[0][0] - s[1][0]) + abs(s[0][1] - s[1][1]))
                return (x1 + x2) / 2, (y1 + y2) / 2
        raise ValueError(f"step points at edge '{at}', which isn't in the diagram")
    box = L.nodes.get(at) or L.groups.get(at)
    if not box:
        raise ValueError(f"step points at '{at}', which isn't in the diagram")
    return box.x, box.y


def diagram_space(p: Page) -> tuple[float, float] | None:
    """Room for the diagram on this page, before it is laid out (for direction "auto")."""
    dims = parse_size(p.size)
    if dims is None:
        return None
    w, h = dims
    head = (84 + (30 if p.subtitle else 0)) if p.title else 0
    panel = round(w * PANEL_SHARE) + MARGIN if p.steps else 0
    return w - 2 * MARGIN - panel, h - 2 * MARGIN - head


def frame(p: Page, L: Layout) -> Frame:
    dims = parse_size(p.size)
    head = 0
    if p.title:
        head = 84 + (30 if p.subtitle else 0)
    raw = [(s.get("text", "") if isinstance(s, dict) else s, s.get("at") if isinstance(s, dict) else None)
           for s in p.steps]

    if dims is None:  # auto: the canvas fits the diagram
        panel_w = 440 if raw else 0
        w = L.width + 2 * MARGIN + (panel_w + MARGIN if raw else 0)
        h0 = L.height + 2 * MARGIN + head
    else:
        w, h0 = dims
        panel_w = round(w * PANEL_SHARE) if raw else 0

    chars = max(20, int((panel_w - 2 * 28 - 2 * BADGE_R - 14) / (STEP_FONT * 0.5)))
    steps = [Step(i + 1, t, textwrap.wrap(t, chars), None) for i, (t, _) in enumerate(raw)]
    steps_h = sum(max(1, len(s.lines)) * STEP_LINE + 22 for s in steps) + 2 * 28
    h = max(h0, steps_h + 2 * MARGIN) if dims is None else h0

    gap = MARGIN if raw else 0
    area = Box(MARGIN, MARGIN + head, w - 2 * MARGIN - panel_w - gap, h - 2 * MARGIN - head)
    scale = min(area.w / max(L.width, 1), area.h / max(L.height, 1), MAX_SCALE)
    ox = area.x + (area.w - L.width * scale) / 2
    oy = area.y + (area.h - L.height * scale) / 2
    # the title owns the full width; the panel starts below it, level with the diagram
    # only as tall as its steps: a light note beside the diagram, not a slab
    panel = Box(w - MARGIN - panel_w, area.y, panel_w, min(area.h, steps_h)) if raw else None

    f = Frame(w, h, MARGIN, 34 if dims else 22, 18 if dims else 13, area, scale, ox, oy, panel, steps)
    y = (panel.y + 28) if panel else 0
    for s, (_, at) in zip(steps, raw):
        s.y = y
        y += max(1, len(s.lines)) * STEP_LINE + 22
        if at:
            ax, ay = _anchor(at, L)
            s.at = f.pt(ax, ay)
    return f
