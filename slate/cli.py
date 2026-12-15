"""slate command line.

  slate render deck.json [-o out/] [--format drawio,svg,png]
  slate check deck.json       validate a deck without rendering
  slate icons lambda          search the icon catalog
  slate icons fetch           refresh the AWS icon pack from aws.amazon.com
  slate glyphs                list the drawn objects a canvas can use

render writes one .drawio (a tab per page) plus an SVG and PNG per page, and
reports how each page came out so you can judge it before showing anyone.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import catalog, spec
from .compose import page_scene
from .render import drawio, svg
from .themes import THEMES


def png(svg_text: str, path: Path) -> None:
    """Rasterise an SVG with the fonts slate ships."""
    from . import fonts
    fonts.use_for_cairo()
    import cairosvg
    cairosvg.svg2png(bytestring=svg_text.encode(), write_to=str(path), scale=1)


def render(a) -> None:
    doc = spec.load(a.spec)
    t = THEMES[doc.theme]
    out = Path(a.out or Path(a.spec).parent)
    out.mkdir(parents=True, exist_ok=True)
    stem = Path(a.spec).stem
    fmts = set(a.format.split(","))
    scenes = [page_scene(p, t, i, len(doc.pages), doc.title if doc.title != "Untitled" else "")
              for i, p in enumerate(doc.pages, 1)]
    for i, (p, sc) in enumerate(zip(doc.pages, scenes), 1):
        note = ", ".join(f"{k} {v}" for k, v in sc.stats.items())
        small = any((k.endswith("scale") and v < (0.8 if "type" in k else 0.75)) for k, v in sc.stats.items())
        kinds = " + ".join(part.component.type for part in p.parts)
        print(f"page {i} ({kinds}): {note}" + ("  <- too small for a slide: cut or split" if small else ""))
    if "drawio" in fmts:
        pages = "".join(drawio.draw(sc, t.font, p.title or f"Page {i + 1}", i)
                        for i, (p, sc) in enumerate(zip(doc.pages, scenes)))
        (out / f"{stem}.drawio").write_text(f'<mxfile host="slate" version="0.3">{pages}</mxfile>')
        print(out / f"{stem}.drawio")
    for i, sc in enumerate(scenes, 1):
        name = stem if len(scenes) == 1 else f"{stem}.{i}"
        s = svg.draw(sc, t.font)
        if "svg" in fmts:
            (out / f"{name}.svg").write_text(s)
        if "png" in fmts:
            png(s, out / f"{name}.png")
            print(out / f"{name}.png")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="slate")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("render")
    r.add_argument("spec")
    r.add_argument("-o", "--out")
    r.add_argument("--format", default="drawio,svg,png")
    ck = sub.add_parser("check", help="validate a deck without rendering")
    ck.add_argument("spec")
    sub.add_parser("glyphs", help="list the drawn objects a canvas can use")
    i = sub.add_parser("icons", help="search the icon catalog, or 'fetch' to refresh the AWS pack")
    i.add_argument("term", help="a search term, or 'fetch'")
    i.add_argument("--zip", help="with fetch: unpack this local package instead of downloading")
    a = ap.parse_args(argv)
    if a.cmd == "render":
        try:
            render(a)
        except (spec.SpecError, KeyError, ValueError) as e:
            sys.exit(f"slate: {e}")
    elif a.cmd == "check":
        from .check import check
        problems = check(a.spec)
        for msg in problems:
            print("slate:", msg)
        if problems:
            sys.exit(1)
        from .check import notes
        for msg in notes(a.spec):
            print("slate: note:", msg)
        print(f"{a.spec}: ok")
    elif a.cmd == "glyphs":
        from .glyphs import GLYPHS
        print("\n".join(sorted(GLYPHS)))
    elif a.term == "fetch":
        from .fetch_icons import fetch
        fetch(a.zip)
    else:
        print("\n".join(catalog.search(a.term)[:40]))


if __name__ == "__main__":
    main()
