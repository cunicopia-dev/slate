// Lay out ELK graphs: a JSON graph (or an array of candidate graphs) in on
// stdin, the positioned graph(s) out on stdout. One process for a whole batch.
import ELK from 'elkjs/lib/elk.bundled.js'

let raw = ''
for await (const chunk of process.stdin) raw += chunk
const elk = new ELK()
const input = JSON.parse(raw)
const out = Array.isArray(input)
  ? await Promise.all(input.map(g => elk.layout(g).catch(e => ({ error: String(e) }))))
  : await elk.layout(input)
process.stdout.write(JSON.stringify(out))
