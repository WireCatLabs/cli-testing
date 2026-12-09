import { readFileSync } from "node:fs"
import { createRequire } from "node:module"

const ENGINE = "/var/tmp/claude/claude-1000/s/616923935944/scratchpad/state/engines/node-llama-cpp/3.22.3/b403d2d45e61"
const MODEL =
  "/var/tmp/claude/claude-1000/s/616923935944/scratchpad/state/models/text/embeddinggemma-gpu/embeddinggemma-300M-Q8_0.gguf"
const CARD = "/sys/class/drm/card1/device"

const gpu = () => ({
  gtt: Number(readFileSync(`${CARD}/mem_info_gtt_used`, "utf8")) / 2 ** 20,
  vram: Number(readFileSync(`${CARD}/mem_info_vram_used`, "utf8")) / 2 ** 20,
})
const rss = () => process.memoryUsage().rss / 2 ** 20
const show = (label) => {
  const { gtt, vram } = gpu()
  console.log(`${label}: rss ${rss().toFixed(0)} MiB, gtt ${gtt.toFixed(0)} MiB, vram ${vram.toFixed(0)} MiB`)
}

const require = createRequire(`${ENGINE}/node_modules/`)
const { getLlama } = await import(require.resolve("node-llama-cpp"))
show("before")
let at = performance.now()
const llama = await getLlama({ gpu: "auto", build: "never", skipDownload: true, logLevel: "error" })
const model = await llama.loadModel({ modelPath: MODEL, gpuLayers: "max" })
const context = await model.createEmbeddingContext({ contextSize: 2048, threads: 6 })
console.log(`gpu ${llama.gpu}, load ${(performance.now() - at).toFixed(0)} ms`)
show("loaded")
at = performance.now()
await context.getEmbeddingFor(model.tokenize("task: search result | query: когда Маша говорила про отпуск"))
console.log(`first query ${(performance.now() - at).toFixed(0)} ms`)
at = performance.now()
await context.getEmbeddingFor(model.tokenize("task: search result | query: Ivanov contract signed"))
console.log(`second query ${(performance.now() - at).toFixed(0)} ms`)
show("after two queries")
await new Promise((resolve) => setTimeout(resolve, 5_000))
show("idle 5 s")
await context.dispose()
await model.dispose()
await llama.dispose()
show("disposed")
