"""slate command line.

  slate render spec.json [-o out/] [--theme technical|functional|hybrid] [--format drawio,svg,png]
  slate icons lambda          search the icon catalog
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import catalog, spec
from .render import drawio, svg


def render(a) -> None:
    doc = spec.load(a.spec)
    out = Path(a.out or Path(a.spec).parent)
    out.mkdir(parents=True, exist_ok=True)
    stem = Path(a.spec).stem + (f".{a.theme}" if a.theme else "")
    fmts = set(a.format.split(","))
    # report how well each page laid out, so a person or a skill can judge it
    from . import frame, layout as lay
    from .themes import THEMES
    t = THEMES[a.theme or doc.theme]
    for i, p in enumerate(doc.pages, 1):
        fit = frame.diagram_space(p)
        L = lay.layout(p.components[0], t, fit)
        sc = lay.scale_for(L, fit) if fit else 1.0
        warn = "  (small: cut or split the diagram)" if sc < 0.75 else ""
        print(f"page {i}: drawn at {sc:.2f}x, {L.crossings} crossings, {L.bends} bends{warn}")
    if "drawio" in fmts:
        (out / f"{stem}.drawio").write_text(drawio.render(doc, a.theme))
        print(out / f"{stem}.drawio")
    if fmts & {"svg", "png"}:
        for i, s in enumerate(svg.render(doc, a.theme)):
            name = stem if len(doc.pages) == 1 else f"{stem}.{i + 1}"
            if "svg" in fmts:
                (out / f"{name}.svg").write_text(s)
                print(out / f"{name}.svg")
            if "png" in fmts:
                import cairosvg
                cairosvg.svg2png(bytestring=s.encode(), write_to=str(out / f"{name}.png"), scale=2)
                print(out / f"{name}.png")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="slate")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("render")
    r.add_argument("spec")
    r.add_argument("-o", "--out")
    r.add_argument("--theme")
    r.add_argument("--format", default="drawio,svg,png")
    i = sub.add_parser("icons")
    i.add_argument("term")
    a = ap.parse_args(argv)
    if a.cmd == "render":
        try:
            render(a)
        except (spec.SpecError, KeyError) as e:
            sys.exit(f"slate: {e}")
    else:
        print("\n".join(catalog.search(a.term)[:40]))


if __name__ == "__main__":
    main()
