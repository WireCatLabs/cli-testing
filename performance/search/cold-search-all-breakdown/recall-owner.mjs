// Recall of a 1-bit (sign) prefilter against today's int8 scan, on the owner's message vectors, read-only.
// Queries: real query vectors captured from `wcat search all` runs (qv/*.qvec). Prints totals only.
// usage: VEC0=<path to vec0.so> node recall-owner.mjs <qvec-dir> <account> [maxQueries]
// <qvec-dir>: the *.qvec files hook.mjs writes with PROF_QVEC=1 (private: they are the owner's query vectors).
import { readdirSync, readFileSync } from "node:fs"
import { DatabaseSync } from "node:sqlite"

const [dir, accountArg, maxArg] = process.argv.slice(2)
const ACCOUNT = Number(accountArg)
const MODEL = "local:embeddinggemma:768"
const D = 768
const W = D / 32
// The vec0.so that the installed wcat loads (@wirecat/cli-core-sqlite-<platform>).
const VEC0 = process.env.VEC0
const db = new DatabaseSync(`${process.env.HOME}/.local/share/WireCat/wirecat.db`, {
  readOnly: true,
  allowExtension: true,
})
db.loadExtension(VEC0)
db.exec("PRAGMA query_only=ON")

const seen = new Set()
const queries = []
for (const file of readdirSync(dir)
  .filter((f) => f.endsWith(".qvec"))
  .sort())
  for (const line of readFileSync(`${dir}/${file}`, "utf8").trim().split("\n")) {
    const r = JSON.parse(line)
    if (r.kind !== "message" || r.account !== ACCOUNT || r.filtered || seen.has(r.v)) continue
    seen.add(r.v)
    const b = Buffer.from(r.v, "base64")
    queries.push(new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength)))
  }
queries.splice(Number(maxArg ?? 1000))
console.log(`queries: ${queries.length}`)

// The partition: every valid slot's rowid, int8 vector and sign bits.
let t = performance.now()
const chunks = db
  .prepare(
    "SELECT c.chunk_id AS id, c.size, c.validity, c.rowids, v.vectors FROM vector_index_int8_2_chunks c " +
      "JOIN vector_index_int8_2_vector_chunks00 v ON v.rowid = c.chunk_id WHERE c.partition00 = 'message' AND c.partition01 = ?",
  )
  .all(ACCOUNT)
const rowids = []
const int8s = []
let bits = []
for (const c of chunks) {
  const ids = new BigInt64Array(c.rowids.buffer.slice(c.rowids.byteOffset, c.rowids.byteOffset + c.rowids.byteLength))
  const vec = new Int8Array(c.vectors.buffer, c.vectors.byteOffset, c.vectors.byteLength)
  for (let i = 0; i < c.size; i++) {
    if (!(c.validity[i >> 3] & (1 << (i & 7)))) continue
    rowids.push(Number(ids[i]))
    const v = vec.subarray(i * D, (i + 1) * D)
    int8s.push(v)
    const code = new Uint32Array(W)
    for (let d = 0; d < D; d++) if (v[d] > 0) code[d >> 5] |= 1 << (d & 31)
    bits.push(code)
  }
}
const n = rowids.length
const codes = new Uint32Array(n * W)
for (const [i, code] of bits.entries()) codes.set(code, i * W)
bits = null
console.log(`partition: ${n} vectors, ${chunks.length} chunks, read in ${(performance.now() - t).toFixed(0)} ms`)
console.log(`bytes: int8 ${((n * D) / 1e6).toFixed(0)} MB, 1-bit ${((n * D) / 8 / 1e6).toFixed(0)} MB`)

// Full vectors by hash, for the exact ranking and the rescoring.
t = performance.now()
const hashOf = db.prepare("SELECT value00 AS hash FROM vector_index_int8_2_auxiliary WHERE rowid = ?")
const floatOf = db.prepare("SELECT vector FROM embeddings WHERE model = ? AND content_hash = ?")
const floats = new Array(n)
for (let i = 0; i < n; i++) {
  const hash = hashOf.get(rowids[i])?.hash
  const row = hash === undefined ? undefined : floatOf.get(MODEL, hash)
  if (!row) continue
  const f = new Float32Array(
    row.vector.buffer.slice(row.vector.byteOffset, row.vector.byteOffset + row.vector.byteLength),
  )
  let s = 0
  for (let d = 0; d < D; d++) s += f[d] * f[d]
  s = Math.sqrt(s) || 1
  for (let d = 0; d < D; d++) f[d] /= s
  floats[i] = f
}
console.log(`full vectors: ${floats.filter(Boolean).length} of ${n} in ${(performance.now() - t).toFixed(0)} ms`)

const POP = new Uint8Array(65536)
for (let i = 1; i < 65536; i++) POP[i] = POP[i >> 1] + (i & 1)
const popcount = (x) => POP[x & 0xffff] + POP[x >>> 16]
const topBy = (score, idx, k) => idx.sort((a, b) => score[b] - score[a]).slice(0, k)
const floatScore = (q, cand) => {
  const s = new Float64Array(n)
  for (const i of cand) {
    const f = floats[i]
    if (!f) {
      s[i] = -9
      continue
    }
    let dot = 0
    for (let d = 0; d < D; d++) dot += q[d] * f[d]
    s[i] = dot
  }
  return s
}
const index = new Map(rowids.map((r, i) => [r, i]))
const knn = db.prepare(
  "SELECT rowid AS id, distance FROM vector_index_int8_2 WHERE embedding MATCH vec_quantize_int8(?, 'unit') AND k = ? AND kind = 'message' AND account = ?",
)
const NS = [400, 800, 1600, 3200, 6400]
const sum = Object.fromEntries(NS.map((N) => [N, { cov200: 0, cov400: 0, r10exact: 0, r10int8: 0 }]))
let int8r10 = 0
let int8ms = 0
let binms = 0
const all = Array.from({ length: n }, (_, i) => i)
for (const raw of queries) {
  let s = 0
  for (let d = 0; d < D; d++) s += raw[d] * raw[d]
  s = Math.sqrt(s) || 1
  const q = raw.map((x) => x / s)
  // today's path: int8 top-400 from vec0, rescored by the full vectors
  let t0 = performance.now()
  const int8top = knn.all(q, 400, ACCOUNT).map(({ id }) => index.get(Number(id)))
  int8ms += performance.now() - t0
  const int8final = topBy(floatScore(q, int8top), [...int8top], 10)
  // exact: every full vector
  const exact = new Set(topBy(floatScore(q, all), [...all], 10))
  int8r10 += int8final.filter((i) => exact.has(i)).length / 10
  // 1-bit: hamming over the sign bits
  t0 = performance.now()
  const qc = new Uint32Array(W)
  for (let d = 0; d < D; d++) if (q[d] > 0) qc[d >> 5] |= 1 << (d & 31)
  const ham = new Float64Array(n)
  for (let i = 0; i < n; i++) {
    let h = 0
    for (let w = 0; w < W; w++) h += popcount(codes[i * W + w] ^ qc[w])
    ham[i] = -h
  }
  const order = [...all].sort((a, b) => ham[b] - ham[a])
  binms += performance.now() - t0
  const int8set = new Set(int8final)
  for (const N of NS) {
    const cand = order.slice(0, N)
    const inCand = new Set(cand)
    sum[N].cov200 += int8top.slice(0, 200).filter((i) => inCand.has(i)).length / 200
    sum[N].cov400 += int8top.filter((i) => inCand.has(i)).length / 400
    const final = topBy(floatScore(q, cand), [...cand], 10)
    sum[N].r10exact += final.filter((i) => exact.has(i)).length / 10
    sum[N].r10int8 += final.filter((i) => int8set.has(i)).length / 10
  }
}
const Q = queries.length
console.log(
  `int8 top-400 + full rescoring: recall@10 vs exact ${(int8r10 / Q).toFixed(3)}; vec0 knn warm ${(int8ms / Q).toFixed(0)} ms/query; JS hamming+sort ${(binms / Q).toFixed(0)} ms/query`,
)
console.log("N\tint8 top-200 in N\tint8 top-400 in N\trecall@10 vs exact\tsame top-10 as int8 path")
for (const N of NS) {
  const r = sum[N]
  console.log(
    `${N}\t${(r.cov200 / Q).toFixed(3)}\t\t\t${(r.cov400 / Q).toFixed(3)}\t\t\t${(r.r10exact / Q).toFixed(3)}\t\t\t${(r.r10int8 / Q).toFixed(3)}`,
  )
}
