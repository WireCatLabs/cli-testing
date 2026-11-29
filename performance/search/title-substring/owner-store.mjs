// Read-only measurement of the version 81 title indexes on a real store: totals only, nothing written to the store.
import { rmSync, statSync } from "node:fs"
import { DatabaseSync } from "node:sqlite"

const [, , STORE, SCRATCH, PIECES] = process.argv
if (!STORE || !SCRATCH || !PIECES)
  throw new Error("usage: node owner-store.mjs <store> <scratch file> <piece,piece,...>")
rmSync(SCRATCH, { force: true })
const db = new DatabaseSync(SCRATCH)
db.exec(`ATTACH 'file:${STORE}?mode=ro' AS s`)

const KINDS = [
  ["documents", ["title", "file_name"]],
  ["notes", ["title"]],
  ["emails", ["subject"]],
  ["events", ["title"]],
  ["meetings", ["title"]],
  ["attachments", ["name", "title"]],
  ["files", ["name"]],
  ["tasks", ["title"]],
  ["tracker_items", ["title"]],
  ["persons", ["name"]],
]
const ms = (start) => Number(process.hrtime.bigint() - start) / 1e6
const pages = () => db.prepare("PRAGMA page_count").get().page_count * db.prepare("PRAGMA page_size").get().page_size

const out = { sqlite: db.prepare("SELECT sqlite_version() AS v").get().v, kinds: {}, total: {} }
let rows = 0
let build = 0
for (const [table, cols] of KINDS) {
  const name = `${table}_t`
  db.exec(
    `CREATE VIRTUAL TABLE ${name} USING fts5(${cols.join(", ")}, content='', contentless_delete=1, tokenize='trigram')`,
  )
  const before = pages()
  const start = process.hrtime.bigint()
  db.prepare(`INSERT INTO ${name} (rowid, ${cols.join(", ")}) SELECT id, ${cols.join(", ")} FROM s.${table}`).run()
  const took = ms(start)
  db.exec(`INSERT INTO ${name} (${name}) VALUES ('optimize')`)
  const count = db.prepare(`SELECT count(*) AS n FROM s.${table}`).get().n
  out.kinds[table] = { rows: count, build_ms: Math.round(took), bytes: pages() - before }
  rows += count
  build += took
}
out.total = { rows, build_ms: Math.round(build), file_bytes: statSync(SCRATCH).size }

const time = (sql, ...params) => {
  const statement = db.prepare(sql)
  statement.all(...params)
  const runs = []
  let hits = 0
  for (let i = 0; i < 20; i++) {
    const start = process.hrtime.bigint()
    hits = statement.all(...params).length
    runs.push(ms(start))
  }
  runs.sort((a, b) => a - b)
  return { p50_ms: +runs[10].toFixed(2), p95_ms: +runs[18].toFixed(2), hits }
}
out.queries = {}
for (const [at, piece] of PIECES.split(",").entries()) {
  const union = KINDS.map(([table]) => `SELECT rowid FROM ${table}_t WHERE ${table}_t MATCH ?`).join(" UNION ALL ")
  const scan = KINDS.map(
    ([table, cols]) => `SELECT id FROM s.${table} WHERE ${cols.map((c) => `instr(lower(${c}), ?) > 0`).join(" OR ")}`,
  ).join(" UNION ALL ")
  const scanParams = KINDS.flatMap(([, cols]) => cols.map(() => piece))
  // Numbered, not named: the pieces asked of a real store stay private.
  out.queries[`piece ${at + 1} (${[...piece].length} letters)`] = {
    trigram: time(union, ...KINDS.map(() => `"${piece}"`)),
    scan: time(scan, ...scanParams),
  }
}

db.exec("CREATE VIRTUAL TABLE mail_write USING fts5(subject, content='', contentless_delete=1, tokenize='trigram')")
db.exec("INSERT INTO mail_write (rowid, subject) SELECT id, subject FROM s.emails")
const subjects = Array.from({ length: 1000 }, (_, i) => `Synthetic invoice ${i} for order RX-${i * 7} — status update`)
const start = process.hrtime.bigint()
db.exec("BEGIN")
const insert = db.prepare("INSERT INTO mail_write (rowid, subject) VALUES (?, ?)")
for (const [i, subject] of subjects.entries()) insert.run(10_000_000 + i, subject)
db.exec("COMMIT")
out.write_1000_mails_ms = +ms(start).toFixed(1)

process.stdout.write(`${JSON.stringify(out, null, 2)}\n`)
db.close()
rmSync(SCRATCH, { force: true })
