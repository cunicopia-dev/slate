# slate

One JSON spec, many renderers. Write what a diagram contains; slate lays it out, draws it with official cloud icons, and writes an editable draw.io file, an SVG and a PNG.

![osrsatlas architecture](examples/osrsatlas.png)

```bash
uv venv && uv pip install -e .   # Python 3.11+, and cairo for PNGs
npm install                      # ELK, the layout engine
.venv/bin/slate render examples/osrsatlas.json
.venv/bin/slate render examples/osrsatlas.json --theme functional
.venv/bin/slate icons lambda
```

## How it works

```mermaid
flowchart LR
  J[spec.json] --> L[ELK layout<br/>positions, nesting, routing]
  C[Icon catalog<br/>official packs, stable ids] --> R
  T[Theme<br/>technical / functional / hybrid] --> R
  L --> R{Renderers}
  R --> D[.drawio]
  R --> S[.svg / .png]
  R -.-> P[.pptx, later]
```

- **Spec** (`slate/spec.py`): nodes, groups and edges. No coordinates, no colours. A document is pages of components; today the only component is `diagram`.
- **Frame** (`slate/frame.py`): the canvas (1920×1080 by default; also 1280×720, 4:3, A4, letter, any WxH, or auto), the title band, and an optional gray steps panel on the right. Numbered steps can point at a node or an edge and get a matching marker on the diagram. The diagram is scaled to fit what's left.
- **Catalog** (`slate/catalog.py`): ids such as `aws.lambda` come from the official file names, so a new icon release needs no code. Short aliases cover the common names (`aws.s3`, `aws.sqs`).
- **Layout** (`slate/layout.py`): optimization over ELK, the engine draw.io itself uses. Each render lays out a batch of candidates (direction, spacing, node order, placement strategy) in one ELK run and scores them on the page they must fit: how large they can be drawn, edge crossings, bends and fill. Every edge gets its own port, so arrows into a busy node spread out. Layouts that drop an edge are rejected.
- **Themes** (`slate/themes.py`): `technical` follows AWS's diagram conventions. `functional` is a consulting look with no vendor marks. `hybrid` puts a small service icon on each functional box.
- **Renderers** (`slate/render/`): draw.io (groups are real containers, icons embedded so the file works offline) and SVG, with PNG from the SVG.

## Icons

`icons/aws/` holds the official AWS Architecture Icons, release 2026-07-31, from aws.amazon.com/architecture/icons: 303 services, 419 resources, 47 general, 13 groups and 26 categories. AWS's terms govern their use. Azure and GCP packs go in `icons/azure/` and `icons/gcp/` the same way.

## Roadmap

1. Diagram spec, draw.io and SVG renderers, slide canvas, steps panel, scored layout. **Done.**
1b. A two-pass engine for lanes: lay out each group on its own, stack them, then route the edges between them. ELK's layered algorithm can only put role groups side by side, which makes diagrams like the osrsatlas one wide and small.
2. PowerPoint renderer, so the same spec drops into a deck. Azure and GCP packs.
3. More components (framework, timeline, table, chart, text) and slide layouts. A deck is a list of pages.

## Claude skill

`skills/slate/SKILL.md` teaches Claude to write specs: which theme for which audience, how to find icons, and the layout taste. Link it into `~/.claude/skills/` to use it anywhere.
