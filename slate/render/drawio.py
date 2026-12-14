"""draw.io renderer: draws a Scene as native, editable cells. Rects with ids
are real containers (move one and its contents follow); lines between ids are
real connectors; icons are embedded, so the file works offline."""
from __future__ import annotations

from html import escape
from xml.sax.saxutils import quoteattr

from ..scene import Badge, Circle, Icon, Line, Rect, Scene, Text
from . import icon_b64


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

    for s in sc.shapes:
        if isinstance(s, Rect):
            style = (f"rounded={int(s.radius > 0)};arcSize={min(50, s.radius * 2):.0f};whiteSpace=wrap;html=1;"
                     f"fillColor={s.fill};strokeColor={s.stroke};strokeWidth={s.stroke_w};dashed={int(s.dashed)};"
                     f"fontFamily={font};" + ("container=1;collapsible=0;recursiveResize=0;" if s.id and not s.label else ""))
            value = _label(s.label, s.sublabel, s.label_size, s.sub_size, s.label_color, s.sub_color) if s.label else ""
            vertex(value, style, s.x, s.y, s.w, s.h, s.parent, s.id)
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
            style = (f"edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;strokeColor={s.color};strokeWidth={s.width};"
                     f"endArrow={'block' if s.arrow else 'none'};endFill=1;dashed={int(s.dashed)};fontSize={s.label_size:.0f};"
                     f"fontColor=#5B6577;fontFamily={font};labelBackgroundColor=#FFFFFF;")
            attached = s.src in pos and s.dst in pos
            ends = f' source={quoteattr(s.src)} target={quoteattr(s.dst)}' if attached else ""
            mids = s.points[1:-1] if attached else []
            pts = "".join(f'<mxPoint x="{x:.1f}" y="{y:.1f}"/>' for x, y in mids)
            geo = f'<Array as="points">{pts}</Array>' if pts else ""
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
            style = (f"ellipse;whiteSpace=wrap;html=1;aspect=fixed;fillColor={s.color};strokeColor=#FFFFFF;strokeWidth=2;"
                     f"fontColor=#FFFFFF;fontStyle=1;fontSize={s.r:.0f};fontFamily={font};")
            vertex(str(s.n), style, s.x - s.r, s.y - s.r, 2 * s.r, 2 * s.r, None)
    return (f'<diagram id="p{index}" name={quoteattr(name)}><mxGraphModel dx="{sc.w:.0f}" dy="{sc.h:.0f}" grid="0" '
            f'gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" '
            f'pageWidth="{sc.w:.0f}" pageHeight="{sc.h:.0f}" background="{sc.background}" math="0" shadow="0">'
            f'<root>{"".join(cells)}</root></mxGraphModel></diagram>')
