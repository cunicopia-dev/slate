"""draw.io renderer: draws a Scene as native, editable cells. Rects with ids
are real containers (move one and its contents follow); lines between ids are
real connectors; icons are embedded, so the file works offline.

Drawn objects draw.io has no shape for (glyphs, free paths, halos, the
background texture) become image cells holding their own SVG, so they still
move and resize. Text names its Google Fonts family, so the same type loads.
"""
from __future__ import annotations

import base64
from html import escape
from urllib.parse import quote
from xml.sax.saxutils import quoteattr

from .. import fonts
from ..scene import Badge, Circle, Glyph, Halo, Icon, Line, Path, Rect, Scene, Text
from . import icon_b64
from . import svg as svgr


def _svg_cell(sc_bg: str, shape, x: float, y: float, w: float, h: float) -> str:
    """A shape as a standalone SVG, for an image cell."""
    defs = svgr._Defs()
    body = svgr._shape(shape, "sans-serif", defs, id(shape) % 10000)
    doc = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="{h:.0f}" '
           f'viewBox="{x:.1f} {y:.1f} {w:.1f} {h:.1f}"><defs>{defs.render()}</defs>{body}</svg>')
    return base64.b64encode(doc.encode()).decode()


def _font_style(family: str) -> str:
    if fonts.shipped(family):
        g = fonts.GOOGLE[family]
        return f"fontFamily={g};fontSource={quote('https://fonts.googleapis.com/css?family=' + g.replace(' ', '+'), safe='')};"
    return f"fontFamily={family};" if family else ""


def _rich_html(s: Text) -> str:
    out = []
    track = f"letter-spacing:{s.tracking:.1f}px;" if s.tracking else ""
    for line in s.layout():
        spans = []
        for r in line:
            fam = fonts.GOOGLE.get(r.family, r.family)
            st = f"font-family:{fam};color:{r.color};font-weight:{r.weight};{track}" + ("font-style:italic;" if r.italic else "")
            spans.append(f'<span style="{st}">{escape(r.text)}</span>')
        out.append("".join(spans))
    return f'<div style="line-height:{s.leading:.2f}">' + "<br>".join(out) + "</div>"


def _label(label, sub, size, sub_size, color, sub_color) -> str:
    v = f'<b><font style="font-size:{size:.0f}px" color="{color}">{escape(label)}</font></b>'
    if sub:
        v += f'<br><font style="font-size:{sub_size:.0f}px" color="{sub_color}">{escape(sub)}</font>'
    return v


def draw(sc: Scene, font: str, name: str, index: int) -> str:
    font = font.split(",")[0]
    cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
    pos: dict[str, tuple[float, float]] = {}   # absolute top-left of each container
    n = 0

    def cid(want: str | None) -> str:
        nonlocal n
        n += 1
        return want or f"c{n}"

    def vertex(value: str, style: str, x, y, w, h, parent: str | None, want: str | None = None) -> str:
        i = cid(want)
        px, py = pos.get(parent, (0, 0)) if parent else (0, 0)
        par = parent if parent in pos else "1"
        if par == "1":
            px = py = 0
        cells.append(f'<mxCell id={quoteattr(i)} value={quoteattr(value)} style={quoteattr(style)} vertex="1" '
                     f'parent={quoteattr(par)}><mxGeometry x="{x - px:.1f}" y="{y - py:.1f}" width="{w:.1f}" '
                     f'height="{h:.1f}" as="geometry"/></mxCell>')
        if want:
            pos[want] = (x, y)
        return i

    if sc.texture and sc.texture.get("opacity"):
        doc = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{sc.w:.0f}" height="{sc.h:.0f}">{svgr.texture(sc)}</svg>')
        img = base64.b64encode(doc.encode()).decode()
        vertex("", f"shape=image;image=data:image/svg+xml,{img};imageAspect=0;html=1;locked=1;", 0, 0, sc.w, sc.h, None)

    for s in sc.shapes:
        if isinstance(s, Rect):
            stroke = s.paint[1] if s.paint else s.stroke
            extra = (f"opacity={s.opacity * 100:.0f};" if s.opacity != 1 else "") + (f"shadow=1;" if s.glow else "")
            arc = f"absoluteArcSize=1;arcSize={s.radius * 2:.0f};" if s.radius else ""
            style = (f"rounded={int(s.radius > 0)};{arc}whiteSpace=wrap;html=1;{extra}"
                     f"fillColor={s.fill};strokeColor={stroke};strokeWidth={s.stroke_w};dashed={int(s.dashed)};"
                     f"fontFamily={font};" + ("container=1;collapsible=0;recursiveResize=0;" if s.id and not s.label else ""))
            value = _label(s.label, s.sublabel, s.label_size, s.sub_size, s.label_color, s.sub_color) if s.label else ""
            vertex(value, style, s.x, s.y, s.w, s.h, s.parent, s.id)
        elif isinstance(s, Text) and s.rich:
            style = (f"text;html=1;whiteSpace=nowrap;align={s.align};verticalAlign=top;spacing=0;fontSize={s.size:.0f};"
                     f"fontColor={s.color};{_font_style(s.family)}")
            vertex(_rich_html(s), style, s.x, s.y, s.w, max(s.h, s.size * 1.3), s.parent)
        elif isinstance(s, Text):
            style = (f"text;html=1;whiteSpace=wrap;align={s.align};verticalAlign=top;spacing=0;fontSize={s.size:.0f};"
                     f"fontColor={s.color};fontStyle={int(s.bold)};fontFamily={font};")
            vertex(escape(s.text), style, s.x, s.y, s.w, max(s.h, s.size * 1.3), s.parent)
        elif isinstance(s, Icon):
            style = (f"shape=image;image=data:image/svg+xml,{icon_b64(s.icon)};imageAspect=1;aspect=fixed;html=1;"
                     f"verticalLabelPosition=bottom;labelPosition=center;verticalAlign=top;align=center;"
                     f"fontFamily={font};spacingTop=-2;whiteSpace=wrap;")
            value = _label(s.label, s.sublabel, s.label_size, s.sub_size, s.label_color, s.sub_color) if s.label else ""
            vertex(value, style, s.x, s.y, s.size, s.size, s.parent, s.id)
        elif isinstance(s, Line):
            dashed = int(s.dashed or bool(s.dash))
            pattern = f"dashPattern={s.dash};" if s.dash else ""
            attached = s.src in pos and s.dst in pos
            # routed connectors between shapes go orthogonal; drawn lines go where they were drawn
            shape_style = "curved=1;" if s.curve else "edgeStyle=orthogonalEdgeStyle;" if attached else "edgeStyle=none;"
            label_font = _font_style(s.label_family) if s.label_family else f"fontFamily={font};"
            style = (f"{shape_style}rounded=0;html=1;strokeColor={s.color};strokeWidth={s.width};"
                     f"endArrow={'block' if s.arrow else 'none'};endFill=1;dashed={dashed};{pattern}fontSize={s.label_size:.0f};"
                     f"fontColor={s.label_color};{label_font}labelBackgroundColor={s.label_bg};")
            ends = f' source={quoteattr(s.src)} target={quoteattr(s.dst)}' if attached else ""
            mids = s.points[1:-1]
            pts = "".join(f'<mxPoint x="{x:.1f}" y="{y:.1f}"/>' for x, y in mids)
            geo = f'<Array as="points">{pts}</Array>' if pts else ""
            if s.label and s.label_at and s.label_bg == "none":   # a label beside its line, not on it
                k = len(s.points) // 2
                p1, p2 = (s.points[k - 1], s.points[k]) if len(s.points) % 2 == 0 else (s.points[k], s.points[k])
                ox, oy = s.label_at[0] - (p1[0] + p2[0]) / 2, s.label_at[1] - (p1[1] + p2[1]) / 2
                geo += f'<mxPoint x="{ox:.1f}" y="{oy:.1f}" as="offset"/>'
            if not attached:
                (x1, y1), (x2, y2) = s.points[0], s.points[-1]
                geo += f'<mxPoint x="{x1:.1f}" y="{y1:.1f}" as="sourcePoint"/><mxPoint x="{x2:.1f}" y="{y2:.1f}" as="targetPoint"/>'
            cells.append(f'<mxCell id={quoteattr(cid(None))} value={quoteattr(escape(s.label or ""))} style={quoteattr(style)} '
                         f'edge="1" parent="1"{ends}><mxGeometry relative="1" as="geometry">{geo}</mxGeometry></mxCell>')
        elif isinstance(s, Circle):
            style = (f"ellipse;whiteSpace=wrap;html=1;aspect=fixed;fillColor={s.fill};strokeColor={s.stroke};"
                     f"strokeWidth={s.stroke_w};fontColor={s.label_color};fontStyle=1;fontSize={s.label_size:.0f};fontFamily={font};")
            vertex(escape(s.label or ""), style, s.x - s.r, s.y - s.r, 2 * s.r, 2 * s.r, None, s.id)
        elif isinstance(s, Badge):
            style = (f"ellipse;whiteSpace=wrap;html=1;aspect=fixed;fillColor={s.color};strokeColor={s.ring};strokeWidth=2;"
                     f"fontColor={s.text_color};fontStyle=1;fontSize={s.r:.0f};" + (_font_style(s.family) or f"fontFamily={font};"))
            vertex(str(s.n), style, s.x - s.r, s.y - s.r, 2 * s.r, 2 * s.r, None)
        elif isinstance(s, (Glyph, Path, Halo)):
            if isinstance(s, Glyph):
                pad = s.size * 0.25 if s.glow else s.size * 0.05
                box = (s.x - pad, s.y - pad, s.size + 2 * pad, s.size + 2 * pad)
            elif isinstance(s, Halo):
                box = (s.x - s.rx, s.y - s.ry, 2 * s.rx, 2 * s.ry)
            else:
                box = s.bbox
            if box[2] <= 0 or box[3] <= 0:
                continue
            img = _svg_cell(sc.background, s, *box)
            style = f"shape=image;image=data:image/svg+xml,{img};imageAspect=0;html=1;"
            vertex("", style, *box, None, s.id if isinstance(s, Glyph) else None)
    return (f'<diagram id="p{index}" name={quoteattr(name)}><mxGraphModel dx="{sc.w:.0f}" dy="{sc.h:.0f}" grid="0" '
            f'gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" '
            f'pageWidth="{sc.w:.0f}" pageHeight="{sc.h:.0f}" background="{sc.background}" math="0" shadow="0">'
            f'<root>{"".join(cells)}</root></mxGraphModel></diagram>')
