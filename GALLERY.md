# Gallery

Every example in `examples/`, with what it shows. Render any of them with `slate render examples/<name>.json`.

## Three views of one system

[`examples/mcp-audit-chain.json`](examples/mcp-audit-chain.json) explains a tamper-evident audit log for MCP tool calls at three altitudes, theme `noir`. Each page says what (subtitle), why (beside the claim) and how (the drawing), and a chain runs through all three.

**1. Functional.** One real case: an agent asks to send an email. The call is written down before the tool runs, a refused branch shows "no record, no call", and every row drops a link into the ledger. `glyph`, `chain`, pill `rect`s with a glow, numbered `label` texts.

![functional](images/mcp-audit-chain-1-functional.png)

**2. Hybrid.** The same flow with the parts a builder touches: the `auditTools` bracket around the server's tools, the auditor's three methods, four interchangeable stores, the CLI, and a vertical chain hanging down to an anchor.

![hybrid](images/mcp-audit-chain-2-hybrid.png)

**3. Technical.** Two real rows drawn as links, an arrow from one row's hash to the next row's `prev_hash`, the formula, the append under one lock, and what a check catches. A `note` at the foot says where the data came from.

![technical](images/mcp-audit-chain-3-technical.png)

**The same deck on `paper`**: change one word, `"theme": "paper"`.

![paper](images/mcp-audit-chain-paper.png)

## The same idea, another system

[`examples/mcp-app-kit.json`](examples/mcp-app-kit.json) explains a kit for building MCP Apps, theme `paper`. Its motif is a frame inside the chat: the app inside a chat window, the host holding the frame, the sandbox around the page.

**1. Functional.** Without an app the answer is a sentence; with one it's a page you can click. Numbered badges tie each job to the spot in the window where it happens.

![functional](images/mcp-app-kit-1-functional.png)

**2. Hybrid.** Your page, the host and your server, each with the real code and messages, and the build steps along the bottom.

![hybrid](images/mcp-app-kit-2-hybrid.png)

**3. Technical.** The locked frame inside the host page, the JSON-RPC messages across its edge, the host as the only holder of the session, and the lessons built into the bridge.

![technical](images/mcp-app-kit-3-technical.png)

## A first page

[`examples/first.json`](examples/first.json): the smallest useful architecture: three nodes, one group, two steps.

![first](images/first.png)

## A system, in three pages

[`examples/osrsatlas.json`](examples/osrsatlas.json) explains [osrsatlas.com](https://osrsatlas.com) the way a consultant would: why it exists, what makes it work, how it's built.

**1. What it is**: `pillars`, each card leading with a real number.

![what it is](images/osrsatlas-1-what-it-is.png)

**2. What makes it work**: `capabilities`, each thing a user can do mapped to the services behind it.

![what makes it work](images/osrsatlas-2-what-makes-it-work.png)

**3. How it's built**: `architecture` with two role lanes (serving and data refresh), an external API, and numbered steps.

![how it's built](images/osrsatlas-3-how-its-built.png)

## Canvas

[`examples/canvas.json`](examples/canvas.json): pages drawn by hand on the `canvas` primitive, all from real data.

**Big number.** One hero figure, one sentence saying what it means, two supporting figures behind a rule, a source line.

![big number](images/canvas-1-big-number.png)

**Timeline.** Milestones on a line: date and title above, what each delivered below; the last dot larger because that's where we are.

![timeline](images/canvas-2-timeline.png)

**2x2 from live data.** Methods plotted on cash needed (log scale) against GP an hour, quadrants named for the reader's choice, the winning quadrant tinted.

![2x2](images/canvas-3-two-by-two.png)

**Mixed page.** A big number (span 5) beside a capabilities table renamed "What it does / What it costs" (span 7).

![mixed](images/canvas-4-mixed-number-and-table.png)
