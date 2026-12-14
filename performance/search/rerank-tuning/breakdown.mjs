// Inside the jail (no network), one fresh process per run: where the reranker's time goes in a one-shot call.
//   node breakdown.mjs <threads> <none|save|use|nospin> <scoring: seq|batch<N>|par<N>> [pairs files…]
// save/use: ORT's optimised-model file written, then read with graph optimisation off; nospin: intra-op threads
// block instead of spinning when idle.
// Prints one JSON line: node boot, Core import, meaning engine, native ORT load, tokenizer, session create, the first
// pair, then the 50 pairs of each named pair file, and the scores (to compare variants for equality).
import { readFileSync } from "node:fs"
import { join } from "node:path"

const boot = process.uptime()
const at = () => performance.now()
const [threadsArg, cache, scoring, ...files] = process.argv.slice(2)
const threads = Number(threadsArg)
const CORE = "/opt/wcat/node_modules/@wirecat/cli-core/dist"
const MODEL_DIR = "/opt/models/text/mmarco"
const CACHE = "/out/ort-cache/mmarco-opt.onnx"
const times = { boot_s: boot }
let t = at()
const lap = (name) => {
  const now = at()
  times[name] = (now - t) / 1000
  t = now
}
const { meaningEngine } = await import(`${CORE}/embeddings/engine.js`)
const { onnxRuntime } = await import(`${CORE}/embeddings/onnx-runtime.js`)
const { loadTokenizer } = await import(`${CORE}/embeddings/tokenizer-cache.js`)
const { plainWords } = await import(`${CORE}/services/pictures.js`)
lap("import_s")
const engine = await meaningEngine({})
lap("engine_s")
const runtime = await onnxRuntime(engine, process.env)
lap("ort_load_s")
const tokenizer = loadTokenizer(engine.Tokenizer, MODEL_DIR, engine.folders.tokenizers)
lap("tokenizer_s")
const options = { intraOpNumThreads: threads, interOpNumThreads: 1 }
if (cache === "nospin") options.extra = { "session.intra_op.allow_spinning": "0" }
if (cache === "save") options.optimizedModelFilePath = CACHE
const source = cache === "use" ? CACHE : join(MODEL_DIR, "onnx/model_quint8_avx2.onnx")
if (cache === "use") options.graphOptimizationLevel = "disabled"
const bytes = readFileSync(source)
lap("read_s")
const session = await runtime.ort.InferenceSession.create(bytes, options)
lap("session_s")
const ort = runtime.ort
const one = async (question, passage) => {
  const encoded = tokenizer.encode(question, { text_pair: passage, return_token_type_ids: true })
  const ids = encoded.ids.slice(0, 512)
  const shape = [1, ids.length]
  const feeds = {
    input_ids: new ort.Tensor("int64", BigInt64Array.from(ids, BigInt), shape),
    attention_mask: new ort.Tensor("int64", new BigInt64Array(ids.length).fill(1n), shape),
  }
  if (session.inputNames.includes("token_type_ids"))
    feeds.token_type_ids = new ort.Tensor(
      "int64",
      BigInt64Array.from(encoded.token_type_ids.slice(0, 512), BigInt),
      shape,
    )
  return (await session.run(feeds))[session.outputNames[0]].data[0]
}
const PAD = 1
const batch = async (question, passages) => {
  const rows = passages.map((p) => {
    const e = tokenizer.encode(question, { text_pair: p, return_token_type_ids: true })
    return { ids: e.ids.slice(0, 512), types: (e.token_type_ids ?? []).slice(0, 512) }
  })
  const width = Math.max(...rows.map((r) => r.ids.length))
  const shape = [rows.length, width]
  const ids = new BigInt64Array(rows.length * width).fill(BigInt(PAD))
  const mask = new BigInt64Array(rows.length * width)
  const types = new BigInt64Array(rows.length * width)
  rows.forEach((r, i) => {
    r.ids.forEach((id, j) => {
      ids[i * width + j] = BigInt(id)
      mask[i * width + j] = 1n
      types[i * width + j] = BigInt(r.types[j] ?? 0)
    })
  })
  const feeds = { input_ids: new ort.Tensor("int64", ids, shape), attention_mask: new ort.Tensor("int64", mask, shape) }
  if (session.inputNames.includes("token_type_ids")) feeds.token_type_ids = new ort.Tensor("int64", types, shape)
  const out = (await session.run(feeds))[session.outputNames[0]].data
  return Array.from(out, Number)
}
const first = JSON.parse(readFileSync(`/out/pairs-cur/${files[0] ?? "1.json"}`, "utf8"))
await one(plainWords(first.question), first.passages[0])
lap("first_pair_s")
const per = []
const scores = {}
for (const file of files) {
  const { question, passages } = JSON.parse(readFileSync(`/out/pairs-cur/${file}`, "utf8"))
  const q = plainWords(question)
  const s = at()
  let got
  if (scoring.startsWith("batch")) {
    const size = Number(scoring.slice(5))
    got = []
    for (let from = 0; from < passages.length; from += size)
      got.push(...(await batch(q, passages.slice(from, from + size))))
  } else if (scoring === "seq") {
    got = []
    for (const p of passages) got.push(await one(q, p))
  } else {
    const lanes = Number(scoring.slice(3))
    got = new Array(passages.length)
    let next = 0
    await Promise.all(
      Array.from({ length: lanes }, async () => {
        while (next < passages.length) {
          const i = next++
          got[i] = await one(q, passages[i])
        }
      }),
    )
  }
  per.push({ file, pairs: passages.length, s: (at() - s) / 1000 })
  scores[file] = got.map((x) => +x.toFixed(4))
}
await session.release()
process.stdout.write(`${JSON.stringify({ threads, cache, scoring, native: runtime.native, ...times, per, scores })}\n`)
