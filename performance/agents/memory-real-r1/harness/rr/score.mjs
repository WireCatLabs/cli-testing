// Inside the jail: scores /out/pairs/<qid>.json with Core's own mMARCO reranker (one pair per run, as Core does).
// Writes /out/scores/<qid>.json: scores and seconds. No network: the jail has none.
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs"

const CORE = "/opt/wcat/node_modules/@wirecat/cli-core/dist"
const { openReranker } = await import(`${CORE}/embeddings/rerank.js`)
const { rerankModel } = await import(`${CORE}/embeddings/models.js`)
const { textModelsDirectory } = await import(`${CORE}/embeddings/embed.js`)
const { plainWords } = await import(`${CORE}/services/pictures.js`)

mkdirSync("/out/scores", { recursive: true })
const t0 = performance.now()
const reranker = await openReranker(rerankModel("mmarco"), textModelsDirectory(process.env), {})
const load = (performance.now() - t0) / 1000
process.stdout.write(`${JSON.stringify({ load_s: load })}\n`)
let n = 0
for (const file of readdirSync("/out/pairs")) {
  const target = `/out/scores/${file}`
  if (existsSync(target)) continue
  const { question, passages } = JSON.parse(readFileSync(`/out/pairs/${file}`, "utf8"))
  const t = performance.now()
  const scores = await reranker.score(plainWords(question), passages)
  writeFileSync(
    target,
    JSON.stringify({ scores, seconds: (performance.now() - t) / 1000, load_s: n === 0 ? load : null }),
  )
  if (++n % 10 === 0) process.stdout.write(`scored ${n}\n`)
}
await reranker.close()
process.stdout.write(`done ${n}\n`)
