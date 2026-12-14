"""Layout quality on the examples must not get worse than these bars."""
from slate import compose, layout, spec, themes

from .conftest import ROOT

T = themes.ENTERPRISE


def build_page():
    p = spec.load(ROOT / "examples" / "osrsatlas.json").pages[2]
    g = compose.Grid(1920, 1080, p)
    return p.parts[0].component, (g.region.w, g.region.h)


def test_every_edge_is_routed():
    d, region = build_page()
    L = layout.layout(d, T, region)
    assert len(L.edges) == len(d.edges)
    assert all(len(e.points) >= 2 for e in L.edges)


def test_architecture_quality_bar():
    d, region = build_page()
    L = layout.layout(d, T, region)
    assert L.strategy == "lanes"
    assert layout.scale_for(L, region) >= 0.9
    assert L.crossings <= 4
    assert L.bends <= 25


def test_flat_diagram_without_groups():
    d = spec.load({"nodes": [{"id": "a", "label": "Users", "icon": "aws.gen.users"},
                             {"id": "b", "label": "API", "icon": "aws.lambda"},
                             {"id": "c", "label": "Data", "icon": "aws.s3"}],
                   "edges": [["a", "b"], ["b", "c"]]}).pages[0].parts[0].component
    L = layout.layout(d, T, (1200, 800))
    assert L.crossings == 0
    # left to right: each node sits right of the one before it
    assert L.nodes["a"].x < L.nodes["b"].x < L.nodes["c"].x


def test_layout_is_deterministic():
    d, region = build_page()
    a = layout.layout(d, T, region)
    b = layout.layout(d, T, region)
    assert [e.points for e in a.edges] == [e.points for e in b.edges]
