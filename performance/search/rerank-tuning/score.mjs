// Inside the jail (no network): Core's own openReranker scores every pair file of /out/<pairs>/ with one model and
// writes /out/scores/<label>/<qid>.json (scores, seconds per pair, tokens per pair). One process, model loaded once,
// so the times are warm times; the load time is printed and stored in /out/scores/<label>/_load.json.
//   node score.mjs <label> <pairs folder> '<model json: {"id","onnx","maxTokens"}>' [threads]
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs"

const [label, pairsDir, modelJson, threadsArg] = process.argv.slice(2)
const CORE = "/opt/wcat/node_modules/@wirecat/cli-core/dist"
const { openReranker } = await import(`${CORE}/embeddings/rerank.js`)
const { textModelsDirectory } = await import(`${CORE}/embeddings/embed.js`)
const { plainWords } = await import(`${CORE}/services/pictures.js`)
const { onnxRuntime } = await import(`${CORE}/embeddings/onnx-runtime.js`)
const { meaningEngine } = await import(`${CORE}/embeddings/engine.js`)

const model = { title: "", languages: "", licence: "", files: [], ...JSON.parse(modelJson) }
const threads = threadsArg ? Number(threadsArg) : undefined
const target = `/out/scores/${label}`
mkdirSync(target, { recursive: true })
const runtime = await onnxRuntime(await meaningEngine({}), process.env)
const t0 = performance.now()
const reranker = await openReranker(model, textModelsDirectory(process.env), threads ? { threads } : {})
const load = (performance.now() - t0) / 1000
writeFileSync(
  `${target}/_load.json`,
  JSON.stringify({ native: runtime.native, load_s: load, threads: threads ?? null }),
)
process.stdout.write(`${JSON.stringify({ label, native: runtime.native, load_s: +load.toFixed(2) })}\n`)
let n = 0
for (const file of readdirSync(`/out/${pairsDir}`).sort()) {
  const out = `${target}/${file}`
  if (existsSync(out)) continue
  const { question, passages } = JSON.parse(readFileSync(`/out/${pairsDir}/${file}`, "utf8"))
  const q = plainWords(question)
  const scores = []
  const seconds = []
  for (const passage of passages) {
    const t = performance.now()
    scores.push((await reranker.score(q, [passage]))[0])
    seconds.push((performance.now() - t) / 1000)
  }
  writeFileSync(out, JSON.stringify({ scores, seconds }))
  if (++n % 10 === 0) process.stdout.write(`${label}: scored ${n}\n`)
}
await reranker.close()
process.stdout.write(`${label}: done ${n}\n`)
