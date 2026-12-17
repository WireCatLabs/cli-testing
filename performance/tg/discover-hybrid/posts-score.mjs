// Joins blind labels to the rankings: P@10 (>=1 and =2) and nDCG@10, the ideal taken from the query's whole labelled pool.
// usage: node posts-score.mjs <work dir> [labels file, default labels.txt]
// The labels file has one "<pool id> <0|1|2>" a line. table.md has per-query rows and top5.md post texts and links:
// keep both private, publish only the means.
import { createHash } from "node:crypto"
import { readFileSync, writeFileSync } from "node:fs"
import { join } from "node:path"
import { DatabaseSync } from "node:sqlite"

const work = process.argv[2]
const db = new DatabaseSync(join(work, "discovery.db"), { readOnly: true })
const posts = new Map(
  db
    .prepare("SELECT p.id, p.post_id, p.text, c.username FROM posts p JOIN chats c ON c.id = p.chat_id")
    .all()
    .map((p) => [p.id, p]),
)
const textKey = (t) => t.toLowerCase().replace(/\s+/g, " ").trim().slice(0, 200)
const pid = (id) =>
  createHash("sha1")
    .update(`salt-7f3${textKey(posts.get(id).text)}`)
    .digest("hex")
    .slice(0, 8)
const labels = new Map(
  readFileSync(join(work, process.argv[3] ?? "labels.txt"), "utf8")
    .trim()
    .split("\n")
    .map((l) => l.split(" "))
    .map(([k, v]) => [k, Number(v)]),
)
const rankings = JSON.parse(readFileSync(join(work, "rankings.json"), "utf8"))
const METHODS = ["words", "e5", "gemma", "hybrid-e5", "hybrid-gemma"]
const missing = new Set()
const gain = (id) => {
  const g = labels.get(pid(id))
  if (g === undefined) missing.add(pid(id))
  return g ?? 0
}
const dcg = (gs) => gs.reduce((s, g, i) => s + (2 ** g - 1) / Math.log2(i + 2), 0)
const rows = []
const n = rankings.length
const totals = Object.fromEntries(METHODS.map((m) => [m, { p1: 0, p2: 0, ndcg: 0 }]))
let md = ""
for (const [q, r] of rankings.entries()) {
  const pool = [...new Set(Object.values(r.lists).flat().map(pid))].map((k) => labels.get(k) ?? 0).sort((a, b) => b - a)
  const ideal = dcg(pool.slice(0, 10))
  const row = { q: q + 1, query: r.query, wordsFound: r.wordsFound }
  for (const m of METHODS) {
    const gs = r.lists[m].slice(0, 10).map(gain)
    const p1 = gs.filter((g) => g >= 1).length / 10
    const p2 = gs.filter((g) => g === 2).length / 10
    const ndcg = ideal ? dcg(gs) / ideal : 0
    row[m] = { p1, p2, ndcg, n: gs.length }
    totals[m].p1 += p1 / n
    totals[m].p2 += p2 / n
    totals[m].ndcg += ndcg / n
  }
  rows.push(row)
  md += `\n### ${q + 1}. "${r.query}" (words found ${r.wordsFound})\n\n`
  for (const m of METHODS) {
    md += `**${m}**\n\n`
    for (const id of r.lists[m].slice(0, 5)) {
      const p = posts.get(id)
      const snippet = p.text.replace(/\s+/g, " ").slice(0, 90).replace(/\|/g, "/")
      md += `- [${gain(id)}] [t.me/${p.username}/${p.post_id}](https://t.me/${p.username}/${p.post_id}) ${snippet}\n`
    }
    md += "\n"
  }
}
const f = (x) => x.toFixed(2)
const METRICS = [
  ["p2", "P@10 (=2)"],
  ["p1", "P@10 (≥1)"],
  ["ndcg", "nDCG@10"],
]
let table = `| # | query | metric | ${METHODS.join(" | ")} |\n|---|---|---|${METHODS.map(() => "---").join("|")}|\n`
for (const r of rows)
  for (const [k, name] of METRICS)
    table += `| ${r.q} | ${k === "p2" ? r.query + (r.wordsFound < 10 ? ` (words found ${r.wordsFound})` : "") : ""} | ${name} | ${METHODS.map((m) => f(r[m][k])).join(" | ")} |\n`
for (const [k, name] of METRICS)
  table += `| **mean** | | **${name}** | ${METHODS.map((m) => `**${f(totals[m][k])}**`).join(" | ")} |\n`
writeFileSync(join(work, "table.md"), table)
writeFileSync(join(work, "top5.md"), md)
process.stdout.write(`${table}\nunlabelled: ${[...missing].join(" ")}\n`)
