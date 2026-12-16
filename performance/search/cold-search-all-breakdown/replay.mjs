// Run one captured statement (or an edited copy) read-only and print its time, rows and the disk bytes read.
// usage: node replay.mjs <file.full> <index> [params-json] [sql-file]
import { readFileSync } from "node:fs"
import { DatabaseSync } from "node:sqlite"

const [file, index, override, sqlFile] = process.argv.slice(2)
const r = readFileSync(file, "utf8")
  .trim()
  .split("\n")
  .map((l) => JSON.parse(l))[Number(index)]
const sql = sqlFile ? readFileSync(sqlFile, "utf8") : r.sql
const params = (override ? JSON.parse(override) : r.params).map((v) =>
  typeof v === "string" && /^blob\d+$/.test(v) ? new Uint8Array(Number(v.slice(4))) : v,
)
const io = () => Number(readFileSync("/proc/self/io", "utf8").match(/^read_bytes: (\d+)/m)[1])
const db = new DatabaseSync(`${process.env.HOME}/.local/share/WireCat/wirecat.db`, { readOnly: true })
db.exec("PRAGMA query_only=ON")
db.function("wc_time_limit", { varargs: true }, () => 1)
const a = io()
const t = performance.now()
const rows = db.prepare(sql).all(...params)
console.log(`${(performance.now() - t).toFixed(0)} ms, ${rows.length} rows, ${((io() - a) / 1e6).toFixed(1)} MB`)
