// Search quality per model on the same slice and questions as ../embedding-speed/quality/analyse.mjs: each question
// ranks records by its best chunk; counted are questions with a key record in the top 10, with all of them, key
// records found of all, and a key record first.
//   node score.mjs <sets dir> <out dir> <model id>...
import { readFileSync } from "node:fs"
import { join } from "node:path"

const [sets, out, ...ids] = process.argv.slice(2)
const { records } = JSON.parse(readFileSync(join(sets, "chunks.json"), "utf8"))
const { queries } = JSON.parse(readFileSync(join(sets, "queries.json"), "utf8"))
const read = (name) => {
  const bytes = readFileSync(join(out, `${name}.f32`))
  return new Float32Array(bytes.buffer, bytes.byteOffset, bytes.length / 4)
}

for (const id of ids) {
  const chunks = read(`chunks-${id}`)
  const asked = read(`queries-${id}`)
  const dims = chunks.length / records.length
  let any10 = 0
  let all10 = 0
  let keys10 = 0
  let keys = 0
  let first = 0
  queries.forEach((query, q) => {
    const best = new Map()
    records.forEach((record, c) => {
      let score = 0
      for (let d = 0; d < dims; d++) score += asked[q * dims + d] * chunks[c * dims + d]
      if (score > (best.get(record) ?? -2)) best.set(record, score)
    })
    const ranked = [...best].sort((a, b) => b[1] - a[1]).map(([record]) => record)
    const top10 = new Set(ranked.slice(0, 10))
    const found = query.sources.filter((source) => top10.has(source)).length
    any10 += found > 0 ? 1 : 0
    all10 += found === query.sources.length ? 1 : 0
    first += query.sources.includes(ranked[0]) ? 1 : 0
    keys10 += found
    keys += query.sources.length
  })
  process.stdout.write(
    `${JSON.stringify({ id, dims, questions: queries.length, keys, any10, all10, keysIn10: +(keys10 / keys).toFixed(3), first })}\n`,
  )
}
