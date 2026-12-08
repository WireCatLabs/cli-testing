// EmbeddingGemma through cli-core's own ONNX embedder, any of the model's ONNX files, 6 threads.
//   node embed-onnx.mjs <cli-core dist> <models dir> <id> <onnx file> <data file> <set.json> <passage|query> <out.f32>
import { readFileSync, writeFileSync } from "node:fs"
import { loadavg } from "node:os"
import { join } from "node:path"
import { pathToFileURL } from "node:url"

const [dist, directory, id, onnx, data, setPath, kind, out] = process.argv.slice(2)
const load = (path) => import(pathToFileURL(join(dist, path)).href)
const { textModel } = await load("embeddings/models.js")
const { openLocalEmbedder } = await load("embeddings/embed.js")
const model = { ...textModel("embeddinggemma"), id, onnx, externalData: data, files: [] }
const embedder = await openLocalEmbedder(model, directory, { threads: 6 })
const texts = JSON.parse(readFileSync(setPath, "utf8")).texts
const started = performance.now()
const load1 = loadavg()[0]
const vectors = []
for (let at = 0; at < texts.length; at += 128) vectors.push(...(await embedder.embed(texts.slice(at, at + 128), kind)))
const seconds = (performance.now() - started) / 1000
const dims = vectors[0].length
const flat = new Float32Array(vectors.length * dims)
vectors.forEach((vector, row) => {
  flat.set(vector, row * dims)
})
writeFileSync(out, Buffer.from(flat.buffer))
const perSecond = (texts.length / seconds).toFixed(2)
process.stdout.write(
  `${JSON.stringify({ out, id, texts: texts.length, seconds: Math.round(seconds), perSecond, load1: load1.toFixed(1), loadEnd: loadavg()[0].toFixed(1) })}\n`,
)
await embedder.close()
