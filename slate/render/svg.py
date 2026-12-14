"""SVG renderer: a faithful preview of any page, and the base for PNG export."""
from __future__ import annotations

from html import escape

from ..layout import Box, Layout, layout, wrap
from ..spec import Diagram, Doc, Page
from ..themes import THEMES, Theme
from . import HEADER, MARGIN, icon_b64


def _text(x, y, s, size=13, color="#000", weight="normal", anchor="middle", font="Arial") -> str:
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{escape(font)}" font-size="{size}" fill="{color}" '
            f'font-weight="{weight}" text-anchor="{anchor}" dominant-baseline="central">{escape(s)}</text>')


def _icon(icon: str, x, y, size) -> str:
    return (f'<image x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" '
            f'href="data:image/svg+xml;base64,{icon_b64(icon)}"/>')


def _node(n, b: Box, t: Theme) -> str:
    out = []
    lines = wrap(n.label, 18 if t.node_mode == "icon" else 22)
    sub = wrap(n.sublabel, 22 if t.node_mode == "icon" else 28)
    if t.node_mode == "icon" and n.icon:
        s = t.icon_size
        out.append(_icon(n.icon, b.x + (b.w - s) / 2, b.y, s))
        y = b.y + s + 6 + 8
        for l in lines:
            out.append(_text(b.x + b.w / 2, y, l, 13, t.text, "bold", font=t.font)); y += 16
        for l in sub:
            out.append(_text(b.x + b.w / 2, y, l, 11, t.muted, font=t.font)); y += 14
        return "".join(out)
    # a box: functional, hybrid, or a technical node without an icon
    dark = t.node_mode == "box"
    fill, stroke = (t.node_fill, t.node_stroke) if t.node_mode != "icon" else ("#F4F6F8", "#B4BCC8")
    out.append(f'<rect x="{b.x:.1f}" y="{b.y:.1f}" width="{b.w:.1f}" height="{b.h:.1f}" rx="{t.node_radius}" '
               f'fill="{fill}" stroke="{stroke}" stroke-width="1"/>')
    has_icon = t.node_mode == "box-icon" and n.icon
    tx = b.x + (t.icon_size + 22 if has_icon else b.w / 2)
    anchor = "start" if has_icon else "middle"
    if has_icon:
        out.append(_icon(n.icon, b.x + 12, b.y + (b.h - t.icon_size) / 2, t.icon_size))
    total = len(lines) * 16 + len(sub) * 14
    y = b.y + (b.h - total) / 2 + 8
    color, muted = ("#FFFFFF", "#C9D3E0") if dark else (t.text, t.muted)
    for l in lines:
        out.append(_text(tx, y, l, 13, color, "bold", anchor, t.font)); y += 16
    for l in sub:
        out.append(_text(tx, y, l, 11, muted, "normal", anchor, t.font)); y += 14
    return "".join(out)


def _group(g, b: Box, t: Theme) -> str:
    st = t.group(g.kind)
    dash = ' stroke-dasharray="6 4"' if st.dashed else ""
    out = [f'<rect x="{b.x:.1f}" y="{b.y:.1f}" width="{b.w:.1f}" height="{b.h:.1f}" fill="{st.fill}" '
           f'stroke="{st.stroke}" stroke-width="1.2"{dash}/>']
    lx = b.x + 12
    if st.icon:
        out.append(_icon(st.icon, b.x, b.y, 28))
        lx = b.x + 36
    out.append(_text(lx, b.y + 14, g.label, 12, t.text if st.icon else t.muted, "bold", "start", t.font))
    return "".join(out)


def _edge(e, t: Theme) -> str:
    if len(e.points) < 2:
        return ""
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in e.points)
    dash = ' stroke-dasharray="5 4"' if e.style == "dashed" else ""
    out = [f'<polyline points="{pts}" fill="none" stroke="{t.edge}" stroke-width="1.4"{dash} marker-end="url(#arrow)"/>']
    if e.label and e.label_box:
        lb = e.label_box
        out.append(f'<rect x="{lb.x - 2:.1f}" y="{lb.y:.1f}" width="{lb.w + 4:.1f}" height="{lb.h:.1f}" fill="{t.background}" opacity="0.9"/>')
        out.append(_text(lb.x + lb.w / 2, lb.y + lb.h / 2, e.label, 11, t.muted, font=t.font))
    return "".join(out)


def diagram_svg(d: Diagram, t: Theme, ox: float, oy: float) -> tuple[str, Layout]:
    L = layout(d, t)
    groups = {g.id: g for g in d.groups}
    nodes = {n.id: n for n in d.nodes}
    body = [f'<g transform="translate({ox},{oy})">']
    for gid, b in sorted(L.groups.items(), key=lambda kv: -kv[1].w * kv[1].h):  # outermost first
        body.append(_group(groups[gid], b, t))
    body += [_edge(e, t) for e in L.edges]
    body += [_node(nodes[i], b, t) for i, b in L.nodes.items()]
    body.append("</g>")
    return "".join(body), L


def page_svg(p: Page, t: Theme) -> str:
    head = HEADER if p.title else 0
    body, L = diagram_svg(p.components[0], t, MARGIN, MARGIN + head)
    w, h = L.width + 2 * MARGIN, L.height + 2 * MARGIN + head
    title = ""
    if p.title:
        title = _text(MARGIN, MARGIN + 12, p.title, 22, t.title, "bold", "start", t.font)
        if p.subtitle:
            title += _text(MARGIN, MARGIN + 38, p.subtitle, 13, t.muted, "normal", "start", t.font)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="{h:.0f}" viewBox="0 0 {w:.0f} {h:.0f}">'
            f'<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse">'
            f'<path d="M0,1 L9,5 L0,9 z" fill="{t.edge}"/></marker></defs>'
            f'<rect width="100%" height="100%" fill="{t.background}"/>{title}{body}</svg>')


def render(doc: Doc, theme: str | None = None) -> list[str]:
    t = THEMES[theme or doc.theme]
    return [page_svg(p, t) for p in doc.pages]
