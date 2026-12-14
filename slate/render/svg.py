"""SVG renderer: a faithful preview of any page, and the base for PNG export."""
from __future__ import annotations

from html import escape

from ..frame import BADGE_R, MARGIN, STEP_FONT, STEP_LINE, diagram_space, frame
from ..layout import Box, layout, line_h, wrap
from ..spec import Diagram, Doc, Page
from ..themes import THEMES, Theme
from . import icon_b64


def _text(x, y, s, size=13, color="#000", weight="normal", anchor="middle", font="Arial") -> str:
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{escape(font)}" font-size="{size}" fill="{color}" '
            f'font-weight="{weight}" text-anchor="{anchor}" dominant-baseline="central">{escape(s)}</text>')


def _icon(icon: str, x, y, size) -> str:
    return (f'<image x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" '
            f'href="data:image/svg+xml;base64,{icon_b64(icon)}"/>')


def _node(n, b: Box, t: Theme) -> str:
    out = []
    ls, ss = t.label_size, t.sub_size
    lines = wrap(n.label, 18 if t.node_mode == "icon" else 22)
    sub = wrap(n.sublabel, 22 if t.node_mode == "icon" else 28)
    if t.node_mode == "icon" and n.icon:
        s_ = t.icon_size
        out.append(_icon(n.icon, b.x + (b.w - s_) / 2, b.y, s_))
        y = b.y + s_ + 6 + line_h(ls) / 2
        for l in lines:
            out.append(_text(b.x + b.w / 2, y, l, ls, t.text, "bold", font=t.font)); y += line_h(ls)
        y += (line_h(ss) - line_h(ls)) / 2
        for l in sub:
            out.append(_text(b.x + b.w / 2, y, l, ss, t.muted, font=t.font)); y += line_h(ss)
        return "".join(out)
    # a box: functional, hybrid, or a technical node without an icon
    dark = t.node_mode == "box"
    fill, stroke = (t.node_fill, t.node_stroke) if t.node_mode != "icon" else ("#F4F6F8", "#B4BCC8")
    out.append(f'<rect x="{b.x:.1f}" y="{b.y:.1f}" width="{b.w:.1f}" height="{b.h:.1f}" rx="{t.node_radius}" '
               f'fill="{fill}" stroke="{stroke}" stroke-width="1"/>')
    has_icon = t.node_mode == "box-icon" and n.icon
    tx = b.x + (t.icon_size + 24 if has_icon else b.w / 2)
    anchor = "start" if has_icon else "middle"
    if has_icon:
        out.append(_icon(n.icon, b.x + 12, b.y + (b.h - t.icon_size) / 2, t.icon_size))
    total = len(lines) * line_h(ls) + len(sub) * line_h(ss)
    y = b.y + (b.h - total) / 2 + line_h(ls) / 2
    color, muted = ("#FFFFFF", "#C9D3E0") if dark else (t.text, t.muted)
    for l in lines:
        out.append(_text(tx, y, l, ls, color, "bold", anchor, t.font)); y += line_h(ls)
    y += (line_h(ss) - line_h(ls)) / 2
    for l in sub:
        out.append(_text(tx, y, l, ss, muted, "normal", anchor, t.font)); y += line_h(ss)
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
    out.append(_text(lx, b.y + 14, g.label, 13, t.text if st.icon else t.muted, "bold", "start", t.font))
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
        out.append(_text(lb.x + lb.w / 2, lb.y + lb.h / 2, e.label, t.sub_size, t.muted, font=t.font))
    return "".join(out)


def _badge(n: int, x: float, y: float, t: Theme) -> str:
    r = BADGE_R
    return (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{t.badge}" stroke="#FFFFFF" stroke-width="2"/>'
            + _text(x, y + 0.5, str(n), 14, "#FFFFFF", "bold", font=t.font))


def page_svg(p: Page, t: Theme) -> str:
    d = p.components[0]
    L = layout(d, t, diagram_space(p))
    f = frame(p, L)
    groups = {g.id: g for g in d.groups}
    nodes = {n.id: n for n in d.nodes}
    body = [f'<g transform="translate({f.ox:.1f},{f.oy:.1f}) scale({f.scale:.4f})">']
    for gid, b in sorted(L.groups.items(), key=lambda kv: -kv[1].w * kv[1].h):  # outermost first
        body.append(_group(groups[gid], b, t))
    body += [_edge(e, t) for e in L.edges]
    body += [_node(nodes[i], b, t) for i, b in L.nodes.items()]
    body.append("</g>")

    title = ""
    if p.title:
        title = _text(MARGIN, f.title_y + f.title_size / 2, p.title, f.title_size, t.title, "bold", "start", t.font)
        if p.subtitle:
            title += _text(MARGIN, f.title_y + f.title_size + 18, p.subtitle, f.subtitle_size, t.muted, "normal", "start", t.font)

    panel = ""
    if f.panel:
        b = f.panel
        panel = f'<rect x="{b.x:.1f}" y="{b.y:.1f}" width="{b.w:.1f}" height="{b.h:.1f}" fill="{t.panel}"/>'
        for st in f.steps:
            panel += _badge(st.n, b.x + 28 + BADGE_R, st.y + BADGE_R - 3, t)
            ty = st.y + STEP_LINE / 2 - 3
            for line in st.lines:
                panel += _text(b.x + 28 + 2 * BADGE_R + 14, ty, line, STEP_FONT, t.text, "normal", "start", t.font)
                ty += STEP_LINE
    markers = "".join(_badge(st.n, st.at[0], st.at[1], t) for st in f.steps if st.at)

    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{f.w:.0f}" height="{f.h:.0f}" viewBox="0 0 {f.w:.0f} {f.h:.0f}">'
            f'<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse">'
            f'<path d="M0,1 L9,5 L0,9 z" fill="{t.edge}"/></marker></defs>'
            f'<rect width="100%" height="100%" fill="{t.background}"/>{title}{"".join(body)}{panel}{markers}</svg>')


def render(doc: Doc, theme: str | None = None) -> list[str]:
    t = THEMES[theme or doc.theme]
    return [page_svg(p, t) for p in doc.pages]
