"""The spec: a document of pages, each a set of components. Version 0 has one
component type, `diagram`.

A bare diagram (top-level nodes/edges) is accepted and wrapped into a
one-page document, so small diagrams stay small:

  {"title": "...", "theme": "technical",
   "groups": [{"id": "aws", "kind": "aws.cloud", "label": "AWS", "children": ["cf", "s3"]}],
   "nodes":  [{"id": "cf", "icon": "aws.cloudfront", "label": "CloudFront"}],
   "edges":  [["cf", "s3", "/*"], {"from": "cf", "to": "api", "label": "/api/*", "style": "dashed"}]}
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path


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
class Diagram:
    nodes: list[Node]
    groups: list[Group] = field(default_factory=list)
    edges: list[Edge] = field(default_factory=list)
    direction: str = "right"  # right | down
    type: str = "diagram"


@dataclass
class Page:
    title: str | None
    subtitle: str | None
    components: list[Diagram]
    size: str | None = None          # see frame.py; default 1920x1080
    steps: list = field(default_factory=list)  # "text" or {"text", "at": "node" | "a>b"}


@dataclass
class Doc:
    title: str
    theme: str
    pages: list[Page]


class SpecError(ValueError):
    pass


def _edge(e) -> Edge:
    if isinstance(e, list):
        return Edge(e[0], e[1], e[2] if len(e) > 2 else None)
    return Edge(e["from"], e["to"], e.get("label"), e.get("style", "solid"))


def _diagram(d: dict) -> Diagram:
    dg = Diagram(
        nodes=[Node(n["id"], n.get("label", n["id"]), n.get("icon"), n.get("sublabel")) for n in d.get("nodes", [])],
        groups=[Group(g["id"], g.get("label", ""), g.get("kind", "generic"), g.get("children", [])) for g in d.get("groups", [])],
        edges=[_edge(e) for e in d.get("edges", [])],
        direction=d.get("direction", "right"),
    )
    check(dg)
    return dg


def check(d: Diagram) -> None:
    ids = [n.id for n in d.nodes] + [g.id for g in d.groups]
    dupes = {i for i in ids if ids.count(i) > 1}
    if dupes:
        raise SpecError(f"duplicate ids: {sorted(dupes)}")
    known = set(ids)
    parent: dict[str, str] = {}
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


def load(src: str | Path | dict) -> Doc:
    d = src if isinstance(src, dict) else json.loads(Path(src).read_text())
    if "pages" in d:
        pages = [Page(p.get("title"), p.get("subtitle"), [_diagram(c) for c in p.get("components", [])],
                      p.get("size", d.get("size")), p.get("steps", [])) for p in d["pages"]]
    else:
        pages = [Page(d.get("title"), d.get("subtitle"), [_diagram(d)], d.get("size"), d.get("steps", []))]
    return Doc(d.get("title", "Untitled"), d.get("theme", "technical"), pages)
