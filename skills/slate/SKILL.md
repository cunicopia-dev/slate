---
name: slate
description: Make slides and diagrams that look like a consultancy made them: functional pages (what something is and why), hybrid pages (what it does and what makes it work), and technical cloud architecture with official AWS icons. Renders an editable draw.io deck plus PNG and SVG per page. Use when kc asks for an architecture diagram, an AWS-style diagram, a "real" version of a mermaid diagram, an explainer slide, a capability map, or a deck about a system or product.
---

# slate

The tool lives at `/mnt/x/code/slate` (repo cunicopia-dev/slate); run it as `/mnt/x/code/slate/.venv/bin/slate`. Below, `slate` means that path.

You write a JSON deck. slate composes each page on a grid and lays out its component to fill the space. Never place coordinates or pick colours.

## Pick the component for the question the page answers

Each page holds one component. The component is what the page *says*. It is not a style.

| The reader asks | Component | What it holds |
|---|---|---|
| What is it, why does it exist, what can I do with it? | `pillars` (functional) | 2 to 6 cards: an optional big number (`stat`, `stat_label`), a title, one plain sentence, a few points. No cloud icons. |
| What does it do, and what makes each part work? | `capabilities` (hybrid) | One row per thing a user can do, in plain words, with the official icons of what delivers it. |
| How is it built? | `architecture` (technical) | Cloud architecture: nodes with official icons, groups, edges. |

A functional page is never cloud architecture. If you find yourself drawing services on a page meant for a client or an executive, you picked the wrong component.

A good deck about a system runs functional → hybrid → technical: why it exists, what makes it work, how it's built.

## Process

1. Decide who reads it, and which questions they need answered. One page per question.
2. For architecture and capabilities, find icons with `slate icons <term>`. Use real ids only. Aliases cover common names (`aws.s3`, `aws.sqs`, `aws.iam`); general icons are `aws.gen.*` (users, internet, client, database).
3. Write the deck to a file in the project it describes, for example `docs/deck.json`.
4. Render: `slate render docs/deck.json`. It writes one `.drawio` (a tab per page) and a PNG and SVG per page.
5. Read the report it prints for each page. Architecture: the scale it was drawn at (below 0.75 is too small for a slide: cut nodes or split the page), crossings and bends. Pillars and capabilities: the type scale (below 0.8 means too much text: cut words).
6. Look at every PNG before you show it. Fix crowding by cutting, not by adding.
7. Show the PNGs and give the `.drawio` path for editing.

## Page rules

- The title stands alone in its own band across the full width. The subtitle is one sentence that says the page's point.
- The component's top edge lines up with the steps panel's top edge; its left edge lines up with the title. Nothing floats in the middle.
- `"size"`: `1920x1080` (default), `1280x720`, `4:3`, `a4`, `letter` or any `WxH`.
- `"steps"`: numbered notes in a light panel on the right, only as tall as its steps. Each can point at something on the page (`"at": "api"`, an edge `"at": "cf>api"`, a pillar or row id) and gets a matching numbered marker there. Use them to walk a reader through the flow in order. One or two sentences each; five is plenty.
- Keep the restrained enterprise look: no gradients, no rounded cards, no extra colours. The official icons carry the colour.

## Writing

- Plain words a non-expert understands. "Plan a session", not "Session optimization service".
- Pillar titles are what the reader gets, not feature names. Lead with a number when one exists (`stat`): a real count, a price, a date. One sentence of text, then short concrete points. Numbers beat adjectives; less prose beats more.
- Capability rows name what a user does; system labels name the job each piece does ("Solver", "Live prices"), not just the service.

## Architecture rules

- Group by role, not by service type. "Serving path" and "Data refresh" tell a story; "all the Lambdas" does not. When a region holds two or more role groups, slate stacks them as lanes, so the diagram grows down instead of across; edges between lanes run vertically through the gap between them.
- Things outside your system (users, third-party APIs) sit outside the cloud group: use `kind: "external"` for groups of them.
- Label nodes with the noun people use ("API Lambda", "Daily job"). Put detail in `sublabel`, at most four words.
- Label an edge only when the arrow alone is ambiguous: a path (`/api/*`), a protocol, a schedule. Dashed means "reads" or "optional".
- Past about 12 nodes, split into an overview page and a detail page.

Group kinds: `aws.cloud`, `aws.account`, `aws.region`, `aws.vpc`, `aws.subnet.public`, `aws.subnet.private`, `aws.asg`, `datacenter`, `external`, `generic`.

## Example

`examples/osrsatlas.json` in the slate repo is a full three-page deck: what OSRS Atlas is (pillars), what makes it work (capabilities), how it's built (architecture with lanes and steps). Copy its shape.
