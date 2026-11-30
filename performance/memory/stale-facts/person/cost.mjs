// IDEA-4's cost: searchAll with and without the person step, in one process with the model kept warm.
// SQL statements are counted at node:sqlite; milliseconds are the median of RUNS calls each, taken in turns.
// DIST is a cli-core dist/ (3.8.0 or 3.8.1 built from its tag). Next to its services/search-all.js it needs a copy
// with one line changed, services/search-all-noboost.js:
//   personHits = await inPersonChats();   ->   personHits = [];
// DIST=<dist> RUNS=20 node cost.mjs [question …]   (the throwaway HOME's XDG paths set, as run.py's env())
// SQL=1 also prints, per question, the statements only the run with the person step made.
import { StatementSync } from "node:sqlite"

const DIST = process.env.DIST
const DB = "/home/leemour/.cache/agent-tmp/person-perf/home/.local/share/WireCat/wirecat.db"
const RUNS = Number(process.env.RUNS ?? 10)
const QUESTIONS =
  process.argv.length > 2
    ? process.argv.slice(2)
    : [
        "where am I going with Mingxuan over the National Day holiday?",
        "when is the coffee cupping at Boss Shen's shop?",
        "what day is the cuping at Shen Xinyi's cafe",
        "what day is xinran comming home",
        "when is the sunrise shoot with Jianing?",
        "when is the trail race with Yunfei?",
        "where is the anniversary dinner?",
        "where is my parking space?",
      ]
let statements = 0
let log = null
for (const call of ["all", "get", "run", "iterate"]) {
  const original = StatementSync.prototype[call]
  StatementSync.prototype[call] = function counted(...values) {
    statements += 1
    if (log) log.push(this.sourceSQL.replace(/\s+/g, " ").slice(0, 160))
    return original.apply(this, values)
  }
}
const { openStore } = await import(`${DIST}/store/store.js`)
const { meaningLane } = await import(`${DIST}/services/messages-meaning.js`)
const { warmEmbedders } = await import(`${DIST}/embeddings/embed.js`)
const builds = {
  with: (await import(`${DIST}/services/search-all.js`)).searchAll,
  without: (await import(`${DIST}/services/search-all-noboost.js`)).searchAll,
}
const store = await openStore({ path: DB })
const account = { provider: "telegram", account: "1001" }
const embedders = warmEmbedders()
const app = { command: "wcat", name: "wcat", envPrefix: "WCAT" }
const meaning = meaningLane({ env: process.env, messenger: { app }, store: async () => store, embedders })
const once = async (search, text, keep) => {
  statements = 0
  log = keep ? [] : null
  const started = performance.now()
  const found = await search(store, account, { text, limit: 10 }, { app }, undefined, meaning)
  const ms = performance.now() - started
  const sqls = log
  log = null
  return { ms, statements, refs: found.items.map((i) => i.ref), sqls }
}
const median = (values) => [...values].sort((a, b) => a - b)[Math.floor(values.length / 2)]
for (const text of QUESTIONS) {
  const w = await once(builds.with, text, !!process.env.SQL)
  const wo = await once(builds.without, text, !!process.env.SQL)
  if (process.env.SQL) {
    const count = (list) => list.reduce((m, s) => m.set(s, (m.get(s) ?? 0) + 1), new Map())
    const a = count(w.sqls),
      b = count(wo.sqls)
    const diff = [...a]
      .map(([s, n]) => [n - (b.get(s) ?? 0), s])
      .filter(([n]) => n > 0)
      .sort((x, y) => y[0] - x[0])
    process.stderr.write(`--- ${text}\n`)
    for (const [n, s] of diff.slice(0, 25)) process.stderr.write(`${n} ${s}\n`)
  }
  const runs = { with: [], without: [] }
  for (let n = 0; n < RUNS; n++) for (const name of ["without", "with"]) runs[name].push(await once(builds[name], text))
  const ms = (name) => median(runs[name].map(({ ms }) => ms))
  const sql = (name) => runs[name][0].statements
  process.stdout.write(
    `${JSON.stringify({
      text,
      ms_without: Math.round(ms("without")),
      ms_with: Math.round(ms("with")),
      added_ms: Math.round(ms("with") - ms("without")),
      statements_without: sql("without"),
      statements_with: sql("with"),
      added_statements: sql("with") - sql("without"),
      top: runs.with[0].refs.join(","),
    })}\n`,
  )
}
await embedders.close?.()
await store.close()
