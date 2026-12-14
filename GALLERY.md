# Gallery

Every example in `examples/`, with what it shows. Render any of them with `slate render examples/<name>.json`.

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
