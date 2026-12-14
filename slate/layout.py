"""Automatic layout with ELK (the engine draw.io uses). Positions every node,
nests groups, and routes edges orthogonally. Renderers only draw.

Sizes are estimated from text, so the result is deterministic and needs no
fonts or browser.
"""
from __future__ import annotations

import json
import subprocess
import textwrap
from dataclasses import dataclass
from pathlib import Path

from .spec import Diagram
from .themes import Theme

ROOT = Path(__file__).resolve().parent.parent
CHAR = 7.2        # average px per character at 13px
LINE = 16         # label line height
SUB_LINE = 14     # sublabel line height
GROUP_HEAD = 40   # room for a group's icon and label


@dataclass
class Box:
    x: float
    y: float
    w: float
    h: float


@dataclass
class EdgePath:
    src: str
    dst: str
    points: list[tuple[float, float]]
    label: str | None
    label_box: Box | None
    style: str


@dataclass
class Layout:
    nodes: dict[str, Box]
    groups: dict[str, Box]
    edges: list[EdgePath]
    width: float
    height: float


def wrap(text: str | None, width: int) -> list[str]:
    return textwrap.wrap(text, width) if text else []


def node_size(label: str, sublabel: str | None, theme: Theme) -> tuple[float, float]:
    if theme.node_mode == "icon":
        lines, sub = wrap(label, 18), wrap(sublabel, 22)
        w = max(110, max([len(l) for l in lines + sub] or [0]) * CHAR + 16)
        return w, theme.icon_size + 10 + len(lines) * LINE + len(sub) * SUB_LINE
    lines, sub = wrap(label, 22), wrap(sublabel, 28)
    text_w = max([len(l) for l in lines + sub] or [0]) * CHAR
    icon_w = theme.icon_size + 10 if theme.node_mode == "box-icon" else 0
    return max(150, text_w + icon_w + 32), max(52, 20 + len(lines) * LINE + len(sub) * SUB_LINE)


def _elk_graph(d: Diagram, theme: Theme, layer_gap: float = 80, node_gap: float = 40) -> dict:
    by_id = {n.id: n for n in d.nodes}
    groups = {g.id: g for g in d.groups}
    nested = {c for g in d.groups for c in g.children}

    def elk_node(i: str) -> dict:
        if i in groups:
            g = groups[i]
            min_w = len(g.label) * CHAR + 60
            return {"id": i, "children": [elk_node(c) for c in g.children],
                    "layoutOptions": {"elk.padding": f"[top={GROUP_HEAD},left=24,bottom=24,right=24]",
                                      # ELK spacing is per container, so every group gets the same gaps
                                      "elk.spacing.nodeNode": str(round(node_gap)),
                                      "elk.layered.spacing.nodeNodeBetweenLayers": str(round(layer_gap)),
                                      "elk.nodeSize.constraints": "MINIMUM_SIZE",
                                      "elk.nodeSize.minimum": f"({min_w},80)"}}
        n = by_id[i]
        if theme.node_mode == "icon" and n.icon:
            # the icon is the node, so edges meet it; the label hangs below and ELK
            # keeps room for it
            lw, lh = node_size(n.label, n.sublabel, theme)
            return {"id": i, "width": theme.icon_size, "height": theme.icon_size,
                    "labels": [{"text": n.label, "width": lw, "height": lh - theme.icon_size - 4}],
                    "layoutOptions": {"elk.nodeLabels.placement": "[H_CENTER, V_BOTTOM, OUTSIDE]"}}
        w, h = node_size(n.label, n.sublabel, theme)
        return {"id": i, "width": w, "height": h}

    top = [i for i in [g.id for g in d.groups] + [n.id for n in d.nodes] if i not in nested]
    edges = []
    for k, e in enumerate(d.edges):
        ed = {"id": f"e{k}", "sources": [e.src], "targets": [e.dst]}
        if e.label:
            ed["labels"] = [{"text": e.label, "width": len(e.label) * 6.6 + 8, "height": 16}]
        edges.append(ed)
    return {
        "id": "root",
        "layoutOptions": {
            "elk.algorithm": "layered",
            "elk.direction": "DOWN" if d.direction == "down" else "RIGHT",
            "elk.hierarchyHandling": "INCLUDE_CHILDREN",
            "elk.edgeRouting": "ORTHOGONAL",
            "elk.layered.spacing.nodeNodeBetweenLayers": str(round(layer_gap)),
            "elk.spacing.nodeNode": str(round(node_gap)),
            "elk.spacing.edgeNode": "24",
            "elk.spacing.edgeEdge": "16",
            "elk.spacing.edgeLabel": "6",
            "elk.spacing.labelNode": "6",
            "elk.layered.nodePlacement.strategy": "NETWORK_SIMPLEX",
            "elk.json.shapeCoords": "ROOT",
            "elk.json.edgeCoords": "ROOT",
            "elk.padding": "[top=0,left=0,bottom=0,right=0]",
        },
        "children": [elk_node(i) for i in top],
        "edges": edges,
    }


def layout(d: Diagram, theme: Theme, fit: tuple[float, float] | None = None) -> Layout:
    """Lay out a diagram. direction "auto" tries left-to-right and top-to-bottom
    and keeps whichever fills `fit` (the space on the page) at the larger scale."""
    if d.direction == "auto":
        from dataclasses import replace
        if not fit:
            return _layout(replace(d, direction="right"), theme)
        tries = [_fitted(replace(d, direction=dr), theme, fit) for dr in ("right", "down")]
        return max(tries, key=lambda L: _scale(L, fit))
    return _fitted(d, theme, fit) if fit else _layout(d, theme)


def _scale(L: Layout, fit: tuple[float, float]) -> float:
    return min(fit[0] / max(L.width, 1), fit[1] / max(L.height, 1))


def _fitted(d: Diagram, theme: Theme, fit: tuple[float, float], rounds: int = 5) -> Layout:
    """Lay out to the shape of the page, not the diagram's natural shape: spread
    nodes along whichever axis is short until the proportions match, so the
    diagram fills the space when it is scaled up instead of floating in it."""
    target = fit[0] / fit[1]
    layer_gap, node_gap = 80.0, 40.0
    best = L = _layout(d, theme, layer_gap, node_gap)
    for _ in range(rounds):
        ratio = L.width / max(L.height, 1)
        if abs(ratio / target - 1) < 0.08:
            break
        across = d.direction != "down"  # for left-to-right flow, nodeNode spacing is vertical
        too_wide = ratio > target
        # grow the gaps on the short axis; shrink the long one a little
        grow, shrink = (min(ratio / target, 3.0), 0.85) if too_wide else (min(target / ratio, 3.0), 0.85)
        if too_wide == across:
            node_gap = min(node_gap * grow, 150)
            layer_gap = max(layer_gap * shrink, 44)
        else:
            layer_gap = min(layer_gap * grow, 400)
            node_gap = max(node_gap * shrink, 28)
        L = _layout(d, theme, layer_gap, node_gap)
        if _scale(L, fit) > _scale(best, fit):
            best = L
    return best


def _layout(d: Diagram, theme: Theme, layer_gap: float = 80, node_gap: float = 40) -> Layout:
    graph = _elk_graph(d, theme, layer_gap, node_gap)
    run = subprocess.run(["node", str(ROOT / "slate" / "elk.mjs")], input=json.dumps(graph),
                         capture_output=True, text=True, cwd=ROOT, check=False)
    if run.returncode:
        raise RuntimeError("ELK layout failed: " + run.stderr.strip()[-800:])
    out = json.loads(run.stdout)
    group_ids = {g.id for g in d.groups}
    nodes, groups = {}, {}

    def walk(n: dict) -> None:
        for c in n.get("children", []):
            b = Box(c["x"], c["y"], c["width"], c["height"])
            (groups if c["id"] in group_ids else nodes)[c["id"]] = b
            walk(c)
    walk(out)

    def all_edges(n: dict):
        yield from n.get("edges", [])
        for c in n.get("children", []):
            yield from all_edges(c)

    edges = []
    for ed in all_edges(out):
        k = int(ed["id"][1:])
        e = d.edges[k]
        pts: list[tuple[float, float]] = []
        for s in ed.get("sections", []):
            pts.append((s["startPoint"]["x"], s["startPoint"]["y"]))
            pts += [(b["x"], b["y"]) for b in s.get("bendPoints", [])]
            pts.append((s["endPoint"]["x"], s["endPoint"]["y"]))
        lb = None
        if ed.get("labels") and "x" in ed["labels"][0]:
            l = ed["labels"][0]
            lb = Box(l["x"], l["y"], l["width"], l["height"])
        edges.append((k, EdgePath(e.src, e.dst, pts, e.label, lb, e.style)))
    edges = [ep for _, ep in sorted(edges, key=lambda t: t[0])]
    return Layout(nodes, groups, edges, out["width"], out["height"])
