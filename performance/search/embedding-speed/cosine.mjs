// Lowest and mean cosine of every variant's vectors against the baseline run of the same set (unit vectors, 768 dims).
import { readdirSync, readFileSync } from "node:fs"
import { join } from "node:path"

const [outDir, dims = "768"] = process.argv.slice(2)
const read = (name) => {
  const bytes = readFileSync(join(outDir, name))
  return new Float32Array(bytes.buffer, bytes.byteOffset, bytes.length / 4)
}
for (const file of readdirSync(outDir).filter((name) => name.endsWith(".f32") && !name.includes("-base."))) {
  const set = file.split("-")[0]
  const base = read(`${set}-base.f32`)
  const other = read(file)
  const width = Number(dims)
  let lowest = 1
  let sum = 0
  const rows = base.length / width
  for (let row = 0; row < rows; row++) {
    let dot = 0
    for (let dim = 0; dim < width; dim++) dot += base[row * width + dim] * other[row * width + dim]
    lowest = Math.min(lowest, dot)
    sum += dot
  }
  const result = { file, rows, lowest: Number(lowest.toFixed(6)), mean: Number((sum / rows).toFixed(7)) }
  process.stdout.write(`${JSON.stringify(result)}\n`)
}
