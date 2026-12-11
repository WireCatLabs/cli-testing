// Runs captured statements (spy.mjs SPY_CAPTURE) read-only on the store, old SQL against the changed SQL, cold and
// warm: time, bytes read, rows and a hash of the rows. node replay.mjs <capture> places|plus|places2|score|links

import { execFileSync } from "node:child_process"
import { createHash } from "node:crypto"
import { readFileSync } from "node:fs"
import { DatabaseSync } from "node:sqlite"

const STORE = `${process.env.HOME}/.local/share/WireCat/wirecat.db`
const [captureFile, kind, modesArg = "cold,warm", runsArg = "3"] = process.argv.slice(2)
const readBytes = () => Number(/read_bytes: (\d+)/.exec(readFileSync("/proc/self/io", "utf8"))[1])
const evict = () => execFileSync("python3", ["-I", new URL("./evict.py", import.meta.url).pathname])
const decode = (p) => (p && typeof p === "object" ? ("b64" in p ? Buffer.from(p.b64, "base64") : BigInt(p.big)) : p)

const variants = {
  places: (sql, params) => [
    sql.replaceAll(
      "SELECT r.id FROM messages r WHERE",
      "SELECT r.id FROM messages r INDEXED BY messages_by_id_scope WHERE",
    ),
    params,
  ],
  places2: (sql, params) => [
    sql
      .replaceAll(
        "SELECT r.id FROM messages r WHERE",
        "SELECT r.id FROM messages r INDEXED BY messages_by_id_scope WHERE",
      )
      .replaceAll("att.attachable_type=", "+att.attachable_type="),
    params,
  ],
  plus: (sql, params) => [sql.replaceAll("att.attachable_type=", "+att.attachable_type="), params],
  score: (sql, params) => {
    const [head, rest] = sql.split(" AND k.chunkable_id IN (SELECT value FROM json_each(?))")
    const next = `${head} AND k.chunkable_id IN ( SELECT k.chunkable_id FROM (SELECT ? AS chunkable_type, value AS chunkable_id FROM json_each(?)) k WHERE 1${rest})`
    return [next, [params[0], params[1], params[1], ...params.slice(2)]]
  },
  links: (sql, params) => {
    if (params[3] !== null || params[6] !== 0 || params.length !== 7) throw new Error("unexpected links shape")
    return [
      "SELECT * FROM links WHERE 1 AND (from_type = ? AND from_id IN (SELECT value FROM json_each(?))) ORDER BY created_at, id LIMIT 5000",
      [params[0], params[2]],
    ]
  },
}
const pattern = {
  plus: /SELECT r\.id FROM messages r WHERE/,
  places2: /SELECT r\.id FROM messages r WHERE/,
  places: /SELECT r\.id FROM messages r WHERE/,
  score: /^\s*SELECT k\.chunkable_type AS type, k\.chunkable_id AS owner, v\.vector/,
  links: /^SELECT \* FROM links WHERE \(\? IS NULL/,
}[kind]
const entries = readFileSync(captureFile, "utf8")
  .trim()
  .split("\n")
  .map((l) => JSON.parse(l))
  .filter((e) => pattern.test(e.sql))
process.stderr.write(`${entries.length} captured statements of ${kind}\n`)
const run = (label, mode, items) => {
  if (mode === "cold") evict()
  const db = new DatabaseSync(STORE, { readOnly: true })
  db.function("wc_time_limit", { varargs: true }, () => 1)
  const bytes = readBytes(),
    started = performance.now()
  const lines = []
  let rows = 0
  for (const [sql, params] of items) {
    const result = db.prepare(sql).all(...params)
    rows += result.length
    for (const row of result)
      lines.push(
        JSON.stringify(row, (_, v) =>
          typeof v === "bigint" ? String(v) : v instanceof Uint8Array ? Buffer.from(v).toString("base64") : v,
        ),
      )
  }
  const ms = performance.now() - started
  db.close()
  process.stdout.write(
    `${[
      kind,
      label,
      mode,
      ms.toFixed(0),
      ((readBytes() - bytes) / 1e6).toFixed(1),
      rows,
      createHash("sha256").update(lines.sort().join("\n")).digest("hex").slice(0, 12),
    ].join(",")}\n`,
  )
}
const old = entries.map((e) => [e.sql, e.params.map(decode)])
const now = old.map(([sql, params]) => variants[kind](sql, params))
process.stdout.write("statement,variant,mode,ms,read_mb,rows,rows_hash\n")
for (let i = 0; i < Number(runsArg); i++)
  for (const mode of modesArg.split(","))
    for (const [label, items] of [
      ["before", old],
      ["after", now],
    ]) {
      if (mode === "warm") run(label, "warmup", items)
      run(label, mode, items)
    }
