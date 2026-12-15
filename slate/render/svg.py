"""SVG renderer: draws a Scene. PNG export goes through this.

Fonts slate ships are embedded as subsets, so the SVG looks the same anywhere.
Glows are layered strokes rather than filters, so cairo draws them too.
"""
from __future__ import annotations

import random
import re
from html import escape

from .. import fonts, glyphs
from ..scene import Badge, Circle, Glyph, Halo, Icon, Line, Path, Rect, Scene, Text, line_h, wrap_to
from . import icon_b64

GLOW = ((26, 0.06), (16, 0.12), (8, 0.22))   # extra stroke width, opacity: outermost first


def _t(x, y, s, size, color, font, bold=False, anchor="start") -> str:
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{escape(font)}" font-size="{size:.1f}" fill="{color}" '
            f'font-weight="{"bold" if bold else "normal"}" text-anchor="{anchor}" dominant-baseline="central">{escape(s)}</text>')


def _lines(x, y, lines, size, color, font, bold=False, anchor="start") -> tuple[str, float]:
    out, lh = [], line_h(size)
    for ln in lines:
        out.append(_t(x, y + lh / 2, ln, size, color, font, bold, anchor))
        y += lh
    return "".join(out), y


def _weight(w: int) -> str:
    return {400: "normal", 700: "bold"}.get(w, str(w))


def _rich(s: Text, font: str) -> str:
    out, y = [], s.y
    track = f' letter-spacing="{s.tracking:.2f}"' if s.tracking else ""
    for line in s.layout():
        lw = s.line_width(line)
        x = {"left": s.x, "center": s.x + (s.w - lw) / 2, "right": s.x + s.w - lw}[s.align]
        italic = ' font-style="italic"'
        spans = "".join(
            f'<tspan font-family="{escape(r.family or font)}" font-weight="{_weight(r.weight)}"'
            f'{italic if r.italic else ""} fill="{r.color}">{escape(r.text)}</tspan>' for r in line)
        out.append(f'<text x="{x:.1f}" y="{y + s.lh / 2:.1f}" font-size="{s.size:.1f}" xml:space="preserve" '
                   f'dominant-baseline="central"{track}>{spans}</text>')
        y += s.lh
    return "".join(out)


class _Defs:
    def __init__(self) -> None:
        self.markers: dict[str, str] = {}
        self.grads: dict[tuple, str] = {}

    def paint(self, stops: tuple) -> str:
        gid = self.grads.setdefault(tuple(stops), f"g{len(self.grads)}")
        return f"url(#{gid})"

    def render(self) -> str:
        out = [f'<marker id="{m}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" '
               f'orient="auto-start-reverse"><path d="M0,1 L9,5 L0,9 z" fill="{c}"/></marker>' for c, m in self.markers.items()]
        for stops, gid in self.grads.items():
            n = len(stops) - 1
            st = "".join(f'<stop offset="{i / n:.2f}" stop-color="{c}"/>' for i, c in enumerate(stops))
            out.append(f'<linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1">{st}</linearGradient>')
        return "".join(out)


def _glow(el: str, color: str | None, width: float) -> str:
    """Layered copies of a stroked element under it."""
    if not color:
        return el
    base = re.sub(r' (stroke|stroke-width|stroke-opacity|stroke-dasharray|fill|marker-end|opacity)="[^"]*"', "", el)
    halo = "".join(base.replace("/>", f' fill="none" stroke="{color}" stroke-width="{width + w:.1f}" '
                                      f'stroke-opacity="{o}"/>', 1) for w, o in GLOW)
    return halo + el


def _halo(s: Halo, n: int) -> str:
    gid = f"h{n}"
    return (f'<defs><radialGradient id="{gid}"><stop offset="0" stop-color="{s.color}" stop-opacity="{s.opacity}"/>'
            f'<stop offset="1" stop-color="{s.color}" stop-opacity="0"/></radialGradient></defs>'
            f'<ellipse cx="{s.x:.1f}" cy="{s.y:.1f}" rx="{s.rx:.1f}" ry="{s.ry:.1f}" fill="url(#{gid})"/>')


def smooth(points: list[tuple[float, float]]) -> str:
    """A path through the points: straight for two, Catmull-Rom curves for more."""
    p = points
    d = f"M{p[0][0]:.1f},{p[0][1]:.1f}"
    if len(p) == 2:
        return d + f" L{p[1][0]:.1f},{p[1][1]:.1f}"
    for i in range(len(p) - 1):
        a, b = p[max(i - 1, 0)], p[i]
        c, e = p[i + 1], p[min(i + 2, len(p) - 1)]
        c1 = (b[0] + (c[0] - a[0]) / 6, b[1] + (c[1] - a[1]) / 6)
        c2 = (c[0] - (e[0] - b[0]) / 6, c[1] - (e[1] - b[1]) / 6)
        d += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {c[0]:.1f},{c[1]:.1f}"
    return d


def _shape(s, font: str, defs: _Defs, n: int = 0) -> str:
    if isinstance(s, Rect):
        dash = ' stroke-dasharray="7 5"' if s.dashed else ""
        stroke = defs.paint(s.paint) if s.paint else s.stroke
        op = f' opacity="{s.opacity}"' if s.opacity != 1 else ""
        out = (f'<rect x="{s.x:.1f}" y="{s.y:.1f}" width="{s.w:.1f}" height="{s.h:.1f}" rx="{s.radius:.1f}" '
               f'fill="{s.fill}" stroke="{stroke}" stroke-width="{s.stroke_w}"{dash}{op}/>')
        out = _glow(out, s.glow, s.stroke_w)
        if s.label:
            lab = wrap_to(s.label, s.w - 20, s.label_size)
            sub = wrap_to(s.sublabel or "", s.w - 20, s.sub_size)
            y = s.y + (s.h - len(lab) * line_h(s.label_size) - len(sub) * line_h(s.sub_size)) / 2
            a, y = _lines(s.x + s.w / 2, y, lab, s.label_size, s.label_color, font, True, "middle")
            b, _ = _lines(s.x + s.w / 2, y, sub, s.sub_size, s.sub_color, font, False, "middle")
            out += a + b
        return out
    if isinstance(s, Text):
        if s.rich:
            return _rich(s, font)
        anchor = {"left": "start", "center": "middle", "right": "end"}[s.align]
        x = {"left": s.x, "center": s.x + s.w / 2, "right": s.x + s.w}[s.align]
        return _lines(x, s.y, s.lines, s.size, s.color, font, s.bold, anchor)[0]
    if isinstance(s, Icon):
        out = (f'<image x="{s.x:.1f}" y="{s.y:.1f}" width="{s.size:.1f}" height="{s.size:.1f}" '
               f'href="data:image/svg+xml;base64,{icon_b64(s.icon)}"/>')
        if s.label:
            cx, y = s.x + s.size / 2, s.y + s.size + 6
            a, y = _lines(cx, y, wrap_to(s.label, s.label_w, s.label_size), s.label_size, s.label_color, font, True, "middle")
            b, _ = _lines(cx, y, wrap_to(s.sublabel or "", s.label_w, s.sub_size), s.sub_size, s.sub_color, font, False, "middle")
            out += a + b
        return out
    if isinstance(s, Line):
        if len(s.points) < 2:
            return ""
        mid = defs.markers.setdefault(s.color, f"arrow{len(defs.markers)}")
        dash = f' stroke-dasharray="{s.dash}"' if s.dash else (' stroke-dasharray="6 5"' if s.dashed else "")
        end = f' marker-end="url(#{mid})"' if s.arrow else ""
        if s.curve:
            body = f'<path d="{smooth(s.points)}" fill="none" stroke="{s.color}" stroke-width="{s.width}"{dash}{end}/>'
        else:
            pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in s.points)
            body = f'<polyline points="{pts}" fill="none" stroke="{s.color}" stroke-width="{s.width}"{dash}{end}/>'
        out = _glow(body, s.glow, s.width)
        if s.label and s.label_at:
            fam = s.label_family or font
            w = (fonts.width(s.label, fam, s.label_size) if fonts.shipped(fam) else len(s.label) * s.label_size * 0.55) + 10
            x, y = s.label_at
            if s.label_bg != "none":
                out += (f'<rect x="{x - w / 2:.1f}" y="{y - s.label_size * 0.7:.1f}" width="{w:.1f}" '
                        f'height="{s.label_size * 1.4:.1f}" fill="{s.label_bg}"/>')
            out += _t(x, y, s.label, s.label_size, s.label_color, fam, anchor="middle")
        return out
    if isinstance(s, Circle):
        out = (f'<circle cx="{s.x:.1f}" cy="{s.y:.1f}" r="{s.r:.1f}" fill="{s.fill}" stroke="{s.stroke}" '
               f'stroke-width="{s.stroke_w}"/>')
        if s.label:
            out += _t(s.x, s.y, s.label, s.label_size, s.label_color, font, True, "middle")
        return out
    if isinstance(s, Badge):
        return (f'<circle cx="{s.x:.1f}" cy="{s.y:.1f}" r="{s.r:.1f}" fill="{s.color}" stroke="{s.ring}" stroke-width="2.5"/>'
                + _t(s.x, s.y + 0.5, str(s.n), s.r * 0.95, s.text_color, s.family or font, True, "middle"))
    if isinstance(s, Glyph):
        k = s.size / 100
        body = glyphs.draw(s.name, s.color, s.fill, s.accent)
        out = f'<g transform="translate({s.x:.1f},{s.y:.1f}) scale({k:.4f})">{body}</g>'
        if s.glow:
            halo = glyphs.draw(s.name, s.glow, "none", s.glow)
            for w, o in GLOW:
                out = (f'<g transform="translate({s.x:.1f},{s.y:.1f}) scale({k:.4f})" opacity="{o}">'
                       + halo.replace(f'stroke-width="{glyphs.W}"', f'stroke-width="{glyphs.W + w / k / 2:.1f}"', 1)
                       + "</g>") + out
        return out
    if isinstance(s, Path):
        dash = f' stroke-dasharray="{s.dash}"' if s.dash else ""
        tr = f' transform="{s.transform}"' if s.transform else ""
        stroke = defs.paint(s.paint) if s.paint else s.stroke
        el = (f'<path d="{s.d}" fill="{s.fill}" stroke="{stroke}" stroke-width="{s.width}" stroke-linecap="{s.cap}" '
              f'stroke-linejoin="round"{dash}{tr}/>')
        return _glow(el, s.glow, s.width)
    if isinstance(s, Halo):
        return _halo(s, n)
    raise TypeError(type(s))


def texture(sc: Scene) -> str:
    """A faint wall of hex: the page as the inside of a log."""
    t = sc.texture
    if not t or not t.get("opacity"):
        return ""
    rnd = random.Random(t.get("seed", 7))
    size = 15 * sc.w / 1920
    step = size * 2.2
    rows, cols = int(sc.h / step) + 2, int(sc.w / (size * 0.6 * 9 + size * 0.6)) + 2
    out = []
    for r in range(rows):
        line = " ".join("".join(rnd.choice("0123456789abcdef") for _ in range(8)) for _ in range(cols))
        out.append(f'<text x="{-size:.1f}" y="{r * step + size:.1f}">{line}</text>')
    fam = escape(t.get("family") or "monospace")
    return (f'<g font-family="{fam}" font-size="{size:.1f}" fill="{t.get("color", "#FFFFFF")}" opacity="{t["opacity"]}" '
            f'letter-spacing="{size * 0.13:.2f}">{"".join(out)}</g>')


def _used_fonts(sc: Scene) -> dict[tuple[str, bool], set[str]]:
    used: dict[tuple[str, bool], set[str]] = {}
    for s in sc.shapes:
        if isinstance(s, Text) and s.rich:
            for line in s.layout():
                for r in line:
                    used.setdefault((r.family, r.italic), set()).update(r.text)
        elif isinstance(s, Badge) and s.family:
            used.setdefault((s.family, False), set()).update(str(s.n))
        elif isinstance(s, Line) and s.label and s.label_family:
            used.setdefault((s.label_family, False), set()).update(s.label)
    if sc.texture and sc.texture.get("opacity") and sc.texture.get("family"):
        used.setdefault((sc.texture["family"], False), set()).update("0123456789abcdef")
    return {k: v for k, v in used.items() if fonts.shipped(k[0])}


def draw(sc: Scene, font: str) -> str:
    defs = _Defs()
    body = "".join(_shape(s, font, defs, n) for n, s in enumerate(sc.shapes))
    used = _used_fonts(sc)
    style = f"<style>{fonts.font_face_css(used)}</style>" if used else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{sc.w:.0f}" height="{sc.h:.0f}" viewBox="0 0 {sc.w:.0f} {sc.h:.0f}">'
            f'<defs>{style}{defs.render()}</defs><rect width="100%" height="100%" fill="{sc.background}"/>{texture(sc)}{body}</svg>')
