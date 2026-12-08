// cli-core's own GGUF path in a throwaway WIRECAT_STATE_DIR: installs node-llama-cpp as an engine, embeds a set, and
// compares the vectors to the bench's direct llama.cpp ones.
//   node e2e-gguf.mjs <cli-core dist> <state dir> <set.json> <passage|query> <reference.f32> [count]
import { readFileSync } from "node:fs"
import { join } from "node:path"
import { pathToFileURL } from "node:url"

const [dist, state, setPath, kind, reference, count = "200"] = process.argv.slice(2)
const env = { ...process.env, WIRECAT_STATE_DIR: state }
const load = (path) => import(pathToFileURL(join(dist, path)).href)
const { textModel } = await load("embeddings/models.js")
const { openEmbedder, textModelsDirectory } = await load("embeddings/embed.js")
const model = textModel("embeddinggemma-gpu", env)
const embedder = await openEmbedder(model, textModelsDirectory(env), {
  threads: 6,
  engine: { env, progress: (line) => process.stderr.write(`${line}\n`) },
})
const texts = JSON.parse(readFileSync(setPath, "utf8")).texts.slice(0, Number(count))
const started = performance.now()
const vectors = await embedder.embed(texts, kind)
const seconds = (performance.now() - started) / 1000
const bytes = readFileSync(reference)
const ref = new Float32Array(bytes.buffer, bytes.byteOffset, bytes.length / 4)
let lowest = 1
vectors.forEach((vector, row) => {
  let dot = 0
  for (let d = 0; d < 768; d++) dot += vector[d] * ref[row * 768 + d]
  lowest = Math.min(lowest, dot)
})
process.stdout.write(
  `${JSON.stringify({ texts: texts.length, perSecond: (texts.length / seconds).toFixed(1), lowestVsBench: lowest.toFixed(6) })}\n`,
)
await embedder.close()
