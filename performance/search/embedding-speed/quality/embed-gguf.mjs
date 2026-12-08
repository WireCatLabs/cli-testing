// EmbeddingGemma GGUF through llama.cpp (node-llama-cpp), on Vulkan or on 6 CPU threads, with cli-core's prefixes.
//   node embed-gguf.mjs <node-llama-cpp dir> <model.gguf> <set.json> <passage|query> <out.f32> <vulkan|cpu>
import { readFileSync, writeFileSync } from "node:fs"
import { loadavg } from "node:os"
import { join } from "node:path"
import { pathToFileURL } from "node:url"

const [library, modelPath, setPath, kind, out, device = "vulkan"] = process.argv.slice(2)
const prefix = { query: "task: search result | query: ", passage: "title: none | text: " }[kind]
const { getLlama } = await import(pathToFileURL(join(library, "dist/index.js")).href)
const llama = await getLlama({ gpu: device === "cpu" ? false : device, build: "never" })
const model = await llama.loadModel({ modelPath, gpuLayers: device === "cpu" ? 0 : "max" })
const context = await model.createEmbeddingContext({ contextSize: 2048, threads: 6 })
const texts = JSON.parse(readFileSync(setPath, "utf8")).texts
const unit = (vector) => {
  let sum = 0
  for (const value of vector) sum += value * value
  const length = Math.sqrt(sum)
  return Float32Array.from(vector, (value) => value / length)
}
const started = performance.now()
const load1 = loadavg()[0]
const vectors = []
for (const text of texts) {
  const tokens = model.tokenize(`${prefix}${text}`)
  // A text longer than the context keeps its beginning, as cli-core cuts at 2,048 tokens.
  const input = tokens.length > 2040 ? model.detokenize(tokens.slice(0, 2040)) : `${prefix}${text}`
  vectors.push(unit((await context.getEmbeddingFor(input)).vector))
}
const seconds = (performance.now() - started) / 1000
const dims = vectors[0].length
const flat = new Float32Array(vectors.length * dims)
vectors.forEach((vector, row) => {
  flat.set(vector, row * dims)
})
writeFileSync(out, Buffer.from(flat.buffer))
const perSecond = (texts.length / seconds).toFixed(2)
process.stdout.write(
  `${JSON.stringify({ out, device: llama.gpu, texts: texts.length, seconds: Math.round(seconds), perSecond, load1: load1.toFixed(1), loadEnd: loadavg()[0].toFixed(1) })}\n`,
)
await context.dispose()
await model.dispose()
await llama.dispose()
