// EmbeddingGemma through llama.cpp (node-llama-cpp, as qmd ships it) on Vulkan or on the CPU, one variant per run.
//   node gpu-llama.mjs <node-llama-cpp dir> <model.gguf> <set.json> <out dir> gpu=vulkan|cpu threads=6 parallel=1
import { readFileSync, writeFileSync } from "node:fs"
import { loadavg } from "node:os"
import { join } from "node:path"
import { pathToFileURL } from "node:url"

const [library, modelPath, setPath, outDir, ...rest] = process.argv.slice(2)
const opts = Object.fromEntries(rest.map((arg) => arg.split("=")))
const gpu = opts.gpu ?? "vulkan"
const threads = Number(opts.threads ?? 6)
const parallel = Number(opts.parallel ?? 1)
const label = opts.label ?? `llama-${gpu}-p${parallel}`
const prefix = "title: none | text: "

const { getLlama } = await import(pathToFileURL(join(library, "dist/index.js")).href)
const llama = await getLlama({ gpu: gpu === "cpu" ? false : gpu, build: "never", usePrebuiltBinaries: true })
const model = await llama.loadModel({ modelPath, gpuLayers: gpu === "cpu" ? 0 : "max" })
const contexts = await Promise.all(
  Array.from({ length: parallel }, () => model.createEmbeddingContext({ contextSize: 2048, threads })),
)
const texts = JSON.parse(readFileSync(setPath, "utf8")).texts
const unit = (vector) => {
  const length = Math.hypot(...vector)
  return Float32Array.from(vector, (value) => value / length)
}
await contexts[0].getEmbeddingFor(`${prefix}${texts[0]}`)
const vectors = new Array(texts.length)
const before = loadavg()
const started = performance.now()
await Promise.all(
  contexts.map(async (context, lane) => {
    for (let index = lane; index < texts.length; index += parallel)
      vectors[index] = unit((await context.getEmbeddingFor(`${prefix}${texts[index]}`)).vector)
  }),
)
const seconds = (performance.now() - started) / 1000
const after = loadavg()
const dims = vectors[0].length
const flat = new Float32Array(vectors.length * dims)
vectors.forEach((vector, row) => {
  flat.set(vector, row * dims)
})
const set = setPath.split("/").at(-1).replace(".json", "")
writeFileSync(join(outDir, `${set}-${label}.f32`), Buffer.from(flat.buffer))
const line = {
  set,
  label,
  gpu: llama.gpu,
  device: (await llama.getGpuDeviceNames?.())?.join(", ") ?? null,
  threads,
  parallel,
  texts: texts.length,
  seconds: Number(seconds.toFixed(1)),
  perSecond: Number((texts.length / seconds).toFixed(2)),
  load1Before: Number(before[0].toFixed(1)),
  load1After: Number(after[0].toFixed(1)),
  at: new Date().toISOString(),
}
writeFileSync(join(outDir, "results.jsonl"), `${JSON.stringify(line)}\n`, { flag: "a" })
process.stdout.write(`${JSON.stringify(line)}\n`)
await Promise.all(contexts.map((context) => context.dispose()))
await model.dispose()
await llama.dispose()
