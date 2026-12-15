"""Every example page renders, and its SVG matches the stored snapshot exactly.

SVG output depends only on the layout, not on the fonts installed, so the
snapshots hold across machines. Embedded font subsets are left out of the
comparison: their bytes belong to fontTools, not to slate. After an intended change, refresh them with:

    pytest --update-snapshots
"""
import re
import xml.dom.minidom

import pytest

from slate import spec
from slate.compose import page_scene
from slate.render import drawio, svg
from slate.themes import THEMES

from .conftest import EXAMPLES, ROOT

SNAP = ROOT / "tests" / "snapshots"
PAGES = [(ex, i) for ex in EXAMPLES for i in range(len(spec.load(ex).pages))]


@pytest.mark.parametrize("example,page", PAGES, ids=[f"{e.stem}-{i + 1}" for e, i in PAGES])
def test_page_svg_matches_snapshot(example, page, update):
    doc = spec.load(example)
    t = THEMES[doc.theme]
    out = svg.draw(page_scene(doc.pages[page], t, page + 1, len(doc.pages), doc.title), t.font)
    out = re.sub(r"<style>.*?</style>", "", out)
    snap = SNAP / f"{example.stem}.{page + 1}.svg"
    if update or not snap.exists():
        SNAP.mkdir(exist_ok=True)
        snap.write_text(out)
        pytest.skip("snapshot written")
    assert out == snap.read_text(), f"{snap.name} changed; if intended, run pytest --update-snapshots"


@pytest.mark.parametrize("example", EXAMPLES, ids=[e.stem for e in EXAMPLES])
def test_drawio_is_valid_xml_with_a_tab_per_page(example):
    doc = spec.load(example)
    t = THEMES[doc.theme]
    pages = "".join(drawio.draw(page_scene(p, t), t.font, p.title or "p", i) for i, p in enumerate(doc.pages))
    dom = xml.dom.minidom.parseString(f"<mxfile>{pages}</mxfile>")
    assert len(dom.getElementsByTagName("diagram")) == len(doc.pages)


def test_png_renders():
    import cairosvg
    doc = spec.load(EXAMPLES[0])
    t = THEMES[doc.theme]
    png = cairosvg.svg2png(bytestring=svg.draw(page_scene(doc.pages[0], t), t.font).encode())
    assert png[:8] == b"\x89PNG\r\n\x1a\n" and len(png) > 10_000
