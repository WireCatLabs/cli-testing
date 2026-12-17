// Top functions of a .cpuprofile by self time, or of a .heapprofile by self bytes.
// usage: node top.mjs <file> [n=25]
import { readFileSync } from "node:fs"

const [file, nArg = "25"] = process.argv.slice(2)
const profile = JSON.parse(readFileSync(file, "utf8"))
const n = Number(nArg)
const key = ({ functionName, url, lineNumber }) =>
  `${functionName || "(anon)"} ${url.replace(/^.*\/(dist|node_modules)\//, "$1/")}:${lineNumber + 1}`
const totals = new Map()
if (file.endsWith(".cpuprofile")) {
  const hits = new Map()
  for (const id of profile.samples) hits.set(id, (hits.get(id) ?? 0) + 1)
  for (const node of profile.nodes) {
    const k = key(node.callFrame)
    totals.set(k, (totals.get(k) ?? 0) + (hits.get(node.id) ?? 0))
  }
  const all = profile.samples.length
  for (const [k, v] of [...totals].sort((a, b) => b[1] - a[1]).slice(0, n))
    process.stdout.write(`${((100 * v) / all).toFixed(1)}%  ${k}\n`)
} else {
  const walk = (node) => {
    const k = key(node.callFrame)
    totals.set(k, (totals.get(k) ?? 0) + node.selfSize)
    for (const child of node.children) walk(child)
  }
  walk(profile.head)
  for (const [k, v] of [...totals].sort((a, b) => b[1] - a[1]).slice(0, n))
    process.stdout.write(`${(v / 1048576).toFixed(1)} MB  ${k}\n`)
}
