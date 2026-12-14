// Lay out one ELK graph: JSON in on stdin, positioned JSON out on stdout.
import ELK from 'elkjs/lib/elk.bundled.js'

let raw = ''
for await (const chunk of process.stdin) raw += chunk
const elk = new ELK()
const out = await elk.layout(JSON.parse(raw))
process.stdout.write(JSON.stringify(out))
