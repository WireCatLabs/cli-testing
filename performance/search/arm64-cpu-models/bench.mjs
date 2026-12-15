// One model through cli-core's own embedder, as sync opens it: speed, peak memory, vectors to disk.
//   node bench.mjs <cli-core dist> <models dir> <model id> <sets dir> <out dir> [threads] [chunks limit]
// A chunks limit embeds only the first N chunks: a speed check, its vectors go to *-firstN.f32, apart from score.mjs's.
// The sets are prepare.mjs's (../embedding-speed/quality): chunks.json, queries.json, quality.json.
import { mkdirSync, readFileSync, writeFileSync } from "node:fs"
import { loadavg } from "node:os"
import { join } from "node:path"
import { pathToFileURL } from "node:url"

const [dist, directory, id, sets, out, threadsArg, limitArg] = process.argv.slice(2)
const load = (path) => import(pathToFileURL(join(dist, path)).href)
// A published cli-core bundles models.js into its root; a checkout's build keeps it apart.
const { textModel } = await load("embeddings/models.js").catch(() => load("bundle/index.js"))
const { openLocalEmbedder, defaultThreads } = await load("embeddings/embed.js")
const threads = threadsArg ? Number(threadsArg) : defaultThreads()
const model = textModel(id)
const rssMb = () => Math.round(process.memoryUsage().rss / 2 ** 20)
const peakMb = () => Math.round(process.resourceUsage().maxRSS / 1024)

mkdirSync(out, { recursive: true })
const before = rssMb()
let started = performance.now()
const embedder = await openLocalEmbedder(model, directory, {
  threads,
  engine: { env: process.env, progress: (line) => process.stderr.write(`${line}\n`) },
})
const openSeconds = (performance.now() - started) / 1000

const texts = (name) => JSON.parse(readFileSync(join(sets, `${name}.json`), "utf8")).texts
const quality = texts("quality")
const runs = [
  // The first 200 of quality.json are 60-250 characters, like a message.
  ["short", quality.slice(0, 200), "passage"],
  ["queries", texts("queries"), "query"],
  ["chunks", texts("chunks").slice(0, limitArg ? Number(limitArg) : undefined), "passage"],
]
const result = {
  id,
  threads,
  chunksLimit: limitArg ? Number(limitArg) : null,
  openSeconds: +openSeconds.toFixed(1),
  rssBeforeMb: before,
  sets: {},
}
for (const [name, list, kind] of runs) {
  const loadStart = loadavg()[0]
  started = performance.now()
  const vectors = []
  // Slices of 128, as sync hands them over.
  for (let at = 0; at < list.length; at += 128) {
    vectors.push(...(await embedder.embed(list.slice(at, at + 128), kind)))
    const elapsed = Math.round((performance.now() - started) / 1000)
    process.stderr.write(`${id} ${name}: ${vectors.length}/${list.length} in ${elapsed}s, rss ${rssMb()} MB\n`)
  }
  const seconds = (performance.now() - started) / 1000
  const dims = vectors[0].length
  const flat = new Float32Array(vectors.length * dims)
  for (const [row, vector] of vectors.entries()) flat.set(vector, row * dims)
  const suffix = limitArg ? `-first${limitArg}` : ""
  writeFileSync(join(out, `${name}-${id}${suffix}.f32`), Buffer.from(flat.buffer))
  result.dims = dims
  result.sets[name] = {
    texts: list.length,
    seconds: Math.round(seconds),
    perSecond: +(list.length / seconds).toFixed(2),
    load: `${loadStart.toFixed(1)} → ${loadavg()[0].toFixed(1)}`,
    rssMb: rssMb(),
  }
  process.stderr.write(`${id} ${name}: ${JSON.stringify(result.sets[name])}\n`)
}
result.peakRssMb = peakMb()
await embedder.close()
writeFileSync(join(out, `result-${id}.json`), `${JSON.stringify(result, null, 2)}\n`)
process.stdout.write(`${JSON.stringify(result)}\n`)
