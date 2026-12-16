// The same 1-bit prefilter study on synthetic clustered 768-d unit vectors at the owner's scale (530,000).
// int8 is emulated as sqlite-vec's 'unit' scale (x * 127, clipped); queries are noisy cluster centres.
// usage: node synth.mjs [n] [queries]
const n = Number(process.argv[2] ?? 530_000)
const Q = Number(process.argv[3] ?? 40)
const D = 768
const W = D / 32
const CLUSTERS = 3000
let seed = 7
const rand = () => {
  seed = (seed * 1664525 + 1013904223) >>> 0
  return seed / 2 ** 32
}
const gauss = () => Math.sqrt(-2 * Math.log(rand() + 1e-12)) * Math.cos(2 * Math.PI * rand())
const unit = (v) => {
  let s = 0
  for (let d = 0; d < D; d++) s += v[d] * v[d]
  s = Math.sqrt(s)
  for (let d = 0; d < D; d++) v[d] /= s
  return v
}
// Text embeddings share a common direction and are anisotropic: a mean offset plus per-dimension scales.
const mean = unit(Float32Array.from({ length: D }, gauss))
const scale = Float32Array.from({ length: D }, () => 0.3 + rand() * 1.7)
const centres = Array.from({ length: CLUSTERS }, () => {
  const c = Float32Array.from({ length: D }, (_, d) => gauss() * scale[d])
  unit(c)
  for (let d = 0; d < D; d++) c[d] = c[d] + 1.2 * mean[d]
  return unit(c)
})
const floats = new Float32Array(n * D)
const int8 = new Int8Array(n * D)
const codes = new Uint32Array(n * W)
for (let i = 0; i < n; i++) {
  const c = centres[Math.floor(rand() * CLUSTERS)]
  const v = floats.subarray(i * D, (i + 1) * D)
  const spread = 0.6 + rand() * 0.8
  for (let d = 0; d < D; d++) v[d] = c[d] + (spread * gauss() * scale[d]) / Math.sqrt(D)
  unit(v)
  for (let d = 0; d < D; d++) {
    int8[i * D + d] = Math.max(-128, Math.min(127, Math.round(v[d] * 127)))
    if (v[d] > 0) codes[i * W + (d >> 5)] |= 1 << (d & 31)
  }
}
const POP = new Uint8Array(65536)
for (let i = 1; i < 65536; i++) POP[i] = POP[i >> 1] + (i & 1)
const all = Array.from({ length: n }, (_, i) => i)
const top = (score, idx, k) => [...idx].sort((a, b) => score[b] - score[a]).slice(0, k)
const NS = [400, 800, 1600, 3200, 6400]
const sum = Object.fromEntries(NS.map((N) => [N, { cov200: 0, cov400: 0, r10: 0 }]))
let int8r10 = 0
for (let k = 0; k < Q; k++) {
  const c = centres[Math.floor(rand() * CLUSTERS)]
  const q = unit(Float32Array.from({ length: D }, (_, d) => c[d] + (0.9 * gauss() * scale[d]) / Math.sqrt(D)))
  const qi = Int8Array.from(q, (x) => Math.max(-128, Math.min(127, Math.round(x * 127))))
  const qc = new Uint32Array(W)
  for (let d = 0; d < D; d++) if (q[d] > 0) qc[d >> 5] |= 1 << (d & 31)
  const f = new Float64Array(n)
  const i8 = new Float64Array(n)
  const ham = new Float64Array(n)
  for (let i = 0; i < n; i++) {
    let a = 0
    let b = 0
    let nn = 0
    for (let d = 0; d < D; d++) {
      a += q[d] * floats[i * D + d]
      const x = int8[i * D + d]
      b += qi[d] * x
      nn += x * x
    }
    f[i] = a
    i8[i] = b / Math.sqrt(nn || 1)
    let h = 0
    for (let w = 0; w < W; w++) {
      const x = codes[i * W + w] ^ qc[w]
      h += POP[x & 0xffff] + POP[x >>> 16]
    }
    ham[i] = -h
  }
  const exact = new Set(top(f, all, 10))
  const int8top = top(i8, all, 400)
  int8r10 += top(f, int8top, 10).filter((i) => exact.has(i)).length / 10
  const order = top(ham, all, NS.at(-1))
  for (const N of NS) {
    const cand = order.slice(0, N)
    const inCand = new Set(cand)
    sum[N].cov200 += int8top.slice(0, 200).filter((i) => inCand.has(i)).length / 200
    sum[N].cov400 += int8top.filter((i) => inCand.has(i)).length / 400
    sum[N].r10 += top(f, cand, 10).filter((i) => exact.has(i)).length / 10
  }
}
console.log(`synthetic: ${n} vectors, ${CLUSTERS} clusters, ${Q} queries`)
console.log(`int8 top-400 + full rescoring: recall@10 vs exact ${(int8r10 / Q).toFixed(3)}`)
console.log("N\tint8 top-200 in N\tint8 top-400 in N\trecall@10 vs exact")
for (const N of NS)
  console.log(
    `${N}\t${(sum[N].cov200 / Q).toFixed(3)}\t\t\t${(sum[N].cov400 / Q).toFixed(3)}\t\t\t${(sum[N].r10 / Q).toFixed(3)}`,
  )
