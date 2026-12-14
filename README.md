# slate

**Diagrams and decks that teach at a glance, from a small JSON file.**

Describe what a page should say: a system's architecture, what a product does, one number that matters. slate lays it out to fill the page and draws it with the official AWS icons. You get an editable draw.io deck (a tab per page), plus an SVG and a PNG of every page.

![A three-page deck: what it is, what makes it work, how it's built](images/osrsatlas-3-how-its-built.png)

It works by hand, and it works even better with Claude: the included skill turns Claude into an art director who designs the pages, checks them like a reader, and keeps text to a minimum.

## Install

```bash
pipx install slate-studio
```

Python 3.11 or newer. PNG output uses Cairo (`brew install cairo` on macOS; most Linux systems have it). No Node, no browser.

## Your first page

Save this as `site.json`:

```json
{
  "title": "A static site on AWS",
  "subtitle": "Visitors get cached pages from the edge; the bucket stays private.",
  "steps": [
    {"text": "Visitors ask CloudFront for the site.", "at": "cdn"},
    {"text": "CloudFront reads the files from a private bucket, and caches them.", "at": "cdn>site"}
  ],
  "nodes": [
    {"id": "people", "icon": "aws.gen.users", "label": "Visitors"},
    {"id": "cdn", "icon": "aws.cloudfront", "label": "CloudFront", "sublabel": "cached at the edge"},
    {"id": "site", "icon": "aws.s3", "label": "Site bucket", "sublabel": "private"}
  ],
  "groups": [{"id": "aws", "kind": "aws.cloud", "label": "AWS", "children": ["cdn", "site"]}],
  "edges": [["people", "cdn"], ["cdn", "site", "reads"]]
}
```

Then:

```bash
slate check site.json     # names any wrong field, mistyped icon or step pointing nowhere
slate render site.json    # site.drawio, site.svg, site.png
```

![The page that file makes](images/first.png)

No coordinates, no colours: slate places everything. Open `site.drawio` in [draw.io](https://app.diagrams.net) to edit it by hand; groups are real containers and arrows stay attached.

Find icons with `slate icons <word>`, for example `slate icons queue`.

## What you can put on a page

Every page holds one or more **primitives**. They're starting points, not templates.

| Primitive | Use it for | Example |
|---|---|---|
| `architecture` | How a system is built: official AWS icons, groups (cloud, region, VPC, subnets), arrows. Laid out and routed automatically; role groups ("serving", "data refresh") stack as lanes. | [osrsatlas p3](images/osrsatlas-3-how-its-built.png) |
| `capabilities` | What something does, and what makes each part work: plain-words rows mapped to the services behind them. | [osrsatlas p2](images/osrsatlas-2-what-makes-it-work.png) |
| `pillars` | What it is and why it exists: a few cards, each able to lead with a big number. | [osrsatlas p1](images/osrsatlas-1-what-it-is.png) |
| `canvas` | Anything else: big numbers, timelines, 2x2s, journeys. Text, boxes, circles, icons, arrows and numbered markers on a grid, in the theme's colours and type sizes. | [canvas examples](GALLERY.md#canvas) |

Pages can hold several primitives side by side (`"components"` with a `"span"` each), take `"steps"` (numbered notes on the right that point at things on the page), and any size: 1920x1080 by default, or `1280x720`, `4:3`, `a4`, `letter`, or any `WxH`.

See every example with its spec in the **[gallery](GALLERY.md)**. The full spec is `slate/schema.json`; point your editor at it with `"$schema"` for autocomplete.

## Design principles

slate's look is deliberately restrained: white ground, navy and slate type, one accent, official icons carrying the colour. The value is in what each page says:

- **One idea per page**, said in the title as a sentence with a verb.
- **One hero**: the number, shape or highlighted dot the eye lands on first. Everything else is quieter.
- **Show, then say.** The picture carries the idea; text is the caption.
- **Less text.** Numbers beat adjectives.
- **Real data only**, with a source line.

## With Claude

`skills/slate/SKILL.md` teaches Claude to design with slate: those principles, the primitives, a review pass that looks at every page like a reader, and worked examples. For Claude Code:

```bash
git clone https://github.com/cunicopia-dev/slate
mkdir -p ~/.claude/skills && cp -r slate/skills/slate ~/.claude/skills/
```

Then ask for what you want: "a three-slide deck explaining our ingestion pipeline", "a big-number slide on last quarter's latency".

## How it works

```mermaid
flowchart LR
  J[deck.json] --> K[slate check<br/>schema, ids, icons, steps]
  K --> G[Page grid<br/>title band, body, steps panel]
  G --> C{Primitives}
  C --> A[architecture<br/>ELK + lanes, scored]
  C --> P[pillars / capabilities<br/>type fit to space]
  C --> F[canvas<br/>anything, by hand]
  A & P & F --> S[Shapes<br/>rect, text, circle, icon, line, badge]
  S --> D[.drawio]
  S --> V[.svg / .png]
```

- **Page grid** (`slate/compose.py`): the title owns a full-width band; primitives and the steps panel share one top edge and the title's left edge. Sizes scale with the canvas.
- **Architecture layout** (`slate/layout.py`): many candidate layouts from [ELK](https://eclipse.dev/elk/) (the engine draw.io uses, run in-process through an embedded V8), plus a lanes layout with its own router. Each candidate is scored on how large it can be drawn, edge crossings and bends; a layout that drops an edge is never chosen.
- **Shapes** (`slate/scene.py`): primitives emit plain shapes; renderers (`slate/render/`) only draw shapes, so adding a primitive never touches a renderer.
- **Icons** (`slate/catalog.py`, `icons/aws/`): the official AWS Architecture Icons with stable ids like `aws.lambda`. Refresh them with `slate icons fetch`.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Open issues are on [GitHub](https://github.com/cunicopia-dev/slate/issues).

## License

Apache-2.0 (see `LICENSE`). The AWS icons are © Amazon and included unmodified under CC BY-ND 2.0; ELK is included under EPL-2.0. Details in `NOTICE`.
