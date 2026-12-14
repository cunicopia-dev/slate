"""Automatic layout with ELK (the engine draw.io uses), chosen by optimization.

slate doesn't take ELK's first answer. It builds a batch of candidate layouts
(direction, spacing, whether to keep the author's order) in one ELK run, then
scores each one on the page it has to fit:

  legibility   how large the diagram can be drawn in the space (the main term)
  crossings    edges crossing each other
  bends        corners in edge routes
  fill         how much of the space the diagram uses

Every edge gets its own port on the side it leaves and the side it arrives,
so arrows into a busy node spread out instead of piling onto one point.

Sizes are estimated from text, so the result is deterministic and needs no
fonts or browser.
"""
from __future__ import annotations

import json
import subprocess
import textwrap
from dataclasses import dataclass, replace
from pathlib import Path

from .spec import Diagram
from .themes import Theme

ROOT = Path(__file__).resolve().parent.parent
GROUP_HEAD = 44   # room for a group's icon and label
MAX_SCALE = 1.6   # beyond this a diagram stops getting more legible, just bigger

# spacing candidates: (between layers, between nodes in a layer)
SPACINGS = [(80, 40), (60, 70), (56, 110), (50, 150), (110, 40), (160, 50)]
ORDERS = ["NONE", "NODES_AND_EDGES"]
# NETWORK_SIMPLEX gives straighter edges but crashes on some nested top-to-bottom graphs
PLACEMENTS = ["NETWORK_SIMPLEX", "BRANDES_KOEPF"]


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
    crossings: int = 0
    bends: int = 0


def wrap(text: str | None, width: int) -> list[str]:
    return textwrap.wrap(text, width) if text else []


def char_w(size: int) -> float:
    return size * 0.55


def line_h(size: int) -> float:
    return round(size * 1.3)


def node_size(label: str, sublabel: str | None, theme: Theme) -> tuple[float, float]:
    ls, ss = theme.label_size, theme.sub_size
    if theme.node_mode == "icon":
        lines, sub = wrap(label, 18), wrap(sublabel, 22)
        w = max(theme.icon_size + 40, max([len(l) * char_w(ls) for l in lines] + [len(l) * char_w(ss) for l in sub] or [0]) + 16)
        return w, theme.icon_size + 10 + len(lines) * line_h(ls) + len(sub) * line_h(ss)
    lines, sub = wrap(label, 22), wrap(sublabel, 28)
    text_w = max([len(l) * char_w(ls) for l in lines] + [len(l) * char_w(ss) for l in sub] or [0])
    icon_w = theme.icon_size + 12 if theme.node_mode == "box-icon" else 0
    return max(160, text_w + icon_w + 36), max(56, 22 + len(lines) * line_h(ls) + len(sub) * line_h(ss))


def _elk_graph(d: Diagram, theme: Theme, layer_gap: float, node_gap: float, order: str,
               placement: str = "NETWORK_SIMPLEX") -> dict:
    by_id = {n.id: n for n in d.nodes}
    groups = {g.id: g for g in d.groups}
    nested = {c for g in d.groups for c in g.children}
    down = d.direction == "down"
    out_side, in_side = ("SOUTH", "NORTH") if down else ("EAST", "WEST")

    # one port per edge end, so endpoints spread along a side
    ports: dict[str, list[dict]] = {}
    for k, e in enumerate(d.edges):
        ports.setdefault(e.src, []).append({"id": f"{e.src}::o{k}", "width": 0, "height": 0,
                                            "layoutOptions": {"elk.port.side": out_side}})
        ports.setdefault(e.dst, []).append({"id": f"{e.dst}::i{k}", "width": 0, "height": 0,
                                            "layoutOptions": {"elk.port.side": in_side}})
    port_opts = {"elk.portConstraints": "FIXED_SIDE", "elk.spacing.portPort": "14"}

    def elk_node(i: str) -> dict:
        if i in groups:
            g = groups[i]
            min_w = len(g.label) * char_w(13) + 64
            return {"id": i, "children": [elk_node(c) for c in g.children], "ports": ports.get(i, []),
                    "layoutOptions": {"elk.padding": f"[top={GROUP_HEAD},left=28,bottom=28,right=28]",
                                      # ELK spacing is per container, so every group gets the same gaps
                                      "elk.spacing.nodeNode": str(round(node_gap)),
                                      "elk.layered.spacing.nodeNodeBetweenLayers": str(round(layer_gap)),
                                      "elk.nodeSize.constraints": "MINIMUM_SIZE",
                                      "elk.nodeSize.minimum": f"({min_w},80)", **port_opts}}
        n = by_id[i]
        if theme.node_mode == "icon" and n.icon and not down:
            # the icon is the node, so edges meet it; the label hangs below and ELK keeps room for it
            lw, lh = node_size(n.label, n.sublabel, theme)
            return {"id": i, "width": theme.icon_size, "height": theme.icon_size, "ports": ports.get(i, []),
                    "labels": [{"text": n.label, "width": lw, "height": lh - theme.icon_size - 4}],
                    "layoutOptions": {"elk.nodeLabels.placement": "[H_CENTER, V_BOTTOM, OUTSIDE]", **port_opts}}
        w, h = node_size(n.label, n.sublabel, theme)
        return {"id": i, "width": w, "height": h, "ports": ports.get(i, []), "layoutOptions": port_opts}

    top = [i for i in [g.id for g in d.groups] + [n.id for n in d.nodes] if i not in nested]
    edges = []
    for k, e in enumerate(d.edges):
        ed = {"id": f"e{k}", "sources": [f"{e.src}::o{k}"], "targets": [f"{e.dst}::i{k}"]}
        if e.label:
            ed["labels"] = [{"text": e.label, "width": len(e.label) * char_w(theme.sub_size) + 10,
                             "height": line_h(theme.sub_size)}]
        edges.append(ed)
    return {
        "id": "root",
        "layoutOptions": {
            "elk.algorithm": "layered",
            "elk.direction": "DOWN" if down else "RIGHT",
            "elk.hierarchyHandling": "INCLUDE_CHILDREN",
            "elk.edgeRouting": "ORTHOGONAL",
            "elk.layered.spacing.nodeNodeBetweenLayers": str(round(layer_gap)),
            "elk.spacing.nodeNode": str(round(node_gap)),
            "elk.spacing.edgeNode": "26",
            "elk.spacing.edgeEdge": "18",
            "elk.layered.spacing.edgeEdgeBetweenLayers": "14",
            "elk.spacing.edgeLabel": "6",
            "elk.spacing.labelNode": "6",
            "elk.layered.nodePlacement.strategy": placement,
            "elk.layered.crossingMinimization.strategy": "LAYER_SWEEP",
            "elk.layered.thoroughness": "20",
            "elk.layered.unnecessaryBendpoints": "false",
            "elk.layered.considerModelOrder.strategy": order,
            "elk.json.shapeCoords": "ROOT",
            "elk.json.edgeCoords": "ROOT",
            "elk.padding": "[top=0,left=0,bottom=0,right=0]",
        },
        "children": [elk_node(i) for i in top],
        "edges": edges,
    }


def _run(graphs: list[dict]) -> list[dict]:
    run = subprocess.run(["node", str(ROOT / "slate" / "elk.mjs")], input=json.dumps(graphs),
                         capture_output=True, text=True, cwd=ROOT, check=False)
    if run.returncode:
        raise RuntimeError("ELK layout failed: " + run.stderr.strip()[-800:])
    return json.loads(run.stdout)


def _parse(d: Diagram, out: dict) -> Layout:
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
    paths = [ep for _, ep in sorted(edges, key=lambda t: t[0])]
    L = Layout(nodes, groups, paths, out["width"], out["height"])
    L.crossings = crossings(paths)
    L.bends = sum(max(0, len(p.points) - 2) for p in paths)
    return L


def crossings(paths: list[EdgePath]) -> int:
    """Edges crossing each other. Orthogonal segments, so a crossing is a
    horizontal segment meeting a vertical one strictly inside both."""
    segs = []
    for k, p in enumerate(paths):
        for (x1, y1), (x2, y2) in zip(p.points, p.points[1:]):
            segs.append((k, x1, y1, x2, y2))
    hs = [(k, min(x1, x2), max(x1, x2), y1) for k, x1, y1, x2, y2 in segs if abs(y1 - y2) < 0.5 and abs(x1 - x2) > 0.5]
    vs = [(k, x1, min(y1, y2), max(y1, y2)) for k, x1, y1, x2, y2 in segs if abs(x1 - x2) < 0.5 and abs(y1 - y2) > 0.5]
    n = 0
    for kh, xa, xb, y in hs:
        for kv, x, ya, yb in vs:
            if kh != kv and xa + 1 < x < xb - 1 and ya + 1 < y < yb - 1:
                n += 1
    return n


def scale_for(L: Layout, fit: tuple[float, float]) -> float:
    return min(fit[0] / max(L.width, 1), fit[1] / max(L.height, 1), MAX_SCALE)


def score(L: Layout, fit: tuple[float, float] | None) -> float:
    """Higher is better. Legibility dominates; crossings and bends are penalties;
    a layout that leaves most of its space empty loses a little."""
    if fit:
        s = scale_for(L, fit)
        fill = (L.width * s * L.height * s) / (fit[0] * fit[1])
    else:
        s, fill = 1.0, 1.0
    return s * (1 - min(0.6, 0.06 * L.crossings + 0.004 * L.bends)) * (0.85 + 0.15 * fill)


def layout(d: Diagram, theme: Theme, fit: tuple[float, float] | None = None) -> Layout:
    """The best of a batch of candidate layouts for this diagram and space.
    direction "auto" tries both left-to-right and top-to-bottom."""
    directions = ["right", "down"] if d.direction == "auto" else [d.direction]
    spacings = SPACINGS if fit else SPACINGS[:1]
    cands = [(replace(d, direction=dr), lg, ng, order, pl)
             for dr in directions for lg, ng in spacings for order in ORDERS for pl in PLACEMENTS]
    outs = _run([_elk_graph(dd, theme, lg, ng, order, pl) for dd, lg, ng, order, pl in cands])
    # a layout that leaves any edge unrouted is wrong, however good it scores
    layouts = [L for L in (_parse(dd, o) for (dd, *_), o in zip(cands, outs) if "error" not in o)
               if all(len(e.points) >= 2 for e in L.edges)]
    if not layouts:
        raise RuntimeError("ELK could not lay out this diagram: " + outs[0].get("error", "unknown error"))
    return max(layouts, key=lambda L: score(L, fit))
