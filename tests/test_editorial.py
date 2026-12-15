"""The editorial themes: type, markup, drawn objects, and the what-why-how rule."""
import json

import pytest

from slate import fonts, spec
from slate.check import check
from slate.compose import page_scene
from slate.render import drawio, svg
from slate.scene import Glyph, Path, Text
from slate.themes import THEMES

from .conftest import ROOT

DECK = ROOT / "examples" / "mcp-audit-chain.json"


def write(tmp_path, d):
    p = tmp_path / "deck.json"
    p.write_text(json.dumps(d))
    return str(p)


def test_markup_becomes_runs():
    t = Text(0, 0, 2000, "A *receipt*, **before**, `run()` or !!refused!!", 20, "#999", family="Inter", markup=True,
             em="#0f0", strong="#fff", alarm="#f00", code_family="JetBrains Mono", em_italic=True)
    runs = t.layout()[0]
    by_text = {r.text.strip(" ,"): r for r in runs}
    assert by_text["receipt"].color == "#0f0" and by_text["receipt"].italic
    assert by_text["before"].weight == 600 and by_text["before"].color == "#fff"
    assert by_text["run()"].family == "JetBrains Mono"
    assert by_text["refused"].color == "#f00"


def test_wraps_at_measured_width_and_newlines():
    t = Text(0, 0, 300, "one two three four five six seven eight nine ten\nlast", 20, "#999", family="Inter")
    lines = t.lines
    assert lines[-1] == "last" and len(lines) >= 3
    assert all(fonts.width(l, "Inter", 20) <= 300.5 for l in lines)


def test_upper_leaves_code_alone():
    t = Text(0, 0, 900, "the cli · `npx slate`", 16, "#999", family="JetBrains Mono", upper=True, markup=True)
    assert t.lines == ["THE CLI · npx slate"]


def test_svg_embeds_only_the_fonts_it_uses():
    doc = spec.load(DECK)
    t = THEMES[doc.theme]
    out = svg.draw(page_scene(doc.pages[0], t, 1, 3, doc.title), t.font)
    assert out.count("@font-face") == 4   # display, display italic, body, mono
    assert "Newsreader Display" in out and "JetBrains Mono" in out


def test_every_page_says_what_why_how():
    doc = spec.load(DECK)
    for p in doc.pages:
        assert p.view and p.title and p.subtitle and p.why


def test_check_wants_what_and_why_on_a_view(tmp_path):
    d = json.loads(DECK.read_text())
    del d["pages"][1]["why"]
    assert check(write(tmp_path, d)) == ["pages[1]: a hybrid view says what, why and how; add why"]


def test_check_names_a_wrong_glyph(tmp_path):
    d = json.loads(DECK.read_text())
    d["pages"][0]["component"]["shapes"][0]["name"] = "agnet"
    assert check(write(tmp_path, d)) == ["pages[0]: no glyph 'agnet'; did you mean agent?"]


def test_chain_links_are_addressable_and_break():
    d = {"title": "t", "theme": "noir", "pages": [{"title": "x", "component": {"type": "canvas", "grid": "px", "shapes": [
        {"kind": "chain", "id": "c", "at": [0, 100], "links": 4, "broken": [2]},
        {"kind": "text", "id": "n", "at": [0, 300, 200], "text": "note"},
        {"kind": "line", "from": "n", "to": "c.2"}]}}]}
    doc = spec.load(d)
    sc = page_scene(doc.pages[0], THEMES["noir"])
    halves = [s for s in sc.shapes if isinstance(s, Path) and s.glow]
    assert len(halves) == 2


@pytest.mark.parametrize("theme", ["noir", "paper"])
def test_editorial_png_and_drawio(theme, tmp_path):
    from slate.cli import png
    d = json.loads(DECK.read_text())
    d["theme"] = theme
    doc = spec.load(d)
    t = THEMES[theme]
    scenes = [page_scene(p, t, i, 3, doc.title) for i, p in enumerate(doc.pages, 1)]
    png(svg.draw(scenes[0], t.font), tmp_path / "p.png")
    assert (tmp_path / "p.png").read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    xml = "".join(drawio.draw(sc, t.font, p.title, i) for i, (p, sc) in enumerate(zip(doc.pages, scenes)))
    assert "fontSource=" in xml and "shape=image" in xml
    assert any(isinstance(s, Glyph) for s in scenes[0].shapes)


def test_code_keeps_its_indent_after_a_break():
    t = Text(0, 0, 800, "app: {\n  uri: 'x',\n    html,\n}", 16, "#000", family="JetBrains Mono", markup=True)
    assert t.lines == ["app: {", "  uri: 'x',", "    html,", "}"]


def test_glow_on_a_dashed_frame_is_solid():
    from slate.render.svg import _glow
    out = _glow('<rect x="0" y="0" width="9" height="9" stroke="#0f0" stroke-width="3" stroke-dasharray="7 5"/>', "#0f0", 3)
    halos = out.split("/>")[:3]
    assert all("dasharray" not in h for h in halos) and out.count("stroke-dasharray") == 1


def test_check_notes_absolutes_but_not_in_code(tmp_path):
    from slate.check import notes
    d = json.loads(DECK.read_text())
    d["pages"][0]["title"] = "It logs every call and `never_fails()`"
    found = notes(write(tmp_path, d))
    assert found and found[0].startswith("pages[0].title: says 'every'")
    assert not any("never" in n for n in found if n.startswith("pages[0].title"))


def test_reference_decks_make_no_absolute_claims():
    from slate.check import notes
    for name in ("mcp-audit-chain", "mcp-app-kit"):
        assert notes(str(ROOT / "examples" / f"{name}.json")) == [], name
