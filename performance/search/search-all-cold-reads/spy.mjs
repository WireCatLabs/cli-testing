// Preload (NODE_OPTIONS=--import) for an installed wcat: per statement its time, rows, bytes read from disk
// (/proc/self/io) and, once per slow statement, its EXPLAIN QUERY PLAN, as JSON lines in $SPY_OUT. Values are never
// written there; SPY_CAPTURE=<regex> also writes matching statements with their parameters to $SPY_OUT.capture,
// which holds the owner's words: keep it outside the repository. SPY_CACHE=<n> sets PRAGMA cache_size on each connection.
// SPY_PLAN_ALL=1 plans every statement, not only the slow ones.
import { appendFileSync, readFileSync } from "node:fs"
import sqlite from "node:sqlite"

const OUT = process.env.SPY_OUT
const shape = (sql) =>
  sql
    .replace(/'(?:[^']|'')*'/g, "?")
    .replace(/\b\d+(?:\.\d+)?\b/g, "?")
    .replace(/\s+/g, " ")
    .trim()
const readBytes = () => Number(/read_bytes: (\d+)/.exec(readFileSync("/proc/self/io", "utf8"))[1])
const planned = new Set()
const proto = sqlite.DatabaseSync.prototype
const prepare = proto.prepare
let seq = 0
const cached = new WeakSet()
proto.prepare = function (sql, ...rest) {
  if (process.env.SPY_CACHE && !cached.has(this)) {
    cached.add(this)
    this.exec(`PRAGMA cache_size = ${process.env.SPY_CACHE}`)
  }
  if (!OUT) return prepare.call(this, sql, ...rest)
  const statement = prepare.call(this, sql, ...rest)
  for (const method of ["all", "get", "run", "iterate"]) {
    const original = statement[method]
    if (typeof original !== "function") continue
    statement[method] = (...params) => {
      const bytes = readBytes()
      const started = performance.now()
      const result = original.apply(statement, params)
      const ms = performance.now() - started
      const read = readBytes() - bytes
      const rows = Array.isArray(result) ? result.length : result === undefined ? 0 : 1
      const entry = {
        seq: seq++,
        t: Math.round(performance.now()),
        ms: Math.round(ms),
        mb: +(read / 1e6).toFixed(2),
        rows,
        method,
        sql: shape(sql),
      }
      if ((process.env.SPY_PLAN_ALL || ms > 30 || read > 1e6) && !planned.has(sql) && /^\s*(WITH|SELECT)/i.test(sql)) {
        planned.add(sql)
        try {
          entry.plan = prepare
            .call(this, `EXPLAIN QUERY PLAN ${sql}`)
            .all(...params)
            .map((r) => `${r.id}:${r.parent} ${r.detail}`)
        } catch (e) {
          entry.plan = [String(e.message)]
        }
      }
      if (ms > 100 || read > 5e6)
        entry.stack = new Error().stack
          .split("\n")
          .slice(2, 12)
          .map((l) => l.trim().replace(/\(.*\/(dist\/[^)]*)\)/, "($1)"))
      if (process.env.SPY_CAPTURE && new RegExp(process.env.SPY_CAPTURE).test(sql))
        appendFileSync(
          `${OUT}.capture`,
          JSON.stringify({
            seq: entry.seq,
            sql,
            params: params.map((p) =>
              p instanceof Uint8Array
                ? { b64: Buffer.from(p).toString("base64") }
                : typeof p === "bigint"
                  ? { big: String(p) }
                  : p,
            ),
          }) + "\n",
        )
      appendFileSync(OUT, JSON.stringify(entry) + "\n")
      return result
    }
  }
  return statement
}
