// Inside the jail: load and warm scoring time of Core's mMARCO reranker on the first N pair files of /out/pairs
// (50 pairs each, as `search all` scores them). Prints timings and memory only; writes nothing.
import { readdirSync, readFileSync } from "node:fs"
import { resourceUsage } from "node:process"

const N = Number(process.argv[2] ?? 20)
const CORE = "/opt/wcat/node_modules/@wirecat/cli-core/dist"
const { openReranker } = await import(`${CORE}/embeddings/rerank.js`)
const { rerankModel } = await import(`${CORE}/embeddings/models.js`)
const { textModelsDirectory } = await import(`${CORE}/embeddings/embed.js`)
const { plainWords } = await import(`${CORE}/services/pictures.js`)
const { onnxRuntime } = await import(`${CORE}/embeddings/onnx-runtime.js`)
const { meaningEngine } = await import(`${CORE}/embeddings/engine.js`)

const rss = () => Math.round(process.memoryUsage().rss / 2 ** 20)
const before = rss()
const runtime = await onnxRuntime(await meaningEngine({}), process.env)
const t0 = performance.now()
const reranker = await openReranker(rerankModel("mmarco"), textModelsDirectory(process.env), {})
const load = (performance.now() - t0) / 1000
const loaded = rss()
const seconds = []
for (const file of readdirSync("/out/pairs").sort().slice(0, N)) {
  const { question, passages } = JSON.parse(readFileSync(`/out/pairs/${file}`, "utf8"))
  if (!passages.length) continue
  const t = performance.now()
  await reranker.score(plainWords(question), passages)
  seconds.push((performance.now() - t) / 1000)
}
await reranker.close()
const sorted = [...seconds].sort((a, b) => a - b)
process.stdout.write(
  `${JSON.stringify({
    native: runtime.native,
    questions: seconds.length,
    load_s: +load.toFixed(2),
    score_median_s: +sorted[Math.floor(sorted.length / 2)].toFixed(2),
    score_p90_s: +sorted[Math.floor(sorted.length * 0.9)].toFixed(2),
    score_max_s: +sorted.at(-1).toFixed(2),
    rss_before_mb: before,
    rss_loaded_mb: loaded,
    rss_after_mb: rss(),
    max_rss_mb: Math.round(resourceUsage().maxRSS / 1024),
  })}\n`,
)
