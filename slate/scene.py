"""The drawing layer. Components turn content into these shapes, in page
coordinates; renderers only draw shapes. A new component never touches a
renderer, and every renderer draws every component the same way.
"""
from __future__ import annotations

import textwrap
from dataclasses import dataclass, field


def char_w(size: float, bold: bool = False) -> float:
    """Average glyph width for the sans fonts we use; bold runs wider."""
    return size * (0.56 if bold else 0.5)


def line_h(size: float) -> float:
    return round(size * 1.32)


def wrap_to(text: str, width: float, size: float, bold: bool = False) -> list[str]:
    """Wrap text to a pixel width."""
    return textwrap.wrap(text, max(4, int(width / char_w(size, bold)))) if text else []


def text_height(text: str, width: float, size: float, bold: bool = False) -> float:
    return len(wrap_to(text, width, size, bold)) * line_h(size)


@dataclass
class Rect:
    x: float
    y: float
    w: float
    h: float
    fill: str = "none"
    stroke: str = "none"
    stroke_w: float = 1
    dashed: bool = False
    radius: float = 0
    id: str | None = None          # set when lines connect to it or children sit in it
    parent: str | None = None      # draw.io: nest inside this rect
    label: str | None = None       # optional centred text inside the rect
    sublabel: str | None = None
    label_size: float = 14
    sub_size: float = 12
    label_color: str = "#232F3E"
    sub_color: str = "#5B6577"


@dataclass
class Text:
    x: float
    y: float
    w: float
    text: str
    size: float
    color: str
    bold: bool = False
    align: str = "left"            # left | center | right
    parent: str | None = None

    @property
    def lines(self) -> list[str]:
        return wrap_to(self.text, self.w, self.size, self.bold)

    @property
    def h(self) -> float:
        return len(self.lines) * line_h(self.size)


@dataclass
class Icon:
    x: float
    y: float
    size: float
    icon: str                       # catalog id
    id: str | None = None
    parent: str | None = None
    label: str | None = None        # hangs under the icon
    sublabel: str | None = None
    label_size: float = 14
    sub_size: float = 12
    label_color: str = "#232F3E"
    sub_color: str = "#5B6577"
    label_w: float = 170            # wrap width for the label


@dataclass
class Line:
    points: list[tuple[float, float]]
    color: str
    width: float = 1.5
    dashed: bool = False
    arrow: bool = True
    label: str | None = None
    label_at: tuple[float, float] | None = None
    label_size: float = 13
    src: str | None = None          # draw.io: attach to these shapes
    dst: str | None = None


@dataclass
class Circle:
    x: float                        # centre
    y: float
    r: float
    fill: str = "none"
    stroke: str = "none"
    stroke_w: float = 1
    label: str | None = None        # centred text inside
    label_size: float = 14
    label_color: str = "#FFFFFF"
    id: str | None = None


@dataclass
class Badge:
    x: float                        # centre
    y: float
    n: int
    color: str
    r: float = 16


Shape = Rect | Text | Icon | Line | Circle | Badge


@dataclass
class Scene:
    w: float
    h: float
    background: str
    shapes: list = field(default_factory=list)
    stats: dict = field(default_factory=dict)   # e.g. architecture: scale, crossings, bends

    def add(self, *shapes) -> None:
        self.shapes.extend(shapes)


@dataclass
class Box:
    x: float
    y: float
    w: float
    h: float

    @property
    def right(self) -> float:
        return self.x + self.w

    @property
    def bottom(self) -> float:
        return self.y + self.h
