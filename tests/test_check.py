"""slate check names the exact field that's wrong."""
import json

from slate.check import check

from .conftest import EXAMPLES, ROOT


def write(tmp_path, d):
    p = tmp_path / "deck.json"
    p.write_text(json.dumps(d))
    return str(p)


def test_examples_pass():
    for ex in EXAMPLES:
        assert check(str(ex)) == [], ex.name


def test_missing_required_field(tmp_path):
    d = json.loads((ROOT / "examples" / "osrsatlas.json").read_text())
    del d["pages"][0]["component"]["items"][0]["title"]
    assert check(write(tmp_path, d)) == ["pages[0].component.items[0]: 'title' is a required property"]


def test_unknown_field(tmp_path):
    msgs = check(write(tmp_path, {"nodes": [{"id": "a", "colour": "red"}]}))
    assert any("'colour' was unexpected" in m for m in msgs)


def test_mistyped_icon_gets_a_suggestion(tmp_path):
    msgs = check(write(tmp_path, {"nodes": [{"id": "a", "icon": "aws.lamda"}]}))
    assert len(msgs) == 1 and "no icon 'aws.lamda'" in msgs[0] and "aws.lambda" in msgs[0]


def test_step_pointing_nowhere(tmp_path):
    d = {"nodes": [{"id": "a"}], "steps": [{"text": "x", "at": "b"}]}
    assert check(write(tmp_path, d)) == ["pages[0].steps[0]: points at 'b', which isn't on the page"]


def test_bad_json(tmp_path):
    p = tmp_path / "deck.json"
    p.write_text("{nope")
    assert check(str(p))[0].startswith("not valid JSON")
