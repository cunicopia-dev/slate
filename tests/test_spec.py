"""The spec loader rejects broken specs with a message that names the problem."""
import pytest

from slate import spec


def arch(**extra):
    base = {"type": "architecture", "nodes": [{"id": "a", "label": "A"}, {"id": "b", "label": "B"}], "edges": [["a", "b"]]}
    base.update(extra)
    return base


def test_minimal_architecture_loads():
    doc = spec.load(arch())
    assert doc.pages[0].parts[0].component.type == "architecture"


def test_duplicate_ids():
    with pytest.raises(spec.SpecError, match="duplicate ids"):
        spec.load(arch(nodes=[{"id": "a"}, {"id": "a"}], edges=[]))


def test_group_with_unknown_child():
    with pytest.raises(spec.SpecError, match="unknown child 'zz'"):
        spec.load(arch(groups=[{"id": "g", "children": ["zz"]}]))


def test_node_in_two_groups():
    with pytest.raises(spec.SpecError, match="in two groups"):
        spec.load(arch(groups=[{"id": "g1", "children": ["a"]}, {"id": "g2", "children": ["a"]}]))


def test_edge_to_missing_node():
    with pytest.raises(spec.SpecError, match="unknown 'c'"):
        spec.load(arch(edges=[["a", "c"]]))


def test_unknown_component_type():
    with pytest.raises(spec.SpecError, match="unknown component type 'pie'"):
        spec.load({"type": "pie"})


def test_component_type_inferred():
    assert spec.load({"items": [{"title": "x"}]}).pages[0].parts[0].component.type == "pillars"
    assert spec.load({"rows": [{"title": "x"}]}).pages[0].parts[0].component.type == "capabilities"
    assert spec.load({"shapes": []}).pages[0].parts[0].component.type == "canvas"


def test_several_components_with_spans():
    doc = spec.load({"components": [{"shapes": [], "span": 4}, {"items": [{"title": "x"}], "span": 8}]})
    assert [p.span for p in doc.pages[0].parts] == [4, 8]
