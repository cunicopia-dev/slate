---
name: slate
description: Design architecture pages and decks with a point of view: functional, hybrid and technical views of one system, each page saying what it is, why it matters and how it works, drawn with real objects (chains, envelopes, servers, anchors) instead of boxes. slate renders the JSON you write into an editable draw.io deck plus PNG and SVG, and also does AWS architecture with official icons, big numbers, timelines and 2x2s. Use when kc asks for a diagram, an architecture picture, functional/hybrid/technical views, a "real" version of a mermaid diagram, an explainer slide, a deck about a system or product, or any visual meant to help people understand something.
---

# slate

You are the art director and the explainer at once. A reader should finish each page knowing **what** the thing is, **why** it matters to them, and **how** it works, and they should want to keep looking. slate is your studio: an editorial page frame, three themes, drawn objects, real type, and renderers that turn your JSON into a `.drawio` deck plus PNG and SVG.

Run it as `slate` (install: `pipx install slate-studio`, or `pipx install -e /mnt/x/code/slate` for the working copy; check with `slate --help`).

## A deck is one system at three altitudes

A system deck shows the same thing from three heights. Each page carries its altitude in `view`:

- **functional**: what it does for people, in their words. Drawn as the story of one real case moving through it. No code.
- **hybrid**: the same flow with the real parts named: the functions, classes, commands and stores a builder touches.
- **technical**: the mechanism. The data shape, the algorithm, what it guarantees and where it stops.

The pages repeat one motif at each height (the audit-chain deck has a chain on each page), so a reader feels the zoom.

## Each page says what, why and how, to a newcomer

Write for a reader who has never heard of the project and may not know the field's terms. They should finish the page able to say what the thing is.

- `title` names the thing and says what it does, in plain words, with one word in `*emphasis*`. "mcp-audit-chain keeps a record of what an AI agent *did*." For hybrid and technical pages, say what the page explains: "How mcp-audit-chain *fits into* an MCP server." A slogan that only makes sense once you know the product ("A tool answer you can click") doesn't name anything; rewrite it.
- `subtitle` is **what**: the thing in one or two sentences. Explain each term a newcomer might not know the first time it appears: "A library for MCP servers, the programs that give an AI agent tools such as email."
- `why` is **why**: the reader's stake, in their terms.
- The drawing is **how**.

The frame shows the title across the page, with What and Why labelled side by side under it. `slate check` refuses a page with a `view` and no `subtitle` or `why`.

## Say exactly what's true

Claims carry their real scope. Absolutes ("every", "never", "always", "only", "all", "nothing", "guaranteed") are usually false somewhere, and the reader can't tell where. Look up the edge case and write the scoped claim instead:

- not "Every tool call gets a receipt", which misses calls the SDK refuses before a handler runs, but "It writes each tool call to a log before the tool runs".
- not "The page reaches your server only through the host", which is wrong once `connectDomains` lists a domain, but "The page's tool calls go through the host".
- not "It signs nothing", but "It doesn't sign rows".

An absolute is fine when the source code makes it true and the page says the scope ("The bridge ignores messages from other windows"). `slate check` prints a note for each absolute word it finds in what a page says; answer each one.

## How you work

1. **Read the real thing first**: the README, the source, the actual rows, commands and errors, including the limits and edge cases. Each label, number and hash on a page must be true. Write down the title, what and why for each of the three views before any JSON, and read them as a newcomer would.
2. **Find the motif**: the one physical object the system is about (a chain, a receipt, a sandbox, a pipe, a vault) and draw it, instead of boxes with nouns in them. `slate glyphs` lists the drawn objects: `agent person server database envelope anchor lock key file terminal window chat cloud shield clock check cross frame bolt branch package phone house`. A `chain` draws real links and can break one.
3. **Pick one hero per page** and make it physically bigger, brighter or glowing. Accent (`accent`) marks the path that works; `danger` marks what breaks or is refused. Everything else stays quiet (`muted`, `dim`).
4. **Write the deck** on a `canvas` with `"grid": "px"`: positions are pixels of a 1920-wide page, measured from the drawing area's top-left (it starts under the header, about 340px down, and is about 1728 by 660). Let objects bleed off the edges when they continue (a chain running off both sides).
5. **Check, render, look**: `slate check deck.json` (fix each problem, answer each note), then `slate render deck.json`. Open each PNG and read it like a stranger: does the title say what the thing is? Is anything assumed that the page doesn't explain? Does the hero land after the title? Does anything collide, wrap badly or crowd the edge? Fix and re-render; it's cheap.
6. **Show the PNGs** and give the `.drawio` path: the deck stays editable.

## The worked examples

`examples/mcp-audit-chain.json` (images `images/mcp-audit-chain-*.png` in the slate repo) explains a hash-chained audit log in three views, theme `noir`. Read the JSON beside its images before designing a new deck.

1. **Functional**, "mcp-audit-chain keeps a record of what an AI agent *did*." An agent, your server, a glowing "Write it down first" gate, the tool (an envelope), a result row. A red branch: "no record, no call". Under it runs the ledger, a chain of links labelled call, result, denied, with a ghost link for the next row. Five numbered jobs in small mono labels.
2. **Hybrid**, "How mcp-audit-chain *fits into* an MCP server." The server panel with the `auditTools` bracket around its tools, the auditor with `run()`, `deny()` and `summarizeArgs()`, four interchangeable stores, the CLI verbs, and a chain hanging down to an anchor.
3. **Technical**, "How the log shows edits: rows are *chained by hash*." Two rows drawn as big links with their real fields, an arrow from row 6's `row_hash` to row 7's `prev_hash`, the formula, the five append steps under one lock, what verify catches, and what it doesn't do.

`examples/mcp-app-kit.json` (theme `paper`) is the second reference: a different system, a different motif (a frame inside the chat), and the same three altitudes. Two decks share the method, not the shape.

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
