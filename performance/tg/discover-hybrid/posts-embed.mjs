// Embeds the kept posts of candidate chats and the queries with WireCat's own runtime (cli-core openLocalEmbedder).
// usage: node posts-embed.mjs <cli-core dir> <copy of discovery.db> <out dir> <e5-small|embeddinggemma> <models dir> <queries file>
// The queries file holds one query a line. Run it on a copy of discovery.db, never on the live one.
import { readFileSync, writeFileSync } from "node:fs"
import { join } from "node:path"
import { performance } from "node:perf_hooks"
import { DatabaseSync } from "node:sqlite"

const [core, dbPath, out, modelId, modelsDir, queriesFile] = process.argv.slice(2)
process.env.ORT_DISABLE_TELEMETRY = "1"
process.env.ORT_RUNNING_UNIT_TESTS = "1"
const { openLocalEmbedder } = await import(join(core, "dist/embeddings/embed.js"))

// Copied from cli-messaging src/embeddings/models.ts as of cli-core 3.22.5.
const MODELS = {
  "e5-small": {
    id: "e5-small",
    dims: 384,
    maxTokens: 512,
    pooling: "mean",
    prefix: { query: "query: ", passage: "passage: " },
    onnx: "onnx/model_quantized.onnx",
    files: [],
  },
  embeddinggemma: {
    id: "embeddinggemma",
    dims: 768,
    maxTokens: 2048,
    pooling: "sentence_embedding",
    batches: true,
    prefix: { query: "task: search result | query: ", passage: "title: none | text: " },
    onnx: "onnx/model_q4.onnx",
    externalData: "onnx/model_q4.onnx_data",
    files: [],
  },
}
const queries = readFileSync(queriesFile, "utf8")
  .split("\n")
  .map((line) => line.trim())
  .filter(Boolean)
const model = MODELS[modelId]
if (!model) throw new Error(`unknown model ${modelId}; choose one of ${Object.keys(MODELS).join(", ")}`)
const db = new DatabaseSync(dbPath, { readOnly: true })
const rows = db
  .prepare(
    "SELECT p.id, p.text FROM posts p JOIN chats c ON c.id = p.chat_id WHERE c.status = 'candidate' ORDER BY p.id",
  )
  .all()
const t0 = performance.now()
const embedder = await openLocalEmbedder(model, modelsDir, { threads: 8 })
const t1 = performance.now()
const vectors = []
const BATCH = 64
for (let i = 0; i < rows.length; i += BATCH) {
  vectors.push(
    ...(await embedder.embed(
      rows.slice(i, i + BATCH).map((r) => r.text),
      "passage",
    )),
  )
  if (i % 512 === 0)
    process.stderr.write(`${modelId} ${i}/${rows.length} ${((performance.now() - t1) / 1000).toFixed(0)}s\n`)
}
const t2 = performance.now()
const q = await embedder.embed(queries, "query")
const t3 = performance.now()
await embedder.close()
const flat = new Float32Array((vectors.length + q.length) * model.dims)
;[...vectors, ...q].forEach((v, i) => {
  flat.set(v, i * model.dims)
})
writeFileSync(join(out, `${modelId}.bin`), Buffer.from(flat.buffer))
writeFileSync(
  join(out, `${modelId}.json`),
  JSON.stringify({
    ids: rows.map((r) => r.id),
    dims: model.dims,
    queries,
    loadS: (t1 - t0) / 1000,
    postsS: (t2 - t1) / 1000,
    posts: rows.length,
    chars: rows.reduce((s, r) => s + r.text.length, 0),
    queriesMs: t3 - t2,
    threads: 8,
  }),
)
process.stdout.write(
  `${modelId} load ${((t1 - t0) / 1000).toFixed(1)} s; posts ${((t2 - t1) / 1000).toFixed(1)} s; ${queries.length} queries ${(t3 - t2).toFixed(0)} ms\n`,
)
