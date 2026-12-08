// cli-core's own local embedder (openLocalEmbedder from a built dist), fed the way sync feeds it: slices of `pool`
// passages in store order. Run once with main's dist and once with the branch's, then compare the vectors.
//   node e2e.mjs <cli-core dist> <set.json> <out dir> <label> [pool]
import { readFileSync, writeFileSync } from "node:fs"
import { loadavg } from "node:os"
import { join } from "node:path"
import { pathToFileURL } from "node:url"

const [dist, setPath, outDir, label, poolArg = "128", modelId = "embeddinggemma"] = process.argv.slice(2)
const pool = Number(poolArg)
const load = (path) => import(pathToFileURL(join(dist, path)).href)
const { textModel } = await load("embeddings/models.js")
const { openLocalEmbedder, textModelsDirectory, defaultThreads } = await load("embeddings/embed.js")

const embedder = await openLocalEmbedder(textModel(modelId), textModelsDirectory(), {
  threads: defaultThreads(),
})
const texts = JSON.parse(readFileSync(setPath, "utf8")).texts
await embedder.embed(texts.slice(0, 3), "passage")
const before = loadavg()
const started = performance.now()
const vectors = []
for (let at = 0; at < texts.length; at += pool)
  vectors.push(...(await embedder.embed(texts.slice(at, at + pool), "passage")))
const seconds = (performance.now() - started) / 1000
const after = loadavg()
const flat = new Float32Array(vectors.length * vectors[0].length)
vectors.forEach((vector, row) => {
  flat.set(vector, row * vector.length)
})
const set = setPath.split("/").at(-1).replace(".json", "")
writeFileSync(join(outDir, `${set}-${label}.f32`), Buffer.from(flat.buffer))
const line = {
  set,
  label,
  model: modelId,
  pool,
  texts: texts.length,
  seconds: Number(seconds.toFixed(1)),
  perSecond: Number((texts.length / seconds).toFixed(2)),
  load1Before: Number(before[0].toFixed(1)),
  load1After: Number(after[0].toFixed(1)),
  at: new Date().toISOString(),
}
writeFileSync(join(outDir, "results.jsonl"), `${JSON.stringify(line)}\n`, { flag: "a" })
process.stdout.write(`${JSON.stringify(line)}\n`)
await embedder.close()
