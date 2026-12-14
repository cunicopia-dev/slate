# slate

A studio for visual storytelling about systems and products. You (or Claude) design pages from primitives; slate composes them on a page grid, lays them out to fill the space, and renders an editable draw.io deck (a tab per page) plus a PNG and SVG per page. The primitives are starting points: `canvas` draws anything, and pages can combine several primitives.

| Page | Component | Answers |
|---|---|---|
| ![What it is](images/osrsatlas-1-what-it-is.png) | `pillars`, functional | What is it, why does it exist, what can you do with it |
| ![What makes it work](images/osrsatlas-2-what-makes-it-work.png) | `capabilities`, hybrid | What it does, and what makes each part work |
| ![How it's built](images/osrsatlas-3-how-its-built.png) | `architecture`, technical | How it's built, with official AWS icons |

Drawn by hand on the `canvas` primitive (`examples/canvas.json`), all from real data:

| | |
|---|---|
| ![Big number](images/canvas-1-big-number.png) | ![Timeline](images/canvas-2-timeline.png) |
| ![2x2](images/canvas-3-two-by-two.png) | ![Mixed](images/canvas-4-mixed-number-and-table.png) |

```bash
pipx install slate-studio        # or: uv venv && uv pip install -e .   (Python 3.11+, cairo for PNGs)
slate check examples/osrsatlas.json   # validate without rendering
slate render examples/osrsatlas.json
slate icons lambda
```

## How it works

```mermaid
flowchart LR
  J[deck.json] --> G[Page grid<br/>title band, body, steps panel]
  G --> C{Component}
  C --> P[pillars<br/>cards, type fit to space]
  C --> K[capabilities<br/>rows, official icons]
  C --> A[architecture<br/>ELK + lanes, scored]
  C --> F[canvas<br/>anything, by hand]
  P & K & A & F --> S[Shapes<br/>rect, text, circle, icon, line, badge]
  S --> D[.drawio]
  S --> V[.svg / .png]
```

- **Page grid** (`slate/compose.py`): every page is a title band across the full width, then a body. The component's region and the optional steps panel share one top edge, and the region's left edge is the title's. Sizes scale with the canvas, so 1280x720 reads like 1920x1080.
- **Components** (`slate/components/`): each one turns one kind of content into shapes that fill its region. Pillars and capabilities grow their type until the fullest card or row is nearly full. Architecture is laid out by `slate/layout.py`.
- **Architecture layout** (`slate/layout.py`): candidates from ELK's layered algorithm (the engine draw.io uses, vendored and run in-process through an embedded V8, so no Node is needed), varying direction, spacing, node order and placement, plus a lanes layout: when a region holds two or more role groups, each is laid out on its own and they are stacked. Edges between lanes get several candidate routes each (out of the top, bottom or a side; in through the facing or a free side), and a local search picks routes to minimise crossings with every line on the page, then bends and length. Shared corridors then try every ordering of their tracks, and edge labels go wherever no other line runs. Every candidate is scored on the scale it can be drawn at, less crossings and bends; one that drops an edge is never chosen.
- **Schema** (`slate/schema.json`): the spec as JSON Schema. `slate check` validates against it, then checks ids, icon names (with suggestions for typos) and step targets, naming the exact field that's wrong.
- **Shapes** (`slate/scene.py`): components emit rects, text, icons, lines and numbered badges in page coordinates. Renderers (`slate/render/`) only draw shapes, so a new component never touches a renderer. draw.io output keeps groups as real containers and edges as real connectors.
- **Look** (`slate/themes.py`): one restrained enterprise style. AWS group conventions for architecture; official icons carry the colour.
- **Icons** (`slate/catalog.py`, `icons/aws/`): the official AWS Architecture Icons, release 2026-07-31 (303 services, 419 resources, 47 general, 13 groups, 26 categories), with stable ids like `aws.lambda`. AWS's terms govern their use. Azure and GCP packs go in `icons/azure/` and `icons/gcp/` the same way.

## Roadmap

1. Page grid, shapes, pillars, capabilities, architecture with lanes, canvas, mixed pages. **Done.**
2. Promote canvas layouts that keep recurring into primitives (timeline, 2x2, table, chart) once they've been drawn by hand a few times.
3. PowerPoint renderer, drawing the same shapes. Azure and GCP icon packs.

## Claude skill

`skills/slate/SKILL.md` makes Claude the art director: design principles (one idea and one hero per page, show then say, less text, real data only), the primitives, a process that ends with looking at every page like a reader, and worked examples to learn from. To use it with Claude Code, put the skill where Claude finds skills:

```bash
git clone https://github.com/cunicopia-dev/slate
mkdir -p ~/.claude/skills && cp -r slate/skills/slate ~/.claude/skills/
```

## License

Apache-2.0 (see `LICENSE`). The AWS icons are © Amazon and included unmodified under CC BY-ND 2.0; ELK is included under EPL-2.0. Details in `NOTICE`.
