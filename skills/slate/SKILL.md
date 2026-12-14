---
name: slate
description: Design slides, diagrams and decks that teach at a glance: big numbers, timelines, 2x2s, journeys, capability maps, functional-to-technical mappings and AWS architecture with official icons. slate lays out and renders what you design as an editable draw.io deck plus PNG and SVG. Use when kc asks for a diagram, an architecture picture, a "real" version of a mermaid diagram, an explainer slide, a deck about a system or product, or any visual meant to help people understand something.
---

# slate

You are the art director. slate is your studio: it gives you a page grid, a theme, layout engines, the official icon packs and renderers. The built-in components are **primitives and starting points**, not templates to fill in. Compose them, combine them, or draw something new on the canvas when the story needs it.

Run it as `slate` (install: `pipx install slate-studio`; check with `slate --help`). If the command is missing, install it before designing anything. Example specs and their images live in the slate repo (github.com/cunicopia-dev/slate) under `examples/` and `images/`.

## What makes a page worth looking at

- **One idea per page.** Say it as the title, a full sentence with a verb: "Your gold buys more than it did a year ago", not "Economy overview".
- **One hero.** Each page has one thing the eye lands on first: a number, a shape, a single highlighted dot. Everything else is quieter (smaller, muted, thinner).
- **Show, then say.** A picture or a number carries the idea; text is the caption. If a page needs a paragraph to make sense, the visual is wrong.
- **Less text.** A slide is read in seconds. Cut every word that doesn't change what the reader understands. Numbers beat adjectives.
- **Make the reader's question the structure.** A timeline for "how did we get here", a 2x2 for "which one fits me", a mapping for "what makes it work", a big number for "how much".
- **Highlight the answer.** Colour one thing (the recommended option, the live system, the outlier). If everything is highlighted, nothing is.
- **Real data only.** Every number and every dot comes from a real source, and the page says which (a small source line is enough). Never invent figures to fill a layout.
- **Restraint.** Enterprise look: white ground, navy and slate type, one accent, official icons carrying the colour. No gradients, no drop shadows, no rounded cards for decoration.

## The primitives

| Primitive | Good for | Notes |
|---|---|---|
| `canvas` | Anything the others would make generic: big numbers, timelines, 2x2s, journeys, before/after, visual metaphors | Shapes on a grid (24x12 by default): `text`, `rect`, `circle`, `icon`, `line`, `badge`. Theme colours by name (`accent`, `title`, `text`, `muted`, `soft`, `rule`) or any hex; type sizes by name (`hero`, `display`, `title`, `heading`, `body`, `caption`, `small`). Lines can join shapes by `id`. |
| `pillars` | What something is, why it exists, what you can do with it (functional) | Cards with an optional big `stat`. 2 to 6 cards. |
| `capabilities` | What it does, and what makes each part work (hybrid) | Rows of plain-words capabilities mapped to official icons. Rename the column heads (`left`, `right`) to fit, e.g. "What it does" / "What it costs". |
| `architecture` | How it's built (technical) | Nodes with official icons, groups, edges. Laid out and routed automatically; role groups stack as lanes. |

Pages can hold several primitives side by side: `"components": [{..., "span": 5}, {..., "span": 7}]`. A big number beside a table, a story beside the architecture.

Every page can also take `"steps"`: numbered notes in a light panel on the right, each pointing at something on the page (`"at"`: a shape or node id, or an edge `"a>b"`) with a matching marker. Use them to walk a reader through a flow in order.

When you've drawn the same canvas layout by hand three times and it's still the right answer, propose promoting it to a primitive.

## Process

1. **Who is reading, and what should they understand afterwards?** Write that down as a sentence per page before you touch JSON.
2. **Choose the form for each sentence.** Sketch it in your head: where's the hero, what's quiet, what's the one highlighted thing.
3. **Gather real data** for every number and point. Note the source.
4. **Write the deck** (`docs/deck.json` or wherever it belongs). Start it with `"$schema"` pointing at slate's `schema.json` so editors can autocomplete. For architecture and capabilities, find icons with `slate icons <term>`; use real ids only.
5. **Check, then render:** `slate check docs/deck.json` names any wrong field, mistyped icon or step pointing nowhere; fix those first. Then `slate render docs/deck.json`. One `.drawio` (a tab per page) plus a PNG and SVG per page. Read the report: architecture scale below 0.75 or type scale below 0.8 means too much on the page.
6. **Look at every PNG like a reader.** Where does the eye land first? Is that the point? What can go? Fix and re-render; it's cheap. Fix problems at the root (wrong form, too much content), not with nudges.
7. **Show the PNGs** and give the `.drawio` path: everything stays editable.

## Worked examples

All in the slate repo; read the JSON next to its image before designing something similar.

- `examples/osrsatlas.json`, images `images/osrsatlas-*.png`: a three-page system deck. What it is (pillars with stats), what makes it work (capabilities), how it's built (architecture with lanes and steps).
- `examples/canvas.json`, images `images/canvas-*.png`:
  1. **Big number.** One hero figure, one sentence saying what it means, two supporting figures behind a rule, a source line.
  2. **Timeline.** Milestones on a line: date and title above, what it delivered below; the last dot larger because it's where we are.
  3. **2x2 from live data.** Methods plotted on cash needed (log) against GP an hour; quadrants named for the reader's choice, the winning quadrant tinted and its dot highlighted.
  4. **Mixed page.** A big number on the left (span 5) beside a capabilities table renamed "What it does / What it costs" (span 7).

## Architecture specifics

- Group by role, not by service type ("Serving path", "Data refresh"). Two or more role groups in a region stack as lanes.
- Users and third-party APIs sit outside the cloud group (`kind: "external"` for groups of them).
- Nouns people use for labels; detail in a sublabel of at most four words. Label edges only when ambiguous (a path, a protocol, a schedule). Dashed means reads or optional.
- Past about 12 nodes, split into an overview and a detail page.
- Group kinds: `aws.cloud`, `aws.account`, `aws.region`, `aws.vpc`, `aws.subnet.public`, `aws.subnet.private`, `aws.asg`, `datacenter`, `external`, `generic`.
