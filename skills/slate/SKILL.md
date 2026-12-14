---
name: slate
description: Turn an architecture, system or process into a clean diagram with official AWS icons, rendered as an editable draw.io file plus SVG and PNG. Use when kc asks for an architecture diagram, an AWS-style diagram, a "real" version of a mermaid diagram, a capability map or a functional diagram for a client.
---

# slate

The tool lives at `/mnt/x/code/slate` (repo cunicopia-dev/slate); run it as `/mnt/x/code/slate/.venv/bin/slate`. Below, `slate` means that path.

You write a JSON spec. slate lays it out and draws it. Never place coordinates or pick colours: the layout engine and the theme do that.

## Process

1. **Pick the audience, then the theme.**
   - `technical`: engineers. Official icons, AWS group conventions, protocols on arrows.
   - `functional`: executives and clients. No vendor icons. Boxes named for what they do ("Price ingestion"), not what they are ("Lambda").
   - `hybrid`: the consulting middle ground. Functional names with a small service icon.
2. **Find the icons.** Run `slate icons <term>` for each service. Use real ids only. Short aliases exist for common services (`aws.s3`, `aws.sqs`, `aws.iam`). General icons are `aws.gen.*` (users, internet, client, database).
3. **Write the spec** to a file named for the system, in the project it describes (for example `docs/architecture.json`).
4. **Render**: `slate render docs/architecture.json`. It writes `.drawio`, `.svg` and `.png` next to the spec. Add `--theme functional` for another view of the same spec.
5. **Read the layout report and look at the PNG** before you show it. `render` prints, per page, the scale it was drawn at, edge crossings and bends. Below 0.75x the text is too small for a slide: cut nodes or split into two pages. Crossings above 2: reconsider grouping or edge order. Fix crowding by cutting, not by adding.
6. **Show the PNG** and give the `.drawio` path for editing.

## Page options

- `"size"`: `1920x1080` (default, a slide), `1280x720`, `4:3`, `a4`, `letter`, any `WxH`, or `auto` to fit the diagram.
- `"steps"`: numbered notes in a gray panel on the right. Each can point at a node (`"at": "api"`) or an edge (`"at": "cf>api"`), which puts a matching numbered marker on the diagram. Use them to walk a reader through the flow in order, or to call out the parts that matter. Keep each step to one or two sentences; five steps is plenty.
- `"direction"`: `right`, `down`, or `auto` (tries both, keeps whichever fills the page better).

## Taste

- One idea per diagram. Past about 12 nodes, split it into an overview and a detail.
- Label nodes with the noun people use ("API", "Daily job"). Put the detail in `sublabel`, at most four words.
- Label an edge only when the arrow alone is ambiguous: a path (`/api/*`), a protocol, a schedule. Most edges need no label.
- Dashed edges mean "reads" or "optional"; solid means the main flow.
- Groups mean containment: account, region, VPC, subnet, or one deployable unit. Don't group just to make boxes look tidy.
- Things outside your system (users, third-party APIs) sit outside the cloud group. Use `kind: "external"`.
- Flow runs left to right (`direction: "right"`) unless the system is a stack, then top to bottom. `auto` lets the optimizer pick.
- Group by role, not by service type. "Serving path" and "Data refresh" tell a story; "all the Lambdas" does not.
- The title stands alone in its own band across the full width. Nothing sits beside it.
- The steps panel is a light note beside the diagram, only as tall as its steps. Never a heavy block.
- Keep the restrained enterprise look: no gradients, no rounded cards, no extra colours. The official icons carry the colour.
- Density: the diagram should fill its space. If it floats in white space or comes out small, the spec has too much in it or the grouping fights the flow.

## Example

```json
{
  "title": "osrsatlas.com",
  "subtitle": "Static site, one capped API, scheduled jobs.",
  "theme": "technical",
  "groups": [
    { "id": "aws", "kind": "aws.cloud", "label": "AWS", "children": ["region"] },
    { "id": "region", "kind": "aws.region", "label": "us-east-1", "children": ["cf", "site", "api"] }
  ],
  "nodes": [
    { "id": "player", "icon": "aws.gen.users", "label": "Players" },
    { "id": "cf", "icon": "aws.cloudfront", "label": "CloudFront", "sublabel": "cached" },
    { "id": "site", "icon": "aws.s3", "label": "Site bucket" },
    { "id": "api", "icon": "aws.lambda", "label": "API", "sublabel": "max 5 at once" }
  ],
  "edges": [["player", "cf"], ["cf", "site", "/*"], ["cf", "api", "/api/*"]]
}
```

Group kinds: `aws.cloud`, `aws.account`, `aws.region`, `aws.vpc`, `aws.subnet.public`, `aws.subnet.private`, `aws.asg`, `datacenter`, `external`, `generic`.

The full example is `examples/osrsatlas.json` in the slate repo.
