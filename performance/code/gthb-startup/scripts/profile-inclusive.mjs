import { readFileSync } from "node:fs"

const [file, match, topArg] = process.argv.slice(2)
const top = Number(topArg ?? 30)
const profile = JSON.parse(readFileSync(file, "utf8"))
const nodes = new Map(profile.nodes.map((node) => [node.id, node]))
const parent = new Map()
for (const node of profile.nodes) for (const child of node.children ?? []) parent.set(child, node.id)
const self = new Map()
for (let i = 0; i < profile.samples.length; i++) {
  self.set(profile.samples[i], (self.get(profile.samples[i]) ?? 0) + (profile.timeDeltas[i] ?? 0))
}
const label = (node) => {
  const f = node.callFrame
  const url = f.url.split("/").slice(-1)[0]
  return `${f.functionName || "(anon)"} ${url}:${f.lineNumber + 1}:${f.columnNumber + 1}`
}
const incl = new Map()
for (const [id, us] of self) {
  const seen = new Set()
  let cur = id
  while (cur !== undefined) {
    const node = nodes.get(cur)
    if (!match || node.callFrame.url.includes(match)) {
      const key = label(node)
      if (!seen.has(key)) {
        seen.add(key)
        incl.set(key, (incl.get(key) ?? 0) + us)
      }
    }
    cur = parent.get(cur)
  }
}
for (const [key, us] of [...incl].sort((a, b) => b[1] - a[1]).slice(0, top)) {
  process.stdout.write(`${(us / 1000).toFixed(1).padStart(8)} ms  ${key}\n`)
}
