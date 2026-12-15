# slate

**Architecture pages with a point of view, from a small JSON file.**

Most architecture diagrams are correct and dead: boxes, nouns, arrows. slate draws a system the way you'd explain it to someone you wanted to convince. Every page says **what** the thing is, **why** it matters and **how** it works. A deck shows the same system at three heights: **functional** (what it does for people), **hybrid** (the parts a builder touches) and **technical** (the mechanism and its limits). It draws real objects (a chain that snaps, an envelope, a server, an anchor) in real type.

![mcp-audit-chain keeps a record of what an AI agent did: the functional view](images/mcp-audit-chain-1-functional.png)

You get an editable draw.io deck (a tab per page) plus an SVG and a PNG of every page. The fonts ship with slate, so a page looks the same everywhere. It also does AWS architecture with the official icons.

It works by hand, and better with Claude: the included skill makes Claude the art director and the explainer. It reads the real source, finds the system's one physical motif, and checks every page like a stranger would.

## Install

```bash
pipx install slate-studio
```

Python 3.11 or newer. PNG output uses Cairo (`brew install cairo` on macOS; most Linux systems have it). No Node, no browser, no fonts to install.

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

## Three views of one system

[`examples/mcp-audit-chain.json`](examples/mcp-audit-chain.json) explains a tamper-evident audit log for MCP tool calls, theme `noir`:

| functional | hybrid | technical |
|---|---|---|
| ![functional](images/mcp-audit-chain-1-functional.png) | ![hybrid](images/mcp-audit-chain-2-hybrid.png) | ![technical](images/mcp-audit-chain-3-technical.png) |
| "mcp-audit-chain keeps a record of what an AI agent *did*." One case, an agent sending an email, moving through the system and dropping links into the ledger. | "How mcp-audit-chain *fits into* an MCP server." The same flow with the real parts: `auditTools`, the `Auditor`'s methods, four stores, the CLI. | "How the log shows edits: rows are *chained by hash*." Two real rows as links, the hash formula, the append under one lock, what a check catches and what it doesn't. |

A second deck, [`examples/mcp-app-kit.json`](examples/mcp-app-kit.json), does the same for a different system on `paper`, with its own motif: a frame inside the chat. See both in the [gallery](GALLERY.md).

Each page has a title that names the thing and says what it does, a what (`subtitle`), a why (`why`) and its altitude (`view`). `slate check` refuses a view that skips the what or the why, and notes absolute words ("every", "never", "only") so each claim gets its real scope.

## What you can put on a page

**Themes**: `noir` (dark, a faint wall of hex, steel and one acid accent), `paper` (the same voice on warm paper, for docs read in light mode) and `enterprise` (white and navy with official AWS icons). `noir` and `paper` frame each page editorially: an eyebrow (`deck · 1 / 3 · functional`), the title across the page in Newsreader Display, What and Why side by side under it in Inter, and code in JetBrains Mono.

![The same page on paper](images/mcp-audit-chain-paper.png)

**The canvas** is where most pages live. Place shapes in pixels of a 1920-wide page (`"grid": "px"`) or on a grid:

| Shape | Use it for |
|---|---|
| `glyph` | A drawn object instead of a box: `agent`, `server`, `database`, `envelope`, `anchor`, `lock`, `key`, `terminal`, `window`, `chat`, `cloud`, `shield`, `branch`, `package` and more (`slate glyphs`). |
| `chain` | Links of drawn metal. Label them, light one, break one, leave a ghost for the next. Lines can point at a single link. |
| `rect` | Panels, pills and gates, with an optional glow or a metal stroke. |
| `text` | Claims, captions, labels and code. Markup: `*emphasis*`, `**strong**`, `` `code` ``, `!!alarm!!`. |
| `line` | Flow: straight, through `via` points, curved, dashed, glowing, labelled. |
| `halo` | Soft light behind the hero. |
| `icon`, `circle`, `badge` | Official AWS icons, dots, numbered markers. |

**Built-in components**, when they fit: `architecture` (AWS icons, groups and edges, laid out and routed automatically), `capabilities` (what it does, mapped to the services behind it) and `pillars` (cards that can lead with a big number). Pages can hold several side by side, take numbered `"steps"` that point at things, and come in any size.

See every example with its spec in the **[gallery](GALLERY.md)**. The full spec is `slate/schema.json`; point your editor at it with `"$schema"` for autocomplete.

## Design principles

- **What, why and how on each page, for a newcomer.** The title names the thing and says what it does; jargon gets explained the first time it appears.
- **Claims carry their scope.** "Writes each call before the tool runs", not "every call, always".
- **One system, three altitudes**, with one motif carried through them so the reader feels the zoom.
- **Draw the thing, not a box with its name in it.**
- **One hero**, physically bigger or lit. Accent for the path that works, danger for what breaks.
- **Real data only**: real rows, real commands, real errors.

## With Claude

`skills/slate/SKILL.md` teaches Claude to design with slate: those principles, the primitives, a review pass that looks at every page like a reader, and worked examples. For Claude Code:

```bash
git clone https://github.com/cunicopia-dev/slate
mkdir -p ~/.claude/skills && cp -r slate/skills/slate ~/.claude/skills/
```

Then ask for what you want: "functional, hybrid and technical views of our ingestion pipeline", "a big-number slide on last quarter's latency".

## How it works

```mermaid
flowchart LR
  J[deck.json] --> K[slate check<br/>schema, ids, icons, glyphs,<br/>what + why per view]
  K --> G[Page frame<br/>eyebrow, claim, what, why]
  G --> C{Primitives}
  C --> F[canvas<br/>glyphs, chains, text, lines]
  C --> A[architecture<br/>ELK + lanes, scored]
  C --> P[pillars / capabilities]
  A & P & F --> S[Shapes]
  S --> D[.drawio<br/>Google Fonts by name]
  S --> V[.svg with font subsets<br/>.png through cairo]
```

- **Page frame** (`slate/compose.py`): the editorial header (eyebrow, a title that shrinks to stay on one line, What and Why side by side), then the drawing area. The `enterprise` theme keeps the classic title band.
- **Type** (`slate/fonts/`): Newsreader Display, Inter and JetBrains Mono, all under the SIL OFL. Text wraps at widths measured from the font files. SVG embeds only the glyphs a page uses; PNG points cairo at the shipped fonts.
- **Drawn objects** (`slate/glyphs.py`, `slate/components/canvas.py`): line drawings in one stroke weight, so any set sits together. Glows are layered strokes rather than filters, so every renderer draws them.
- **Architecture layout** (`slate/layout.py`): candidate layouts from [ELK](https://eclipse.dev/elk/) plus a lanes layout, scored on size, crossings and bends.
- **Renderers** (`slate/render/`) only draw shapes. draw.io gets native, editable cells; objects it has no shape for become image cells holding their own SVG.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Open issues are on [GitHub](https://github.com/cunicopia-dev/slate/issues).

## License

Apache-2.0 (see `LICENSE`). The AWS icons are © Amazon and included unmodified under CC BY-ND 2.0; ELK is included under EPL-2.0; the fonts are under the SIL Open Font License 1.1. Details in `NOTICE`.
