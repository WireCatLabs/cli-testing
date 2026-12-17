// Builds a blind judging sheet (old ∪ new top 20 per topic, shuffled, no list marks) and scores the labels afterwards.
// usage: node chats-blind.mjs prepare <report.json> <out dir> <topics.json>
//        node chats-blind.mjs score <report.json> <out dir>   (reads <out dir>/labels.json: { "<topic>": { "<chat>": 0|1|2 } })
// <report.json> comes from chats-eval.mjs. The sheet and the labels name chats: keep them private.
import { readFileSync, writeFileSync } from "node:fs"
import { join } from "node:path"

const [mode, reportPath, out, topicsFile] = process.argv.slice(2)
const report = JSON.parse(readFileSync(reportPath, "utf8"))
let seed = 7
const random = () => {
  seed = (seed * 1103515245 + 12345) % 2 ** 31
  return seed / 2 ** 31
}
if (mode === "prepare") {
  const also = Object.fromEntries(
    JSON.parse(readFileSync(topicsFile, "utf8")).map(({ topic, also }) => [topic, also.join(", ")]),
  )
  const sheet = report.topics.map((t) => {
    const seen = new Map()
    for (const row of [...t.old, ...t.new]) seen.set(row.chat, row)
    const items = [...seen.values()]
      .map((row) => ({ id: row.chat, title: row.title, kind: row.kind, description: row.description }))
      .map((row) => [random(), row])
      .sort(([a], [b]) => a - b)
      .map(([, row]) => row)
    return { topic: t.topic, also: also[t.topic], items }
  })
  writeFileSync(join(out, "judge-sheet.json"), JSON.stringify(sheet, null, 2))
  process.stdout.write(`${sheet.map((t, i) => `topic ${i + 1}: ${t.items.length} chats`).join("\n")}\n`)
} else if (mode === "score") {
  const labels = JSON.parse(readFileSync(join(out, "labels.json"), "utf8"))
  const rows = []
  const totals = { old10: 0, new10: 0, old20: 0, new20: 0, oldBad20: 0, newBad20: 0 }
  for (const t of report.topics) {
    const l = labels[t.topic] ?? {}
    const good = (list, n) => list.slice(0, n).filter((row) => (l[row.chat] ?? 0) >= 1).length
    const bad = (list, n) => list.slice(0, n).filter((row) => (l[row.chat] ?? 0) === 0).length
    const r = {
      topic: t.topic,
      old10: good(t.old, 10),
      new10: good(t.new, 10),
      old20: good(t.old, 20),
      new20: good(t.new, 20),
      oldBad20: bad(t.old, 20),
      newBad20: bad(t.new, 20),
    }
    for (const key of Object.keys(totals)) totals[key] += r[key]
    rows.push(r)
  }
  writeFileSync(join(out, "judge-score.json"), JSON.stringify({ rows, totals }, null, 2))
  process.stdout.write(`${JSON.stringify({ totals }, null, 2)}\n`)
} else {
  throw new Error("mode is prepare or score")
}
