"""The drawing layer. Components turn content into these shapes, in page
coordinates; renderers only draw shapes. A new component never touches a
renderer, and every renderer draws every component the same way.
"""
from __future__ import annotations

import re
import textwrap
from dataclasses import dataclass, field

from . import fonts


def char_w(size: float, bold: bool = False) -> float:
    """Average glyph width for the sans fonts we use; bold runs wider."""
    return size * (0.56 if bold else 0.5)


def line_h(size: float, leading: float = 1.32) -> float:
    return round(size * leading)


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
    glow: str | None = None        # a soft halo of this colour around the stroke
    paint: tuple | None = None     # gradient stops for the stroke, top to bottom (drawn metal)
    opacity: float = 1


@dataclass
class Run:
    text: str
    family: str
    weight: int
    italic: bool
    color: str


MARKUP = re.compile(r"\*\*(.+?)\*\*|\*(.+?)\*|`(.+?)`|!!(.+?)!!")


@dataclass
class Text:
    """A block of text that wraps to `w`.

    With `markup`, the text may hold `*emphasis*` (the accent, italic in a display
    face), `**strong**` (the ink colour), `` `code` `` (mono) and `!!alarm!!` (danger).
    A blank `family` means the renderer's default font, measured roughly.
    """
    x: float
    y: float
    w: float
    text: str
    size: float
    color: str
    bold: bool = False
    align: str = "left"            # left | center | right
    parent: str | None = None
    family: str = ""
    weight: int = 0                # 0: 700 if bold else 400
    italic: bool = False
    tracking: float = 0            # px between letters
    upper: bool = False
    leading: float = 1.32
    markup: bool = False
    em: str | None = None          # colours for marked-up runs
    strong: str | None = None
    alarm: str | None = None
    code_family: str = ""
    code_color: str | None = None
    em_italic: bool = False

    @property
    def rich(self) -> bool:
        """Drawn run by run, at measured positions (otherwise the classic path)."""
        return bool(self.family and fonts.shipped(self.family)) or (self.markup and bool(MARKUP.search(self.text)))

    def _w(self, r: Run) -> float:
        if fonts.shipped(r.family):
            return fonts.width(r.text, r.family, self.size, r.weight, r.italic, self.tracking)
        return len(r.text) * char_w(self.size, r.weight >= 600) + self.tracking * len(r.text)

    def runs(self) -> list[Run]:
        base_w = self.weight or (700 if self.bold else 400)
        text = self.text
        up = (lambda s: s.upper()) if self.upper else (lambda s: s)  # noqa: E731  (code keeps its case)
        plain = lambda s: Run(up(s), self.family, base_w, self.italic, self.color)  # noqa: E731
        if not self.markup:
            return [plain(text)]
        out, i = [], 0
        for m in MARKUP.finditer(text):
            if m.start() > i:
                out.append(plain(text[i:m.start()]))
            strong, em, code, alarm = m.groups()
            if strong:
                out.append(Run(up(strong), self.family, max(base_w, 600), self.italic, self.strong or self.color))
            elif em:
                out.append(Run(up(em), self.family, base_w, self.em_italic or self.italic, self.em or self.color))
            elif code:
                out.append(Run(code, self.code_family or self.family, base_w, False, self.code_color or self.color))
            else:
                out.append(Run(up(alarm), self.family, base_w, self.italic, self.alarm or self.color))
            i = m.end()
        if i < len(text):
            out.append(plain(text[i:]))
        return out

    def layout(self) -> list[list[Run]]:
        """Lines of runs, wrapped to the width at measured advances; newlines break."""
        lines: list[list[Run]] = [[]]
        widths = [0.0]
        for run in self.runs():
            parts = run.text.split("\n")
            for k, part in enumerate(parts):
                if k:
                    lines.append([])
                    widths.append(0.0)
                fresh = k > 0 or not lines[-1]   # at the start of a line the writer broke: keep its indent
                for word in re.findall(r"\S+\s*|\s+", part):
                    piece = Run(word, run.family, run.weight, run.italic, run.color)
                    ww = self._w(Run(word.rstrip(), run.family, run.weight, run.italic, run.color))
                    wrapped = False
                    if widths[-1] and widths[-1] + ww > self.w + 0.5 and word.strip():
                        if lines[-1]:
                            last = lines[-1][-1]
                            lines[-1][-1] = Run(last.text.rstrip(), last.family, last.weight, last.italic, last.color)
                        lines.append([])
                        widths.append(0.0)
                        wrapped = True
                    if not lines[-1] and not word.strip() and not (fresh and not wrapped):
                        continue
                    fresh = False
                    lines[-1].append(piece)
                    widths[-1] += self._w(piece)
        merged = []
        for line in lines:
            out: list[Run] = []
            for r in line:
                if out and (out[-1].family, out[-1].weight, out[-1].italic, out[-1].color) == (r.family, r.weight, r.italic, r.color):
                    out[-1] = Run(out[-1].text + r.text, r.family, r.weight, r.italic, r.color)
                else:
                    out.append(r)
            if out:
                last = out[-1]
                out[-1] = Run(last.text.rstrip(), last.family, last.weight, last.italic, last.color)
            merged.append([r for r in out if r.text])
        while len(merged) > 1 and not merged[-1]:
            merged.pop()
        return merged

    def line_width(self, line: list[Run]) -> float:
        return sum(self._w(r) for r in line)

    @property
    def lines(self) -> list[str]:
        if self.rich:
            return ["".join(r.text for r in line) for line in self.layout()]
        return wrap_to(self.text, self.w, self.size, self.bold)

    @property
    def lh(self) -> float:
        return line_h(self.size, self.leading)

    @property
    def h(self) -> float:
        return len(self.lines) * self.lh

    @property
    def natural_w(self) -> float:
        """The width of the longest line as set."""
        if self.rich:
            return max((self.line_width(l) for l in self.layout()), default=0)
        return max((len(l) * char_w(self.size, self.bold) for l in self.lines), default=0)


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
    curve: bool = False             # a smooth path through the points
    glow: str | None = None
    label_color: str = "#5B6577"
    label_bg: str = "#FFFFFF"
    label_family: str = ""
    dash: str | None = None         # an SVG dash pattern, overrides `dashed`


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
    ring: str = "#FFFFFF"
    text_color: str = "#FFFFFF"
    family: str = ""


@dataclass
class Glyph:
    """A drawn object from the glyph library (slate/glyphs.py), in a size-by-size box."""
    x: float
    y: float
    size: float
    name: str
    color: str                      # the strokes
    fill: str = "none"              # the inside
    accent: str = "#B8FF5C"         # small lit details
    id: str | None = None
    glow: str | None = None


@dataclass
class Path:
    """Free vector drawing: an SVG path in page coordinates."""
    d: str
    stroke: str
    width: float = 2
    fill: str = "none"
    dash: str | None = None
    cap: str = "round"
    transform: str = ""
    glow: str | None = None
    paint: tuple | None = None
    bbox: tuple[float, float, float, float] = (0, 0, 0, 0)   # x, y, w, h: for draw.io


@dataclass
class Halo:
    """A soft radial light behind something: a glow under the hero, a veil over texture."""
    x: float
    y: float
    rx: float
    ry: float
    color: str
    opacity: float = 0.2


Shape = Rect | Text | Icon | Line | Circle | Badge | Glyph | Path | Halo


@dataclass
class Scene:
    w: float
    h: float
    background: str
    shapes: list = field(default_factory=list)
    stats: dict = field(default_factory=dict)   # e.g. architecture: scale, crossings, bends
    texture: dict | None = None     # {"opacity", "color", "family", "seed"}: a faint wall of hex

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
