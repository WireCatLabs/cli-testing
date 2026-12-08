// Cosine of each file's vectors to the full model's, and recall@10 of the dev questions' key records per file.
import { existsSync, readFileSync } from "node:fs"
import { join } from "node:path"

const [here] = process.argv.slice(2)
const dims = 768
const read = (name) => {
  const path = join(here, "vectors", `${name}.f32`)
  if (!existsSync(path)) return undefined
  const bytes = readFileSync(path)
  return new Float32Array(bytes.buffer, bytes.byteOffset, bytes.length / 4)
}
const dot = (a, i, b, j) => {
  let sum = 0
  for (let d = 0; d < dims; d++) sum += a[i * dims + d] * b[j * dims + d]
  return sum
}
const out = (line) => process.stdout.write(`${JSON.stringify(line)}\n`)

for (const set of ["quality", "queries"]) {
  const full = read(`${set}-fp32`)
  if (!full) continue
  for (const file of ["q4", "q8-vulkan", "q8-cpu"]) {
    const other = read(`${set}-${file}`)
    if (!other) continue
    const rows = full.length / dims
    const scores = Array.from({ length: rows }, (_, row) => dot(full, row, other, row)).sort((a, b) => a - b)
    const mean = scores.reduce((sum, value) => sum + value, 0) / rows
    out({
      set,
      file,
      vsFull: {
        lowest: +scores[0].toFixed(5),
        p05: +scores[Math.floor(rows * 0.05)].toFixed(5),
        mean: +mean.toFixed(5),
      },
    })
  }
}

const { records } = JSON.parse(readFileSync(join(here, "sets/chunks.json"), "utf8"))
const { queries } = JSON.parse(readFileSync(join(here, "sets/queries.json"), "utf8"))
// A store half re-embedded: every other record's chunks from the GGUF file, the rest still 4-bit ONNX.
const half = (() => {
  const a = read("chunks-q4")
  const b = read("chunks-q8-vulkan")
  if (!a || !b) return undefined
  const order = [...new Set(records)]
  const odd = new Set(order.filter((_, at) => at % 2 === 1))
  const mixed = new Float32Array(a.length)
  records.forEach((record, c) => {
    mixed.set((odd.has(record) ? b : a).subarray(c * dims, (c + 1) * dims), c * dims)
  })
  return mixed
})()
for (const [file, queryFile] of [
  ["q4", "q4"],
  ["q8-vulkan", "q8-vulkan"],
  ["fp32", "fp32"],
  ["q4", "q8-vulkan"],
  ["q8-vulkan", "q4"],
  ["half", "q8-vulkan"],
  ["half", "q4"],
]) {
  const chunks = file === "half" ? half : read(`chunks-${file}`)
  const asked = read(`queries-${queryFile}`)
  if (!chunks || !asked) continue
  let any10 = 0
  let any1 = 0
  let all10 = 0
  let keys10 = 0
  let keys = 0
  queries.forEach((query, q) => {
    const best = new Map()
    records.forEach((record, c) => {
      const score = dot(asked, q, chunks, c)
      if (score > (best.get(record) ?? -2)) best.set(record, score)
    })
    const ranked = [...best].sort((a, b) => b[1] - a[1]).map(([record]) => record)
    const top10 = new Set(ranked.slice(0, 10))
    const found = query.sources.filter((source) => top10.has(source)).length
    any10 += found > 0 ? 1 : 0
    any1 += query.sources.includes(ranked[0]) ? 1 : 0
    all10 += found === query.sources.length ? 1 : 0
    keys10 += found
    keys += query.sources.length
  })
  out({
    chunks: file,
    queries: queryFile,
    questions: queries.length,
    anyKeyAt10: any10,
    allKeysAt10: all10,
    keyRecall10: +(keys10 / keys).toFixed(3),
    keyAt1: any1,
  })
}
