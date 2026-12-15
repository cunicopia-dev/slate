"""slate check: validate a deck without rendering, naming the exact field.

Three passes: the JSON Schema (slate/schema.json), the loader's own rules
(ids, groups, edges), and references (icon and glyph names exist; every step
points at something on its page; a page that names its view says what and why).
"""
from __future__ import annotations

import copy
import json
import re
from functools import lru_cache
from pathlib import Path

import difflib

from . import catalog, spec
from .glyphs import GLYPHS

SCHEMA = Path(__file__).resolve().parent / "schema.json"


@lru_cache(maxsize=1)
def _schemas():
    full = json.loads(SCHEMA.read_text())
    loose = copy.deepcopy(full)
    loose["$defs"]["component"] = {"type": "object"}   # components are checked one by one, by type
    return full, loose


def _where(path) -> str:
    out = ""
    for p in path:
        out += f"[{p}]" if isinstance(p, int) else (f".{p}" if out else str(p))
    return out or "(top)"


def _kind(c: dict) -> str:
    return c.get("type") or ("pillars" if "items" in c else "capabilities" if "rows" in c
                             else "canvas" if "shapes" in c else "architecture")


def normalise(d: dict) -> dict:
    """A bare single-page file becomes a one-page deck, as the loader reads it."""
    if "pages" in d:
        return d
    page_keys = {"title", "subtitle", "size", "steps", "component", "components"}
    page = {k: v for k, v in d.items() if k in page_keys}
    if "component" not in page and "components" not in page:
        page["component"] = {k: v for k, v in d.items() if k not in page_keys | {"theme", "$schema"}}
    return {k: v for k, v in d.items() if k in {"theme", "$schema"}} | {"title": d.get("title"), "pages": [page]}


def check(path: str) -> list[str]:
    import jsonschema
    try:
        d = json.loads(Path(path).read_text())
    except json.JSONDecodeError as e:
        return [f"not valid JSON: line {e.lineno}, column {e.colno}: {e.msg}"]
    d = normalise(d)
    if d.get("title") is None:
        d.pop("title", None)
    full, loose = _schemas()
    errors = [f"{_where(e.absolute_path)}: {e.message}" for e in jsonschema.Draft202012Validator(loose).iter_errors(d)]
    for i, p in enumerate(d.get("pages", [])):
        comps = p.get("components") or ([p["component"]] if "component" in p else [])
        for j, c in enumerate(comps):
            if not isinstance(c, dict):
                continue
            kind = _kind(c)
            if kind not in full["$defs"]:
                errors.append(f"pages[{i}].component{f's[{j}]' if 'components' in p else ''}: unknown component type '{kind}'")
                continue
            sub = {"$defs": full["$defs"], **full["$defs"][kind]}
            base = f"pages[{i}]." + (f"components[{j}]" if "components" in p else "component")
            for e in jsonschema.Draft202012Validator(sub).iter_errors(c):
                errors.append(f"{base}{'.' if e.absolute_path else ''}{_where(e.absolute_path) if e.absolute_path else ''}: {e.message}")
    if errors:
        return errors

    try:
        doc = spec.load(d)
    except spec.SpecError as e:
        return [str(e)]

    known = set(catalog.index())
    for i, p in enumerate(doc.pages):
        targets: set[str] = set()
        for part in p.parts:
            c = part.component
            icons = []
            if c.type == "architecture":
                icons = [n.icon for n in c.nodes if n.icon]
                targets |= {n.id for n in c.nodes} | {g.id for g in c.groups} | {f"{e.src}>{e.dst}" for e in c.edges}
            elif c.type == "capabilities":
                icons = [s.icon for r in c.rows for s in r.systems]
                targets |= {r.id for r in c.rows}
            elif c.type == "pillars":
                targets |= {it.id for it in c.items}
            elif c.type == "canvas":
                icons = [s["icon"] for s in c.shapes if s.get("kind") == "icon"]
                targets |= {s["id"] for s in c.shapes if s.get("id")}
                for s in c.shapes:
                    if s.get("kind") == "glyph" and s.get("name") not in GLYPHS:
                        near = difflib.get_close_matches(str(s.get("name")), GLYPHS, 3)
                        errors.append(f"pages[{i}]: no glyph '{s.get('name')}'"
                                      + (f"; did you mean {', '.join(near)}?" if near else f"; glyphs: {', '.join(sorted(GLYPHS))}"))
            for icon in icons:
                if icon not in known:
                    near = catalog.suggest(icon)
                    errors.append(f"pages[{i}]: no icon '{icon}'" + (f"; did you mean {', '.join(near)}?" if near else ""))
        if p.view:
            missing = [f for f, v in (("subtitle (what it is)", p.subtitle), ("why", p.why)) if not v]
            if missing:
                errors.append(f"pages[{i}]: a {p.view} view says what, why and how; add {' and '.join(missing)}")
        for n, s in enumerate(p.steps, 1):
            at = s.get("at") if isinstance(s, dict) else None
            if at and at not in targets:
                errors.append(f"pages[{i}].steps[{n - 1}]: points at '{at}', which isn't on the page")
    return errors


ABSOLUTE = re.compile(r"\b(every|everything|never|always|only|nothing|nobody|no one|all|guarantees?|guaranteed|impossible|completely|entirely)\b", re.I)


def _absolutes(where: str, text) -> list[str]:
    if not isinstance(text, str):
        return []
    plain = re.sub(r"`[^`]*`", "", text)          # code says what it says
    found = sorted({m.group(0).lower() for m in ABSOLUTE.finditer(plain)})
    return [f"{where}: says {', '.join(repr(f) for f in found)}; is that true without exception? Say the real scope."] if found else []


def notes(path: str) -> list[str]:
    """Words worth a second look: absolutes in what a page claims. Advice, never a failure."""
    try:
        d = normalise(json.loads(Path(path).read_text()))
    except (json.JSONDecodeError, OSError):
        return []
    out = []
    for i, p in enumerate(d.get("pages", [])):
        for f in ("title", "subtitle", "why", "note"):
            out += _absolutes(f"pages[{i}].{f}", p.get(f))
        comps = p.get("components") or ([p["component"]] if "component" in p else [])
        for c in comps:
            for j, sh in enumerate(c.get("shapes", []) if isinstance(c, dict) else []):
                for f in ("text", "subtext", "label", "sublabel"):
                    out += _absolutes(f"pages[{i}] shape {j + 1} {f}", sh.get(f))
                for f in ("labels", "captions"):
                    for k, v in enumerate(sh.get(f, []) or []):
                        out += _absolutes(f"pages[{i}] shape {j + 1} {f}[{k}]", v)
    return out
