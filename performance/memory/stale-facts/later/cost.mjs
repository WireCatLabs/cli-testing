// The rule alone against the simple check's SQLite file: SQL statements and milliseconds per search, 20 runs.
import { readFileSync } from "node:fs"
import { DatabaseSync } from "node:sqlite"

const BUILD = "/home/leemour/Projects/AI/cli-core-wt-search-later/dist"
const DB = "/home/leemour/.cache/agent-tmp/search-later/store/home/.local/share/WireCat/wirecat.db"
const RUNS = "/home/leemour/.cache/agent-tmp/search-later/runs"
const REPEAT = 20

const { withLater } = await import(`${BUILD}/services/search-later.js`)
const { laterIndexOver } = await import(`${BUILD}/store/sqlite/later.js`)

const raw = new DatabaseSync(DB, { readOnly: true })
let statements = 0
const database = {
  exec: (sql) => raw.exec(sql),
  close: () => raw.close(),
  prepare: (sql) => {
    const statement = raw.prepare(sql)
    const counted =
      (call) =>
      (...values) => {
        statements += 1
        return statement[call](...values)
      }
    return { run: counted("run"), get: counted("get"), all: counted("all") }
  },
}
const index = laterIndexOver(database)

for (let n = 1; n <= 5; n++) {
  const lines = readFileSync(`${RUNS}/q${n}-plain.json`, "utf8").trim().split("\n")
  const items = JSON.parse(lines.at(-1)).items
  const times = []
  let counted = 0
  for (let run = 0; run < REPEAT; run++) {
    statements = 0
    const started = performance.now()
    await withLater(index, items, Date.now())
    times.push(performance.now() - started)
    counted = statements
  }
  const sorted = [...times].sort((a, b) => a - b)
  const ms = (value) => `${value.toFixed(1)} ms`
  process.stdout.write(
    `q${n}: ${counted} statements, first ${ms(times[0])}, median ${ms(sorted[REPEAT / 2])}, max ${ms(sorted.at(-1))}\n`,
  )
}
