# Contributing

Thanks for helping. slate is small; this page should be enough to find your way around.

## Set up

```bash
git clone https://github.com/cunicopia-dev/slate && cd slate
uv venv && uv pip install -e ".[dev]"     # or: python -m venv .venv && pip install -e ".[dev]"
.venv/bin/pytest -q
```

## Where things live

| Path | What |
|---|---|
| `slate/spec.py` | Loads a deck: pages, primitives, their dataclasses |
| `slate/schema.json`, `slate/check.py` | The spec as JSON Schema, and `slate check` |
| `slate/compose.py` | The page grid: title band, body, steps panel, splitting the body between primitives |
| `slate/components/` | One file per primitive: turns content into shapes for a region |
| `slate/layout.py`, `slate/elk.py` | Architecture layout: ELK candidates, lanes, the router, scoring |
| `slate/scene.py` | The shapes every primitive emits and every renderer draws |
| `slate/render/` | Renderers: `svg.py` (also PNG), `drawio.py` |
| `slate/themes.py` | The look: colours, type sizes, AWS group conventions |
| `slate/catalog.py`, `slate/fetch_icons.py`, `icons/` | Icon ids and the icon packs |
| `skills/slate/SKILL.md` | The Claude skill |

## Add a primitive

1. Add its dataclass and loading to `slate/spec.py`, and its schema to `slate/schema.json`.
2. Write `slate/components/<name>.py` with `place(component, region, theme, u)`, returning `(shapes, anchors, stats)`:
   - **shapes**: from `slate/scene.py`, in page coordinates, filling `region`
   - **anchors**: id to point, so steps can point at parts of it
   - **stats**: anything worth reporting about the fit (for example a type scale)
3. Register it in `compose.place`.
4. Add an example to `examples/`, render it, and put its image in `images/` and `GALLERY.md`.
5. Teach it in the skill: when to use it, and the example to learn from.

A new primitive needs no renderer changes; if it seems to, add a general shape to `scene.py` instead.

Before adding a primitive, consider drawing it on `canvas` first. A layout becomes a primitive once it has been drawn by hand a few times and is still the right answer.

## Add a renderer

Write `slate/render/<format>.py` that draws a `Scene`: every shape type in `scene.py`. Wire a `--format` value into `slate/cli.py`. The SVG renderer is the reference for how each shape should look.

## Change the layout engine

`layout.py` builds candidate layouts and keeps the best by `score()`: the scale the diagram can be drawn at in its region, less penalties for crossings and bends. When you change it, check the numbers `slate render` prints for each example page, and keep `tests/test_layout.py`'s bars passing (raise them when you beat them).

## Tests and snapshots

`tests/test_render.py` compares every example page's SVG to `tests/snapshots/` exactly. SVG depends only on the layout, not on installed fonts, so the snapshots hold on any machine. When a change is meant to alter output:

```bash
pytest --update-snapshots
```

Then look at the rendered pages (`slate render examples/<name>.json -o out`) before committing: a snapshot change is only right if the page got better. CI uploads every rendered page on each pull request so reviewers can see the difference.

## Style

Plain, short code with a docstring on each module saying what it's for. No new dependencies without a reason in the pull request.
