"""The spec: a document of pages; each page holds one component.

Component types (what a page says, not how it looks):

  pillars        functional. What something is, why it exists, what you can do with it.
                 {"type": "pillars", "items": [{"id", "title", "text", "points": [...],
                   "stat": "8,061", "stat_label": "recipes checked"}]}
  capabilities   hybrid. Each thing you can do, and the systems that make it work.
                 {"type": "capabilities", "rows": [{"id", "title", "text",
                   "systems": [{"icon": "aws.lambda", "label": "Solver"}]}]}
  architecture   technical. Cloud architecture with official icons.
                 {"type": "architecture", "nodes": [...], "groups": [...], "edges": [...]}

  canvas         anything else, drawn by hand: shapes on a grid (see components/canvas.py).

Every page says what (its title and subtitle), why (`why`) and how (the drawing).
Pages of one deck are views of the same thing at different altitudes (`view`).

A page holds one component ("component") or several side by side ("components",
each with a "span" share of the width). A file without "pages" is one page; its
component's fields sit at the top level.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path


class SpecError(ValueError):
    pass


# ---------------------------------------------------------------- architecture
@dataclass
class Node:
    id: str
    label: str
    icon: str | None = None
    sublabel: str | None = None


@dataclass
class Group:
    id: str
    label: str
    kind: str = "generic"
    children: list[str] = field(default_factory=list)


@dataclass
class Edge:
    src: str
    dst: str
    label: str | None = None
    style: str = "solid"  # solid | dashed


@dataclass
class Architecture:
    nodes: list[Node]
    groups: list[Group] = field(default_factory=list)
    edges: list[Edge] = field(default_factory=list)
    direction: str = "right"
    type: str = "architecture"


# ---------------------------------------------------------------- pillars
@dataclass
class Pillar:
    id: str
    title: str
    text: str = ""
    points: list[str] = field(default_factory=list)
    stat: str | None = None          # a number worth seeing first, e.g. "8,061"
    stat_label: str | None = None    # what the number counts


@dataclass
class Pillars:
    items: list[Pillar]
    type: str = "pillars"


# ---------------------------------------------------------------- capabilities
@dataclass
class System:
    icon: str
    label: str


@dataclass
class Capability:
    id: str
    title: str
    text: str = ""
    systems: list[System] = field(default_factory=list)


@dataclass
class Capabilities:
    rows: list[Capability]
    left: str = "What you can do"
    right: str = "What makes it work"
    type: str = "capabilities"


# ---------------------------------------------------------------- canvas
@dataclass
class Canvas:
    shapes: list[dict]
    grid: tuple[int, int] | str = (24, 12)   # columns, rows; or "px": 1px of a 1920-wide page
    type: str = "canvas"


Component = Architecture | Pillars | Capabilities | Canvas


@dataclass
class Part:
    component: Component
    span: int = 12          # share of the page width, out of the spans on the page


@dataclass
class Page:
    title: str | None
    subtitle: str | None
    parts: list[Part]
    size: str | None = None
    steps: list = field(default_factory=list)  # "text" or {"text", "at": id | "a>b"}
    why: str | None = None          # why this matters, in a sentence (editorial frame)
    view: str | None = None         # functional | hybrid | technical, or any altitude name
    eyebrow: str | None = None      # replaces the automatic "deck · n / N · view" line
    note: str | None = None         # a small line at the foot: a source, an honest caveat


@dataclass
class Doc:
    title: str
    theme: str
    pages: list[Page]


def _edge(e) -> Edge:
    if isinstance(e, list):
        return Edge(e[0], e[1], e[2] if len(e) > 2 else None)
    return Edge(e["from"], e["to"], e.get("label"), e.get("style", "solid"))


def _check_architecture(d: Architecture) -> None:
    ids = [n.id for n in d.nodes] + [g.id for g in d.groups]
    dupes = {i for i in ids if ids.count(i) > 1}
    if dupes:
        raise SpecError(f"duplicate ids: {sorted(dupes)}")
    known, parent = set(ids), {}
    for g in d.groups:
        for c in g.children:
            if c not in known:
                raise SpecError(f"group '{g.id}' lists unknown child '{c}'")
            if c in parent:
                raise SpecError(f"'{c}' is in two groups: '{parent[c]}' and '{g.id}'")
            parent[c] = g.id
    for e in d.edges:
        for end in (e.src, e.dst):
            if end not in known:
                raise SpecError(f"edge {e.src} -> {e.dst}: unknown '{end}'")


def component(c: dict) -> Component:
    kind = c.get("type") or ("pillars" if "items" in c else "capabilities" if "rows" in c
                             else "canvas" if "shapes" in c else "architecture")
    if kind == "canvas":
        g = c.get("grid", (24, 12))
        return Canvas(c["shapes"], g if g == "px" else tuple(g))
    if kind == "pillars":
        return Pillars([Pillar(i.get("id", f"p{k + 1}"), i["title"], i.get("text", ""), i.get("points", []),
                               i.get("stat"), i.get("stat_label")) for k, i in enumerate(c["items"])])
    if kind == "capabilities":
        return Capabilities([Capability(r.get("id", f"c{k + 1}"), r["title"], r.get("text", ""),
                                        [System(s["icon"], s["label"]) for s in r.get("systems", [])])
                             for k, r in enumerate(c["rows"])],
                            c.get("left", "What you can do"), c.get("right", "What makes it work"))
    if kind == "architecture":
        d = Architecture(
            nodes=[Node(n["id"], n.get("label", n["id"]), n.get("icon"), n.get("sublabel")) for n in c.get("nodes", [])],
            groups=[Group(g["id"], g.get("label", ""), g.get("kind", "generic"), g.get("children", [])) for g in c.get("groups", [])],
            edges=[_edge(e) for e in c.get("edges", [])],
            direction=c.get("direction", "right"))
        _check_architecture(d)
        return d
    raise SpecError(f"unknown component type '{kind}'; use pillars, capabilities, architecture or canvas")


def load(src: str | Path | dict) -> Doc:
    d = src if isinstance(src, dict) else json.loads(Path(src).read_text())
    raw_pages = d["pages"] if "pages" in d else [d]
    pages = []
    for p in raw_pages:
        raw = p["components"] if "components" in p else [p.get("component", p)]
        parts = [Part(component(c), c.get("span", 12)) for c in raw]
        pages.append(Page(p.get("title"), p.get("subtitle"), parts, p.get("size", d.get("size")), p.get("steps", []),
                          p.get("why"), p.get("view"), p.get("eyebrow"), p.get("note")))
    return Doc(d.get("title", "Untitled"), d.get("theme", "enterprise"), pages)
