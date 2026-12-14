"""draw.io renderer: a native, editable .drawio file. Groups are real containers
(move a group and its contents move with it); icons are embedded, so the file
opens the same anywhere, offline, without draw.io's own shape libraries."""
from __future__ import annotations

from html import escape
from xml.sax.saxutils import quoteattr

from ..layout import Box, layout
from ..spec import Doc, Page
from ..themes import THEMES, Theme
from . import HEADER, MARGIN, icon_b64


class Cells:
    def __init__(self) -> None:
        self.xml: list[str] = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
        self.n = 0

    def new_id(self) -> str:
        self.n += 1
        return f"c{self.n}"

    def vertex(self, value: str, style: str, b: Box, parent: str = "1", cid: str | None = None) -> str:
        cid = cid or self.new_id()
        self.xml.append(f'<mxCell id={quoteattr(cid)} value={quoteattr(value)} style={quoteattr(style)} '
                        f'vertex="1" parent={quoteattr(parent)}><mxGeometry x="{b.x:.1f}" y="{b.y:.1f}" '
                        f'width="{b.w:.1f}" height="{b.h:.1f}" as="geometry"/></mxCell>')
        return cid

    def edge(self, value: str, style: str, src: str, dst: str, points: list[tuple[float, float]]) -> None:
        pts = "".join(f'<mxPoint x="{x:.1f}" y="{y:.1f}"/>' for x, y in points)
        arr = f'<Array as="points">{pts}</Array>' if pts else ""
        self.xml.append(f'<mxCell id={quoteattr(self.new_id())} value={quoteattr(value)} style={quoteattr(style)} '
                        f'edge="1" parent="1" source={quoteattr(src)} target={quoteattr(dst)}>'
                        f'<mxGeometry relative="1" as="geometry">{arr}</mxGeometry></mxCell>')


def _img(icon: str) -> str:
    return f"shape=image;image=data:image/svg+xml,{icon_b64(icon)};imageAspect=1;aspect=fixed;"


def _label(label: str, sub: str | None, sub_color: str) -> str:
    v = f"<b>{escape(label)}</b>"
    if sub:
        v += f'<br><font style="font-size:11px" color="{sub_color}">{escape(sub)}</font>'
    return v


def page_xml(p: Page, t: Theme, index: int) -> str:
    d = p.components[0]
    L = layout(d, t)
    head = HEADER if p.title else 0
    ox, oy = MARGIN, MARGIN + head
    c = Cells()
    font = t.font.split(",")[0]
    if p.title:
        c.vertex(f"<b>{escape(p.title)}</b>" + (f'<br><font style="font-size:13px" color="{t.muted}">{escape(p.subtitle)}</font>' if p.subtitle else ""),
                 f"text;html=1;align=left;verticalAlign=top;fontSize=22;fontColor={t.title};fontFamily={font};",
                 Box(MARGIN, MARGIN - 6, max(400, L.width), 56))

    parent_of = {ch: g.id for g in d.groups for ch in g.children}
    abs_box = {**L.groups, **L.nodes}

    def rel(i: str) -> tuple[str, Box]:
        b = abs_box[i]
        par = parent_of.get(i)
        if par:
            pb = abs_box[par]
            return par, Box(b.x - pb.x, b.y - pb.y, b.w, b.h)
        return "1", Box(b.x + ox, b.y + oy, b.w, b.h)

    # groups: parents before children
    def depth(i: str) -> int:
        return 0 if i not in parent_of else 1 + depth(parent_of[i])
    for g in sorted(d.groups, key=lambda g: depth(g.id)):
        st = t.group(g.kind)
        par, b = rel(g.id)
        style = (f"rounded=0;whiteSpace=wrap;html=1;container=1;collapsible=0;recursiveResize=0;"
                 f"fillColor={st.fill};strokeColor={st.stroke};dashed={int(st.dashed)};"
                 f"verticalAlign=top;align=left;spacingLeft={36 if st.icon else 12};spacingTop=4;"
                 f"fontStyle=1;fontSize=12;fontColor={t.text};fontFamily={font};")
        c.vertex(escape(g.label), style, b, par, cid=g.id)
        if st.icon:
            c.vertex("", _img(st.icon) + "connectable=0;", Box(0, 0, 28, 28), g.id)

    for n in d.nodes:
        par, b = rel(n.id)
        if t.node_mode == "icon" and n.icon:
            # the node is the icon; its label hangs below it
            s = t.icon_size
            style = (_img(n.icon) + f"verticalLabelPosition=bottom;labelPosition=center;verticalAlign=top;"
                     f"align=center;html=1;fontSize=13;fontColor={t.text};fontFamily={font};spacingTop=-2;")
            c.vertex(_label(n.label, n.sublabel, t.muted), style, Box(b.x + (b.w - s) / 2, b.y, s, s), par, cid=n.id)
            continue
        dark = t.node_mode == "box"
        fill, stroke = (t.node_fill, t.node_stroke) if t.node_mode != "icon" else ("#F4F6F8", "#B4BCC8")
        has_icon = t.node_mode == "box-icon" and n.icon
        style = (f"rounded=1;arcSize={t.node_radius * 2};whiteSpace=wrap;html=1;fillColor={fill};strokeColor={stroke};"
                 f"fontColor={'#FFFFFF' if dark else t.text};fontSize=13;fontFamily={font};"
                 + (f"align=left;spacingLeft={t.icon_size + 20};" if has_icon else ""))
        c.vertex(_label(n.label, n.sublabel, "#C9D3E0" if dark else t.muted), style, b, par, cid=n.id)
        if has_icon:
            c.vertex("", _img(n.icon) + "connectable=0;", Box(12, (b.h - t.icon_size) / 2, t.icon_size, t.icon_size), n.id)

    for e in L.edges:
        style = (f"edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;endArrow=block;endFill=1;strokeColor={t.edge};"
                 f"strokeWidth=1.4;fontSize=11;fontColor={t.muted};fontFamily={font};labelBackgroundColor={t.background};"
                 f"dashed={int(e.style == 'dashed')};")
        mids = [(x + ox, y + oy) for x, y in e.points[1:-1]]
        c.edge(escape(e.label or ""), style, e.src, e.dst, mids)

    w, h = L.width + 2 * MARGIN, L.height + 2 * MARGIN + head
    name = escape(p.title or f"Page {index + 1}")
    return (f'<diagram id="p{index}" name={quoteattr(p.title or f"Page {index + 1}")}>'
            f'<mxGraphModel dx="{w:.0f}" dy="{h:.0f}" grid="0" gridSize="10" guides="1" tooltips="1" connect="1" '
            f'arrows="1" fold="1" page="1" pageScale="1" pageWidth="{w:.0f}" pageHeight="{h:.0f}" background="{t.background}" '
            f'math="0" shadow="0"><root>{"".join(c.xml)}</root></mxGraphModel></diagram>')


def render(doc: Doc, theme: str | None = None) -> str:
    t = THEMES[theme or doc.theme]
    pages = "".join(page_xml(p, t, i) for i, p in enumerate(doc.pages))
    return f'<mxfile host="slate" version="0.1">{pages}</mxfile>'
