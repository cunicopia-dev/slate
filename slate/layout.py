"""Architecture layout.

Two strategies, both scored against the region the diagram has to fill:

  flat    ELK's layered algorithm over the whole graph (the engine draw.io uses).
  lanes   when a container holds two or more role groups ("Serving path",
          "Data refresh"), each group is laid out on its own and the groups are
          stacked, so the diagram grows down instead of across. Edges between
          lanes are routed through the free corridors: the gap column beside a
          node and the gutter rows between lanes.

Candidates vary direction, spacing, node order and placement. The score is the
scale the layout can be drawn at in the region (legibility), less penalties
for crossings and bends. A layout that drops an edge is never chosen.
"""
from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass, field, replace
from pathlib import Path

from .scene import Box, char_w, line_h, wrap_to
from .spec import Architecture, Group, Node
from .themes import Theme

ROOT = Path(__file__).resolve().parent.parent
GROUP_HEAD = 46   # room for a group's icon and label
PAD = 28          # inside a group
LANE_GAP = 40     # between stacked lanes: the gutter rows edges run through
SIDE_GAP = 90     # between the cloud and outside actors
MAX_SCALE = 1.5

SPACINGS = [(70, 50), (56, 80), (90, 40), (50, 120)]
ORDERS = ["NONE", "NODES_AND_EDGES"]
PLACEMENTS = ["NETWORK_SIMPLEX", "BRANDES_KOEPF"]  # the first crashes on some nested graphs


@dataclass
class EdgePath:
    src: str
    dst: str
    points: list[tuple[float, float]]
    label: str | None
    label_at: tuple[float, float] | None
    style: str


@dataclass
class Layout:
    nodes: dict[str, Box]          # icon (or box) of each node
    groups: dict[str, Box]
    edges: list[EdgePath]
    width: float
    height: float
    crossings: int = 0
    bends: int = 0
    strategy: str = "flat"
    label_boxes: dict[str, Box] = field(default_factory=dict)  # node + its label, for clearance


# ---------------------------------------------------------------- sizes
def label_lines(n: Node, t: Theme) -> tuple[list[str], list[str]]:
    return wrap_to(n.label, 170, t.label_size), wrap_to(n.sublabel or "", 190, t.sub_size)


def label_size(n: Node, t: Theme) -> tuple[float, float]:
    """The label block that hangs under an icon."""
    lines, sub = label_lines(n, t)
    w = max([len(l) * char_w(t.label_size) for l in lines] + [len(l) * char_w(t.sub_size) for l in sub] or [0])
    return w + 12, len(lines) * line_h(t.label_size) + len(sub) * line_h(t.sub_size) + 6


def box_size(n: Node, t: Theme) -> tuple[float, float]:
    """A node without an icon is a labelled box."""
    lines, sub = label_lines(n, t)
    w = max([len(l) * char_w(t.label_size) for l in lines] + [len(l) * char_w(t.sub_size) for l in sub] or [0])
    return max(150, w + 36), max(56, 22 + len(lines) * line_h(t.label_size) + len(sub) * line_h(t.sub_size))


def node_frame(n: Node, b: Box, t: Theme) -> Box:
    """The space a node really occupies: icon plus the label under it."""
    if not n.icon:
        return b
    lw, lh = label_size(n, t)
    w = max(b.w, lw)
    return Box(b.x + b.w / 2 - w / 2, b.y, w, b.h + 6 + lh)


# ---------------------------------------------------------------- ELK
def _elk_graph(d: Architecture, t: Theme, layer_gap: float, node_gap: float, order: str, placement: str) -> dict:
    by_id = {n.id: n for n in d.nodes}
    groups = {g.id: g for g in d.groups}
    nested = {c for g in d.groups for c in g.children}
    down = d.direction == "down"
    out_side, in_side = ("SOUTH", "NORTH") if down else ("EAST", "WEST")
    ports: dict[str, list[dict]] = {}
    for k, e in enumerate(d.edges):
        ports.setdefault(e.src, []).append({"id": f"{e.src}::o{k}", "width": 0, "height": 0,
                                            "layoutOptions": {"elk.port.side": out_side}})
        ports.setdefault(e.dst, []).append({"id": f"{e.dst}::i{k}", "width": 0, "height": 0,
                                            "layoutOptions": {"elk.port.side": in_side}})
    port_opts = {"elk.portConstraints": "FIXED_SIDE", "elk.spacing.portPort": "12"}
    spacing = {"elk.spacing.nodeNode": str(round(node_gap)),
               "elk.layered.spacing.nodeNodeBetweenLayers": str(round(layer_gap))}

    def elk_node(i: str) -> dict:
        if i in groups:
            g = groups[i]
            return {"id": i, "children": [elk_node(c) for c in g.children], "ports": ports.get(i, []),
                    "layoutOptions": {"elk.padding": f"[top={GROUP_HEAD},left={PAD},bottom={PAD},right={PAD}]",
                                      **spacing, **port_opts, "elk.nodeSize.constraints": "MINIMUM_SIZE",
                                      "elk.nodeSize.minimum": f"({len(g.label) * char_w(14) + 70},90)"}}
        n = by_id[i]
        if n.icon and not down:
            lw, lh = label_size(n, t)
            return {"id": i, "width": t.icon_size, "height": t.icon_size, "ports": ports.get(i, []),
                    "labels": [{"text": n.label, "width": lw, "height": lh}],
                    "layoutOptions": {"elk.nodeLabels.placement": "[H_CENTER, V_BOTTOM, OUTSIDE]", **port_opts}}
        if n.icon:  # top-to-bottom: the label is part of the node, so edges leave below it
            lw, lh = label_size(n, t)
            return {"id": i, "width": max(t.icon_size, lw), "height": t.icon_size + 6 + lh,
                    "ports": ports.get(i, []), "layoutOptions": port_opts}
        w, h = box_size(n, t)
        return {"id": i, "width": w, "height": h, "ports": ports.get(i, []), "layoutOptions": port_opts}

    top = [i for i in [g.id for g in d.groups] + [n.id for n in d.nodes] if i not in nested]
    edges = []
    for k, e in enumerate(d.edges):
        ed = {"id": f"e{k}", "sources": [f"{e.src}::o{k}"], "targets": [f"{e.dst}::i{k}"]}
        if e.label:
            ed["labels"] = [{"text": e.label, "width": len(e.label) * char_w(t.sub_size) + 10, "height": line_h(t.sub_size)}]
        edges.append(ed)
    return {"id": "root", "layoutOptions": {
        "elk.algorithm": "layered", "elk.direction": "DOWN" if down else "RIGHT",
        "elk.hierarchyHandling": "INCLUDE_CHILDREN", "elk.edgeRouting": "ORTHOGONAL", **spacing,
        "elk.spacing.edgeNode": "24", "elk.spacing.edgeEdge": "16", "elk.spacing.edgeLabel": "6",
        "elk.spacing.labelNode": "6", "elk.layered.nodePlacement.strategy": placement,
        "elk.layered.thoroughness": "20", "elk.layered.considerModelOrder.strategy": order,
        "elk.json.shapeCoords": "ROOT", "elk.json.edgeCoords": "ROOT",
        "elk.padding": "[top=0,left=0,bottom=0,right=0]"},
        "children": [elk_node(i) for i in top], "edges": edges}


def _run(graphs: list[dict]) -> list[dict]:
    run = subprocess.run(["node", str(ROOT / "slate" / "elk.mjs")], input=json.dumps(graphs),
                         capture_output=True, text=True, cwd=ROOT, check=False)
    if run.returncode:
        raise RuntimeError("ELK layout failed: " + run.stderr.strip()[-800:])
    return json.loads(run.stdout)


def _parse(d: Architecture, out: dict, t: Theme) -> Layout | None:
    if "error" in out:
        return None
    gids = {g.id for g in d.groups}
    nodes, groups = {}, {}

    def walk(n: dict) -> None:
        for c in n.get("children", []):
            (groups if c["id"] in gids else nodes)[c["id"]] = Box(c["x"], c["y"], c["width"], c["height"])
            walk(c)
    walk(out)

    def all_edges(n: dict):
        yield from n.get("edges", [])
        for c in n.get("children", []):
            yield from all_edges(c)

    paths: dict[int, EdgePath] = {}
    for ed in all_edges(out):
        k = int(ed["id"][1:])
        e = d.edges[k]
        pts = []
        for s in ed.get("sections", []):
            pts.append((s["startPoint"]["x"], s["startPoint"]["y"]))
            pts += [(b["x"], b["y"]) for b in s.get("bendPoints", [])]
            pts.append((s["endPoint"]["x"], s["endPoint"]["y"]))
        at = None
        if ed.get("labels") and "x" in ed["labels"][0]:
            lb = ed["labels"][0]
            at = (lb["x"] + lb["width"] / 2, lb["y"] + lb["height"] / 2)
        paths[k] = EdgePath(e.src, e.dst, pts, e.label, at, e.style)
    if len(paths) != len(d.edges) or any(len(p.points) < 2 for p in paths.values()):
        return None  # ELK dropped an edge: not a valid layout
    L = Layout(nodes, groups, [paths[k] for k in range(len(d.edges))], out["width"], out["height"])
    return _finish(L, d, t)


def _finish(L: Layout, d: Architecture, t: Theme) -> Layout:
    by_id = {n.id: n for n in d.nodes}
    L.label_boxes = {i: node_frame(by_id[i], b, t) for i, b in L.nodes.items()}
    L.crossings = crossings(L.edges)
    L.bends = sum(max(0, len(p.points) - 2) for p in L.edges)
    return L


# ---------------------------------------------------------------- lanes
def _descendants(gid: str, groups: dict[str, Group]) -> set[str]:
    out = set()
    for c in groups[gid].children:
        out.add(c)
        if c in groups:
            out |= _descendants(c, groups)
    return out


def _lane_parent(d: Architecture) -> Group | None:
    gids = {g.id for g in d.groups}
    for g in d.groups:
        if len(g.children) >= 2 and all(c in gids for c in g.children):
            return g
    return None


def _sub(d: Architecture, members: set[str]) -> Architecture:
    return Architecture(
        nodes=[n for n in d.nodes if n.id in members],
        groups=[g for g in d.groups if g.id in members],
        edges=[e for e in d.edges if e.src in members and e.dst in members],
        direction="right")


def _best_flat(d: Architecture, t: Theme) -> Layout:
    """The tidiest flat ELK layout of a (sub)graph."""
    if not d.edges:  # nothing to order by: a single row
        x, nodes = 0.0, {}
        for n in d.nodes:
            w = max(t.icon_size, label_size(n, t)[0]) if n.icon else box_size(n, t)[0]
            h = t.icon_size if n.icon else box_size(n, t)[1]
            nodes[n.id] = Box(x + (w - h) / 2 if n.icon else x, 0, h if n.icon else w, h)
            x += w + 50
        L = Layout(nodes, {}, [], max(x - 50, 1), max((node_frame(n, nodes[n.id], t).h for n in d.nodes), default=1))
        return _finish(L, d, t)
    cands = [(lg, ng, o, p) for lg, ng in SPACINGS for o in ORDERS for p in PLACEMENTS]
    outs = _run([_elk_graph(d, t, *c) for c in cands])
    layouts = [L for L in (_parse(d, o, t) for o in outs) if L]
    if not layouts:
        raise RuntimeError("ELK could not lay out part of this diagram")
    return min(layouts, key=lambda L: (L.crossings, L.bends, L.width * L.height))


def _move(coll: dict, dx: float, dy: float) -> None:
    for k, b in coll.items():
        coll[k] = Box(b.x + dx, b.y + dy, b.w, b.h)


def _move_paths(paths, dx: float, dy: float) -> None:
    for p in paths:
        p.points = [(x + dx, y + dy) for x, y in p.points]
        if p.label_at:
            p.label_at = (p.label_at[0] + dx, p.label_at[1] + dy)


def lanes(d: Architecture, t: Theme) -> Layout | None:
    P = _lane_parent(d)
    if not P:
        return None
    groups = {g.id: g for g in d.groups}
    parent_of = {c: g.id for g in d.groups for c in g.children}
    index = {id(e): k for k, e in enumerate(d.edges)}
    by_id = {n.id: n for n in d.nodes}

    nodes: dict[str, Box] = {}
    gbox: dict[str, Box] = {}
    frames: dict[str, Box] = {}
    edges: dict[int, EdgePath] = {}

    def take(L: Layout, members: set[str]) -> None:
        nodes.update(L.nodes)
        gbox.update(L.groups)
        frames.update(L.label_boxes)
        inner = [e for e in d.edges if e.src in members and e.dst in members]
        for e, path in zip(inner, L.edges):
            edges[index[id(e)]] = path

    # 1. each lane on its own, left to right; all lanes share one width
    lane_ls = [(lid, _best_flat(_sub(d, _descendants(lid, groups)), t)) for lid in P.children]
    lane_w = max(L.width for _, L in lane_ls) + 2 * PAD
    y = GROUP_HEAD
    lane_rows = []
    for lid, L in lane_ls:
        dx = PAD + PAD + (lane_w - 2 * PAD - L.width) / 2  # centre each lane's content in its band
        _move(L.nodes, dx, y + GROUP_HEAD); _move(L.groups, dx, y + GROUP_HEAD); _move(L.label_boxes, dx, y + GROUP_HEAD)
        _move_paths(L.edges, dx, y + GROUP_HEAD)
        take(L, _descendants(lid, groups))
        gbox[lid] = Box(PAD, y, lane_w, L.height + GROUP_HEAD + PAD)
        lane_rows.append(lid)
        y = gbox[lid].bottom + LANE_GAP
    gbox[P.id] = Box(0, 0, lane_w + 2 * PAD, y - LANE_GAP + PAD)

    # 2. wrap P in its ancestors (region, cloud...)
    top = P.id
    while top in parent_of:
        anc = parent_of[top]
        if len(groups[anc].children) != 1:
            return None  # other things beside the lanes: leave this case to the flat layout
        for coll in (nodes, gbox, frames):
            _move(coll, PAD, GROUP_HEAD)
        _move_paths(edges.values(), PAD, GROUP_HEAD)
        inner = gbox[top]
        gbox[anc] = Box(0, 0, inner.w + 2 * PAD, inner.h + GROUP_HEAD + PAD)
        top = anc

    # 3. actors outside the cloud: pure sources on the left, everything else on the right
    inside = _descendants(top, groups) | {top}
    outside = [i for i in [g.id for g in d.groups] + [n.id for n in d.nodes] if i not in inside and i not in parent_of]

    def members(i: str) -> set[str]:
        return (_descendants(i, groups) | {i}) if i in groups else {i}

    touching = {i: [e for e in d.edges if (e.src in members(i)) != (e.dst in members(i))] for i in outside}
    left = [i for i in outside if touching[i] and all(e.src in members(i) for e in touching[i])]
    right = [i for i in outside if i not in left]
    subs = {i: _best_flat(_sub(d, _descendants(i, groups)), t) for i in outside if i in groups}

    def size(i: str) -> tuple[float, float]:
        if i in groups:
            return subs[i].width + 2 * PAD, subs[i].height + GROUP_HEAD + PAD
        n = by_id[i]
        if n.icon:
            lw, lh = label_size(n, t)
            return max(t.icon_size, lw), t.icon_size + 6 + lh
        return box_size(n, t)

    left_w = max([size(i)[0] for i in left] or [0])
    ox = left_w + SIDE_GAP if left else 0
    for coll in (nodes, gbox, frames):
        _move(coll, ox, 0)
    _move_paths(edges.values(), ox, 0)
    T = gbox[top]

    def partner_y(i: str) -> float:
        ys = []
        for e in touching[i]:
            other = e.dst if e.src in members(i) else e.src
            if other in nodes:
                ys.append(nodes[other].y + nodes[other].h / 2)
        return sum(ys) / len(ys) if ys else T.y + T.h / 2

    for side, x0 in ((left, 0.0), (right, T.right + SIDE_GAP)):
        floor = 0.0
        for i in sorted(side, key=partner_y):
            w, h = size(i)
            if i in groups:
                yy = max(floor, partner_y(i) - GROUP_HEAD - t.icon_size / 2)
                gbox[i] = Box(x0, yy, w, h)
                L = subs[i]
                for coll in (L.nodes, L.groups, L.label_boxes):
                    _move(coll, x0 + PAD, yy + GROUP_HEAD)
                _move_paths(L.edges, x0 + PAD, yy + GROUP_HEAD)
                take(L, _descendants(i, groups))
            else:
                n = by_id[i]
                yy = max(floor, partner_y(i) - (t.icon_size if n.icon else h) / 2)
                if n.icon:
                    nodes[i] = Box(x0 + w / 2 - t.icon_size / 2, yy, t.icon_size, t.icon_size)
                    frames[i] = node_frame(n, nodes[i], t)
                else:
                    nodes[i] = frames[i] = Box(x0, yy, w, h)
            floor = yy + h + 30

    # 4. route every edge between lanes or across the cloud's edge
    lane_of = {}
    for lid in lane_rows:
        for m in _descendants(lid, groups):
            lane_of[m] = lid
    router = Router(nodes, frames, {l: gbox[l] for l in lane_rows}, lane_of, T)
    options = {}
    for k, e in enumerate(d.edges):
        if k not in edges:
            options[k] = router.options(e)
            edges[k] = EdgePath(e.src, e.dst, options[k][0], e.label, None, e.style)
    paths = [edges[k] for k in range(len(d.edges))]
    router.choose(paths, options)
    router.spread(paths, [paths[k] for k in options])
    everything = list(gbox.values()) + list(frames.values())
    min_y = min(b.y for b in everything)
    if min_y < 0:  # an outside actor sat above the cloud: move everything down
        for coll in (nodes, gbox, frames):
            _move(coll, 0, -min_y)
        _move_paths(paths, 0, -min_y)
        everything = list(gbox.values()) + list(frames.values())
    L = Layout(nodes, gbox, paths, max(b.right for b in everything), max(b.bottom for b in everything), strategy="lanes")
    L.label_boxes = frames
    L.crossings = crossings(paths)
    L.bends = sum(max(0, len(p.points) - 2) for p in paths)
    return L


class Router:
    """Routes the edges ELK didn't: between lanes, and across the cloud's edge.

    Lanes flow left to right, so an edge between lanes runs vertically: out of
    the side of the source that faces the other lane, through the gutter
    between them, into the facing side of the target. An edge to an actor
    outside the cloud leaves sideways and runs along the inside bottom of its
    lane to the cloud's edge. Every vertical run is checked against the nodes
    it would cross and stepped aside into a free column when blocked.
    """

    def __init__(self, nodes: dict[str, Box], frames: dict[str, Box], lanes: dict[str, Box],
                 lane_of: dict[str, str], cloud: Box) -> None:
        self.nodes, self.frames, self.lanes, self.lane_of, self.cloud = nodes, frames, lanes, lane_of, cloud

    def _blocked_v(self, x: float, y1: float, y2: float, skip: set[str]) -> bool:
        lo, hi = min(y1, y2), max(y1, y2)
        return any(f.y < hi and f.bottom > lo and f.x - 8 < x < f.right + 8
                   for i, f in self.frames.items() if i not in skip)

    def _blocked_h(self, x1: float, x2: float, y: float, skip: set[str]) -> bool:
        lo, hi = min(x1, x2), max(x1, x2)
        return any(f.x < hi and f.right > lo and f.y - 8 < y < f.bottom + 8
                   for i, f in self.frames.items() if i not in skip)

    def _free_col(self, b: Box, side: int) -> float:
        """A free column just right (side=1) or left (side=-1) of a node."""
        f = self.frames
        mid = b.y + b.h / 2
        near = [o for o in f.values() if o.y - 80 < mid < o.bottom + 80]
        if side > 0:
            nxt = [o.x for o in near if o.x > b.right + 4]
            return (b.right + min(nxt)) / 2 if nxt else b.right + 30
        prv = [o.right for o in near if o.right < b.x - 4]
        return (b.x + max(prv)) / 2 if prv else b.x - 30

    def options(self, e) -> list[list[tuple[float, float]]]:
        """Candidate routes for one edge, all orthogonal and through free space
        where possible. The search in choose() picks among them."""
        A, B = self.nodes[e.src], self.nodes[e.dst]
        FA, FB = self.frames[e.src], self.frames[e.dst]
        la, lb = self.lane_of.get(e.src), self.lane_of.get(e.dst)
        skip = {e.src, e.dst}
        ax, ay, bx, by = A.x + A.w / 2, A.y + A.h / 2, B.x + B.w / 2, B.y + B.h / 2
        out: list = []

        if la and lb and la != lb:
            down = self.lanes[lb].y > self.lanes[la].y
            upper, lower = (self.lanes[la], self.lanes[lb]) if down else (self.lanes[lb], self.lanes[la])
            row = (upper.bottom + lower.y) / 2
            # ways to leave A toward the gutter row
            exits = []
            v_start = (ax, FA.bottom) if down else (ax, A.y)
            if not self._blocked_v(ax, v_start[1], row, skip):
                exits.append([v_start, (ax, row)])
            for side in (1, -1):
                c = self._free_col(A, side)
                exits.append([(A.right if side > 0 else A.x, ay), (c, ay), (c, row)])
            # ways to arrive at B from the gutter row
            entries = []
            v_end = (bx, B.y) if down else (bx, FB.bottom)
            if not self._blocked_v(bx, row, v_end[1], skip):
                entries.append([(bx, row), v_end])
            for side in (1, -1):
                c = self._free_col(B, side)
                entries.append([(c, row), (c, by), (B.right if side > 0 else B.x, by)])
            for ex in exits:
                for en in entries:
                    out.append(ex + en)
        elif B.x >= self.cloud.right and la:
            lane = self.lanes[la]
            xr = (self.cloud.right + B.x) / 2
            for side in (1, -1):
                c = self._free_col(A, side)
                for r in (lane.bottom - PAD / 2, lane.y + GROUP_HEAD * 0.75):
                    out.append([(A.right if side > 0 else A.x, ay), (c, ay), (c, r), (xr, r), (xr, by), (B.x, by)])
            if not self._blocked_h(A.right, B.x, ay, skip):
                out.append([(A.right, ay), (xr, ay), (xr, by), (B.x, by)])
        else:
            if abs(ay - by) < 2 and not self._blocked_h(A.right, B.x, ay, skip):
                out.append([(A.right, ay), (B.x, by)])
            c = (A.right + B.x) / 2 if A.right < B.x else self._free_col(B, -1)
            out.append([(A.right, ay), (c, ay), (c, by), (B.x, by)])

        cleaned = []
        for pts in out:
            clean = [pts[0]]
            for q in pts[1:]:
                if abs(q[0] - clean[-1][0]) > 0.5 or abs(q[1] - clean[-1][1]) > 0.5:
                    clean.append(q)
            cleaned.append(clean)
        return cleaned

    def choose(self, paths: list[EdgePath], routed: dict[int, list]) -> None:
        """Local search over each routed edge's options: minimise crossings with
        every other edge on the page, then bends, then length."""
        def length(pts):
            return sum(abs(a[0] - b[0]) + abs(a[1] - b[1]) for a, b in zip(pts, pts[1:]))

        def backwards(k, pts):
            """Leaving out the left or arriving from the right goes against the flow."""
            A, B = self.nodes[paths[k].src], self.nodes[paths[k].dst]
            bad = 0
            if abs(pts[0][1] - pts[1][1]) < 0.5 and pts[1][0] < pts[0][0] and abs(pts[0][0] - A.x) < 1:
                bad += 1
            if abs(pts[-1][1] - pts[-2][1]) < 0.5 and pts[-2][0] > pts[-1][0] and abs(pts[-1][0] - B.right) < 1:
                bad += 1
            return bad

        def cost(k, pts):
            keep = paths[k].points
            paths[k].points = pts
            c = crossings(paths)
            paths[k].points = keep
            return c * 1000 + backwards(k, pts) * 450 + (len(pts) - 2) * 40 + length(pts) * 0.05

        for k, opts in routed.items():
            paths[k].points = opts[0]
        for _ in range(3):
            changed = False
            for k, opts in routed.items():
                best = min(opts, key=lambda pts: cost(k, pts))
                if best is not paths[k].points and best != paths[k].points:
                    paths[k].points = best
                    changed = True
            if not changed:
                break

    def spread(self, paths: list[EdgePath], routed: list[EdgePath]) -> None:
        """Give edges that share a corridor their own track, choosing the order
        of tracks by optimization: for each corridor (a node side, a column, a
        row in a gutter), every ordering is tried and the one with the fewest
        crossings across the whole page (ELK's edges included) is kept."""
        STEP = 12
        corridors: dict = {}

        def add(key, p, idx, axis):
            corridors.setdefault(key, []).append([p, idx, axis, 0.0])

        for p in routed:
            pts = p.points
            if len(pts) < 2:
                continue
            first_v = abs(pts[0][0] - pts[1][0]) < 0.5
            add(("out", p.src, "v" if first_v else "h", round(pts[0][1] if first_v else pts[0][0])), p, (0, 1), "x" if first_v else "y")
            last_v = abs(pts[-1][0] - pts[-2][0]) < 0.5
            add(("in", p.dst, "v" if last_v else "h", round(pts[-1][1] if last_v else pts[-1][0])), p,
                (len(pts) - 1, len(pts) - 2), "x" if last_v else "y")
            for i in range(1, len(pts) - 2):
                (x1, y1), (x2, y2) = pts[i], pts[i + 1]
                if abs(x1 - x2) < 0.5 and abs(y1 - y2) > 0.5:
                    add(("col", round(x1 / 6)), p, (i, i + 1), "x")
                elif abs(y1 - y2) < 0.5 and abs(x1 - x2) > 0.5:
                    add(("row", round(y1 / 6)), p, (i, i + 1), "y")

        def shift(m, to):
            p, idx, axis, cur = m
            d = to - cur
            for k in idx:
                x, y = p.points[k]
                p.points[k] = (x + d, y) if axis == "x" else (x, y + d)
            m[3] = to

        from itertools import permutations
        groups = [ms for ms in corridors.values() if len(ms) > 1]
        for _ in range(2):  # a second pass settles corridors that affect each other
            for ms in groups:
                n = len(ms)
                slots = [(j - (n - 1) / 2) * STEP for j in range(n)]
                orders = permutations(range(n)) if n <= 6 else [tuple(range(n)), tuple(reversed(range(n)))]
                best, best_order = None, None
                for order in orders:
                    for m, slot in zip(ms, order):
                        shift(m, slots[slot])
                    c = crossings(paths)
                    if best is None or c < best:
                        best, best_order = c, order
                for m, slot in zip(ms, best_order):
                    shift(m, slots[slot])

        for p in routed:
            if p.label and len(p.points) > 1:
                p.label_at = place_label(p, paths)


def place_label(p: EdgePath, paths: list[EdgePath], size: float = 13) -> tuple[float, float]:
    """Put an edge label beside its own line where no other line runs.
    Tries spots along each segment, longest first; falls back to the middle."""
    w, h = len(p.label or "") * size * 0.5 + 10, size * 1.4
    others = [(a, b) for q in paths if q is not p for a, b in zip(q.points, q.points[1:])]

    def hits(cx, cy):
        x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2
        for (ax, ay), (bx, by) in others:
            if min(ax, bx) <= x1 and max(ax, bx) >= x0 and min(ay, by) <= y1 and max(ay, by) >= y0:
                return True
        return False

    segs = sorted(zip(p.points, p.points[1:]), key=lambda q: -(abs(q[0][0] - q[1][0]) + abs(q[0][1] - q[1][1])))
    for (x1, y1), (x2, y2) in segs:
        horiz = abs(y1 - y2) < 0.5
        for f in (0.5, 0.35, 0.65, 0.25, 0.75):
            mx, my = x1 + (x2 - x1) * f, y1 + (y2 - y1) * f
            for spot in ((mx, my - h / 2 - 3), (mx, my + h / 2 + 3)) if horiz else ((mx + w / 2 + 6, my), (mx - w / 2 - 6, my)):
                if not hits(*spot):
                    return spot
    (x1, y1), (x2, y2) = segs[0]
    return (x1 + x2) / 2, (y1 + y2) / 2 - h / 2 - 3


# ---------------------------------------------------------------- scoring
def crossings(paths: list[EdgePath]) -> int:
    segs = [(k, a, b) for k, p in enumerate(paths) for a, b in zip(p.points, p.points[1:])]
    hs = [(k, min(a[0], b[0]), max(a[0], b[0]), a[1]) for k, a, b in segs if abs(a[1] - b[1]) < 0.5 and abs(a[0] - b[0]) > 0.5]
    vs = [(k, a[0], min(a[1], b[1]), max(a[1], b[1])) for k, a, b in segs if abs(a[0] - b[0]) < 0.5 and abs(a[1] - b[1]) > 0.5]
    return sum(1 for kh, xa, xb, y in hs for kv, x, ya, yb in vs
               if kh != kv and xa + 1 < x < xb - 1 and ya + 1 < y < yb - 1)


def scale_for(L: Layout, region: tuple[float, float]) -> float:
    return min(region[0] / max(L.width, 1), region[1] / max(L.height, 1), MAX_SCALE)


def score(L: Layout, region: tuple[float, float]) -> float:
    return scale_for(L, region) * (1 - min(0.6, 0.06 * L.crossings + 0.004 * L.bends))


def layout(d: Architecture, t: Theme, region: tuple[float, float]) -> Layout:
    """The best layout of this diagram for this region."""
    directions = ["right", "down"] if d.direction == "auto" else [d.direction]
    cands = [(replace(d, direction=dr), lg, ng, o, p)
             for dr in directions for lg, ng in SPACINGS for o in ORDERS for p in PLACEMENTS]
    outs = _run([_elk_graph(c[0], t, *c[1:]) for c in cands])
    layouts = [L for L in (_parse(c[0], o, t) for c, o in zip(cands, outs)) if L]
    stacked = lanes(d, t)
    if stacked:
        layouts.append(stacked)
    if not layouts:
        raise RuntimeError("no valid layout for this diagram")
    return max(layouts, key=lambda L: score(L, region))
