// EmbeddingGemma passage throughput through cli-core's own loader, one variant per run.
//   node embed-speed.mjs <cli-core dist> <set.json> <out dir> threads=8 sessions=1 batch=1 spin=1 label=x
// batch=1 is cli-core's path today: one text a session.run. sessions>1 split the texts between sessions run at once.
import { readFileSync, writeFileSync } from "node:fs"
import { loadavg } from "node:os"
import { join } from "node:path"
import { pathToFileURL } from "node:url"

const [dist, setPath, outDir, ...rest] = process.argv.slice(2)
const opts = Object.fromEntries(rest.map((arg) => arg.split("=")))
const threads = Number(opts.threads ?? 8)
const sessions = Number(opts.sessions ?? 1)
const batch = Number(opts.batch ?? 1)
const spin = opts.spin ?? "1"
const label = opts.label ?? `t${threads}-s${sessions}-b${batch}-spin${spin}`

const load = (path) => import(pathToFileURL(join(dist, path)).href)
const { textModel } = await load("embeddings/models.js")
const { textModelsDirectory, truncated, unit } = await load("embeddings/embed.js")
const { meaningEngine } = await load("embeddings/engine.js")
const { onnxRuntime } = await load("embeddings/onnx-runtime.js")
const { loadTokenizer } = await load("embeddings/tokenizer-cache.js")

const model = textModel("embeddinggemma")
const directory = join(textModelsDirectory(), model.id)
const engine = await meaningEngine({})
const runtime = await onnxRuntime(engine)
if (!runtime.native) throw new Error("native runtime did not load")
const { ort } = runtime
const tokenizer = loadTokenizer(engine.Tokenizer, directory, engine.folders.tokenizers)

const open = () =>
  ort.InferenceSession.create(readFileSync(join(directory, model.onnx)), {
    externalData: [{ path: "model_q4.onnx_data", data: readFileSync(join(directory, model.externalData)) }],
    intraOpNumThreads: threads,
    interOpNumThreads: 1,
    extra: { session: { "intra_op.allow_spinning": spin } },
  })

const texts = JSON.parse(readFileSync(setPath, "utf8")).texts
const ids = texts.map((text) => truncated(tokenizer.encode(`${model.prefix.passage}${text}`).ids, model.maxTokens))

let runs = 0
const runBatch = async (session, group) => {
  runs++
  const width = Math.max(...group.map((one) => one.length))
  const input = new BigInt64Array(group.length * width)
  const mask = new BigInt64Array(group.length * width)
  group.forEach((one, row) => {
    one.forEach((id, col) => {
      input[row * width + col] = BigInt(id)
      mask[row * width + col] = 1n
    })
  })
  const shape = [group.length, width]
  const output = await session.run({
    input_ids: new ort.Tensor("int64", input, shape),
    attention_mask: new ort.Tensor("int64", mask, shape),
  })
  const data = output.sentence_embedding.data
  const dims = data.length / group.length
  return group.map((_, row) => unit(Float32Array.from(data.subarray(row * dims, (row + 1) * dims))))
}

const work = async (session, indices) => {
  const out = new Map()
  // pool: texts reach embed() in groups of this many, in store order, and are sorted only inside a group.
  const pool = Number(opts.pool ?? indices.length)
  const byLength = (a, b) => ids[a].length - ids[b].length
  const groups = Array.from({ length: Math.ceil(indices.length / pool) }, (_, g) =>
    indices.slice(g * pool, (g + 1) * pool),
  )
  const parts = []
  for (const group of groups) {
    const order = batch > 1 ? group.sort(byLength) : group
    for (let at = 0; at < order.length; ) {
      let end = Math.min(at + batch, order.length)
      // exact: a batch holds texts of one token count only, so nothing is padded.
      if (opts.bucket === "exact") {
        let same = at + 1
        while (same < end && ids[order[same]].length === ids[order[at]].length) same++
        end = same
      }
      parts.push(order.slice(at, end))
      at = end
    }
  }
  for (const part of parts) {
    const vectors = await runBatch(
      session,
      part.map((index) => ids[index]),
    )
    part.forEach((index, row) => {
      out.set(index, vectors[row])
    })
  }
  return out
}

const opened = await Promise.all(Array.from({ length: sessions }, open))
await work(opened[0], [0, 1, 2])
const all = texts.map((_, index) => index)
const shares = opened.map((_, s) => all.filter((index) => index % sessions === s))
const before = loadavg()
runs = 0
const started = performance.now()
const results = await Promise.all(opened.map((session, s) => work(session, shares[s])))
const seconds = (performance.now() - started) / 1000
const after = loadavg()
const vectors = all.map((index) => results.find((map) => map.has(index)).get(index))
const flat = new Float32Array(vectors.length * vectors[0].length)
vectors.forEach((vector, row) => {
  flat.set(vector, row * vector.length)
})
const set = setPath.split("/").at(-1).replace(".json", "")
writeFileSync(join(outDir, `${set}-${label}.f32`), Buffer.from(flat.buffer))
const tokens = ids.reduce((sum, one) => sum + one.length, 0)
const line = {
  set,
  label,
  threads,
  sessions,
  batch,
  spin,
  texts: texts.length,
  meanTokens: Math.round(tokens / texts.length),
  textsPerRun: Number((texts.length / runs).toFixed(2)),
  seconds: Number(seconds.toFixed(1)),
  perSecond: Number((texts.length / seconds).toFixed(2)),
  load1Before: Number(before[0].toFixed(1)),
  load1After: Number(after[0].toFixed(1)),
  at: new Date().toISOString(),
}
writeFileSync(join(outDir, "results.jsonl"), `${JSON.stringify(line)}\n`, { flag: "a" })
process.stdout.write(`${JSON.stringify(line)}\n`)
await Promise.all(opened.map((session) => session.release()))
