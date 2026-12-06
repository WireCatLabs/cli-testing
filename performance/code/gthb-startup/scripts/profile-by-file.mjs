import { readFileSync } from "node:fs"

const [file, topArg] = process.argv.slice(2)
const top = Number(topArg ?? 25)
const profile = JSON.parse(readFileSync(file, "utf8"))
const nodes = new Map(profile.nodes.map((node) => [node.id, node]))
const self = new Map()
const dt = profile.timeDeltas
for (let i = 0; i < profile.samples.length; i++) {
  self.set(profile.samples[i], (self.get(profile.samples[i]) ?? 0) + (dt[i] ?? 0))
}
const total = (profile.endTime - profile.startTime) / 1000
const short = (url) =>
  url
    .replace(/^file:\/\//, "")
    .replace(/.*node_modules\/(\.pnpm\/[^/]+\/node_modules\/)?/, "")
    .replace(/.*\/dist\//, "dist/")
const byFile = new Map()
const byFn = new Map()
for (const [id, us] of self) {
  const node = nodes.get(id)
  const frame = node.callFrame
  const key = frame.url ? short(frame.url) : `(${frame.functionName || "native"})`
  byFile.set(key, (byFile.get(key) ?? 0) + us)
  const fn = `${frame.functionName || "(anon)"} ${key}:${frame.lineNumber + 1}`
  byFn.set(fn, (byFn.get(fn) ?? 0) + us)
}
// Inclusive time per package: a sample counts for every package on its stack once.
const parent = new Map()
for (const node of profile.nodes) for (const child of node.children ?? []) parent.set(child, node.id)
const pkgOf = (url) => {
  const m = url.match(/node_modules\/(?:\.pnpm\/[^/]+\/node_modules\/)?((?:@[^/]+\/)?[^/]+)/)
  if (m) return m[1]
  if (url.includes("/dist/bundle/")) return `bundle:${url.split("/dist/bundle/")[1]}`
  if (url.startsWith("node:")) return "node:internal"
  return url ? "other" : ""
}
const inclusive = new Map()
for (const [id, us] of self) {
  const seen = new Set()
  let cur = id
  while (cur !== undefined) {
    const p = pkgOf(nodes.get(cur).callFrame.url)
    if (p && !seen.has(p)) {
      seen.add(p)
      inclusive.set(p, (inclusive.get(p) ?? 0) + us)
    }
    cur = parent.get(cur)
  }
}
const line = (text) => process.stdout.write(`${text}\n`)
const print = (title, map, n) => {
  line(`\n## ${title}`)
  for (const [key, us] of [...map].sort((a, b) => b[1] - a[1]).slice(0, n)) {
    line(`${(us / 1000).toFixed(1).padStart(8)} ms  ${key}`)
  }
}
line(`profile ${total.toFixed(0)} ms`)
print("self by file", byFile, top)
print("inclusive by package", inclusive, top)
print("self by function", byFn, top)
