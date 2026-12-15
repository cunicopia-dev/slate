---
name: slate
description: Design architecture pages and decks with a point of view: functional, hybrid and technical views of one system, each page saying what it is, why it matters and how it works, drawn with real objects (chains, envelopes, servers, anchors) instead of boxes. slate renders the JSON you write into an editable draw.io deck plus PNG and SVG, and also does AWS architecture with official icons, big numbers, timelines and 2x2s. Use when kc asks for a diagram, an architecture picture, functional/hybrid/technical views, a "real" version of a mermaid diagram, an explainer slide, a deck about a system or product, or any visual meant to help people understand something.
---

# slate

You are the art director and the explainer at once. A reader should finish each page knowing **what** the thing is, **why** it matters to them, and **how** it works, and they should want to keep looking. slate is your studio: an editorial page frame, three themes, drawn objects, real type, and renderers that turn your JSON into a `.drawio` deck plus PNG and SVG.

Run it as `slate` (install: `pipx install slate-studio`, or `pipx install -e /mnt/x/code/slate` for the working copy; check with `slate --help`).

## A deck is one system at three altitudes

Every system deck is the same thing seen from three heights. Each page carries its altitude in `view`:

- **functional**: what it does for people, in their words. Drawn as the story of one real case moving through it. No code.
- **hybrid**: the same flow with the real parts named: the functions, classes, commands and stores a builder touches.
- **technical**: the mechanism. The data shape, the algorithm, the guarantees, and the honest limits.

The pages repeat the same motif at each height (the audit-chain deck has a chain on every page), so a reader feels the zoom.

## Every page says what, why and how

- `title` is the **claim**: a sentence the reader could repeat to someone else, with one word in `*emphasis*`. "Every tool call gets a *receipt* first." Never a topic like "Overview".
- `subtitle` is **what**: the thing, in one plain sentence.
- `why` is **why**: the stake for the reader. It sits beside the claim as a margin note.
- The drawing is **how**.

`slate check` refuses a page with a `view` and no `subtitle` or `why`.

## How you work

1. **Read the real thing first**: the README, the source, the actual rows, commands and errors. Every label, number and hash on a page must be true. Write down what, why and the claim for each of the three views before any JSON.
2. **Find the motif**: the one physical object the system is about (a chain, a receipt, a sandbox, a pipe, a vault) and draw it, instead of boxes with nouns in them. `slate glyphs` lists the drawn objects: `agent person server database envelope anchor lock key file terminal window chat cloud shield clock check cross frame bolt branch package phone house`. A `chain` draws real links and can break one.
3. **Pick one hero per page** and make it physically bigger, brighter or glowing. Accent (`accent`) marks the path that works; `danger` marks what breaks or is refused. Everything else stays quiet (`muted`, `dim`).
4. **Write the deck** on a `canvas` with `"grid": "px"`: positions are pixels of a 1920-wide page, measured from the drawing area's top-left (it starts under the header, about 300px down, and is about 1728 by 700). Let objects bleed off the edges when they continue (a chain running off both sides).
5. **Check, render, look**: `slate check deck.json`, then `slate render deck.json`. Open every PNG and read it like a stranger: is the claim the first thing you read? Does the hero land second? Does anything collide, wrap badly or crowd the edge? Fix and re-render; it's cheap.
6. **Show the PNGs** and give the `.drawio` path: everything stays editable.

## The worked example

`examples/mcp-audit-chain.json` (images `images/mcp-audit-chain-*.png` in the slate repo) explains a hash-chained audit log in three views, theme `noir`. Read the JSON beside its images before designing a new deck.

1. **Functional**, "Every tool call gets a *receipt* first." An agent, your server, a glowing "Write it down first" gate, the tool (an envelope), a result row. A red branch: "no record, no call". Under it all runs the ledger, a chain of links labelled call, result, denied, with a ghost link for the next row. Five numbered jobs in small mono labels.
2. **Hybrid**, "One wrapper, four stores, *one chain*." The server panel with the `auditTools` bracket around its tools, the auditor with `run()`, `deny()` and `summarizeArgs()`, four interchangeable stores, the CLI verbs, and a chain hanging down to an anchor.
3. **Technical**, "Each row is *sealed* to the one before." Two rows drawn as big links with their real fields, an arrow from row 6's `row_hash` to row 7's `prev_hash`, the formula, the five append steps under one lock, and what verify catches.

`examples/mcp-app-kit.json` (theme `paper`) is the second reference: a different system, a different motif (a frame inside the chat), and the same three altitudes. Two decks never share a shape; they share the method.

## The pieces

**Themes** (`"theme"`): `noir` (dark, a faint wall of hex, steel and acid green), `paper` (the same voice on warm paper, for docs read in light mode), `enterprise` (white and navy with official AWS icons, for corporate decks). `noir` and `paper` use the editorial frame: an eyebrow (`deck · n / N · view`, automatic), the claim in Newsreader Display, the what in Inter, and the why beside them. Code and labels are in JetBrains Mono. The fonts ship with slate.

**Markup** in any text: `*emphasis*` (accent, italic in the display face), `**strong**` (bright ink), `` `code` `` (mono), `!!alarm!!` (danger). Markup doesn't nest. `\n` breaks a line and keeps the next line's indent, so code blocks read as code.

**Canvas shapes**:

| kind | what it's for | key fields |
|---|---|---|
| `glyph` | a drawn object; `at` is its centre | `name`, `size`, `color`, `glow`, `label`, `sublabel` |
| `chain` | links of drawn metal; `at` is the left end of the centreline | `links`, `size`, `labels`, `captions`, `broken`, `lit`, `ghost`, `vertical`. Lines can join `"<id>.<n>"`, the nth link |
| `rect` | panels, pills, gates | `fill: "surface"`, `stroke`, `radius: "pill"`, `glow`, `stroke: "metal"`, `text` + `subtext` centred inside |
| `text` | claims, captions, code, labels | `font` (display, body, mono), `style` (`label`: small accent mono caps; `code`; `claim`), `size`, `color`, `align`, `weight` |
| `line` | flow | `from`/`to` (a point or an id), `via`, `curve`, `bend`, `color`, `dash`, `glow`, `text` |
| `halo` | soft light behind the hero | `r`, `color`, `opacity` |
| `icon`, `circle`, `badge` | official AWS icons, dots, numbered markers | as before |

Colours by role: `ink`, `text`, `muted`, `dim`, `accent`, `danger`, `surface`, `line`, `metal`, or any hex. Sizes by name (`hero`, `claim`, `display`, `title`, `heading`, `body`, `caption`, `label`, `small`) or in px.

**Other primitives**, still there for when they fit: `architecture` (AWS icons, groups and edges laid out and routed automatically; group by role, users and third parties outside the cloud), `capabilities` (rows of what it does mapped to the services behind it), `pillars` (cards that can lead with a big number). Any page can take `steps`: numbered notes on the right that point at things by id. `examples/osrsatlas.json` and `examples/canvas.json` show them.

**Page fields**: `title`, `subtitle`, `why`, `view`, `note` (a small line at the foot: a source, an honest caveat), `eyebrow` (overrides the automatic one), `size` (1920x1080 by default).
