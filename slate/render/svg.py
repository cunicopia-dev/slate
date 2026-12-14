"""SVG renderer: draws a Scene. PNG export goes through this."""
from __future__ import annotations

from html import escape

from ..scene import Badge, Circle, Icon, Line, Rect, Scene, Text, line_h, wrap_to
from . import icon_b64


def _t(x, y, s, size, color, font, bold=False, anchor="start") -> str:
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{escape(font)}" font-size="{size:.1f}" fill="{color}" '
            f'font-weight="{"bold" if bold else "normal"}" text-anchor="{anchor}" dominant-baseline="central">{escape(s)}</text>')


def _lines(x, y, lines, size, color, font, bold=False, anchor="start") -> tuple[str, float]:
    out, lh = [], line_h(size)
    for ln in lines:
        out.append(_t(x, y + lh / 2, ln, size, color, font, bold, anchor))
        y += lh
    return "".join(out), y


def _shape(s, font: str, markers: dict) -> str:
    if isinstance(s, Rect):
        dash = ' stroke-dasharray="7 5"' if s.dashed else ""
        out = (f'<rect x="{s.x:.1f}" y="{s.y:.1f}" width="{s.w:.1f}" height="{s.h:.1f}" rx="{s.radius:.1f}" '
               f'fill="{s.fill}" stroke="{s.stroke}" stroke-width="{s.stroke_w}"{dash}/>')
        if s.label:
            lab = wrap_to(s.label, s.w - 20, s.label_size)
            sub = wrap_to(s.sublabel or "", s.w - 20, s.sub_size)
            y = s.y + (s.h - len(lab) * line_h(s.label_size) - len(sub) * line_h(s.sub_size)) / 2
            a, y = _lines(s.x + s.w / 2, y, lab, s.label_size, s.label_color, font, True, "middle")
            b, _ = _lines(s.x + s.w / 2, y, sub, s.sub_size, s.sub_color, font, False, "middle")
            out += a + b
        return out
    if isinstance(s, Text):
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
        mid = markers.setdefault(s.color, f"arrow{len(markers)}")
        pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in s.points)
        dash = ' stroke-dasharray="6 5"' if s.dashed else ""
        end = f' marker-end="url(#{mid})"' if s.arrow else ""
        out = f'<polyline points="{pts}" fill="none" stroke="{s.color}" stroke-width="{s.width}"{dash}{end}/>'
        if s.label and s.label_at:
            w = len(s.label) * s.label_size * 0.55 + 10
            x, y = s.label_at
            out += f'<rect x="{x - w / 2:.1f}" y="{y - s.label_size * 0.7:.1f}" width="{w:.1f}" height="{s.label_size * 1.4:.1f}" fill="#FFFFFF"/>'
            out += _t(x, y, s.label, s.label_size, "#5B6577", font, anchor="middle")
        return out
    if isinstance(s, Circle):
        out = (f'<circle cx="{s.x:.1f}" cy="{s.y:.1f}" r="{s.r:.1f}" fill="{s.fill}" stroke="{s.stroke}" '
               f'stroke-width="{s.stroke_w}"/>')
        if s.label:
            out += _t(s.x, s.y, s.label, s.label_size, s.label_color, font, True, "middle")
        return out
    if isinstance(s, Badge):
        return (f'<circle cx="{s.x:.1f}" cy="{s.y:.1f}" r="{s.r:.1f}" fill="{s.color}" stroke="#FFFFFF" stroke-width="2.5"/>'
                + _t(s.x, s.y + 0.5, str(s.n), s.r * 0.95, "#FFFFFF", font, True, "middle"))
    raise TypeError(type(s))


def draw(sc: Scene, font: str) -> str:
    markers: dict[str, str] = {}
    body = "".join(_shape(s, font, markers) for s in sc.shapes)
    defs = "".join(f'<marker id="{m}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" '
                   f'orient="auto-start-reverse"><path d="M0,1 L9,5 L0,9 z" fill="{c}"/></marker>' for c, m in markers.items())
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{sc.w:.0f}" height="{sc.h:.0f}" viewBox="0 0 {sc.w:.0f} {sc.h:.0f}">'
            f'<defs>{defs}</defs><rect width="100%" height="100%" fill="{sc.background}"/>{body}</svg>')
