// Embeds the question file (one per line) as queries with EmbeddingGemma, the way a search does, into <out>.f32.
//
//   node embed-queries.ts <cli-core package folder> <models dir> <questions.txt> <out prefix>

import { readFileSync, writeFileSync } from "node:fs"
import { join } from "node:path"
import { pathToFileURL } from "node:url"

const [core, models, questions, out] = process.argv.slice(2)
if (!core || !models || !questions || !out)
  throw new Error("usage: embed-queries.ts <cli-core folder> <models dir> <questions.txt> <out prefix>")
const { textModel } = await import(pathToFileURL(join(core, "dist/bundle/index.js")).href)
const { openLocalEmbedder } = await import(pathToFileURL(join(core, "dist/embeddings/embed.js")).href)
const texts = readFileSync(questions, "utf8")
  .split("\n")
  .map((line) => line.trim())
  .filter(Boolean)
const embedder = await openLocalEmbedder(textModel("embeddinggemma"), models, { threads: 4 })
const vectors: Float32Array[] = await embedder.embed(texts, "query")
await embedder.close()
const flat = new Float32Array(vectors.length * (vectors[0]?.length ?? 0))
for (const [n, vector] of vectors.entries()) flat.set(vector, n * vector.length)
writeFileSync(`${out}.f32`, new Uint8Array(flat.buffer))
process.stdout.write(`${JSON.stringify({ queries: vectors.length, dims: vectors[0]?.length })}\n`)
