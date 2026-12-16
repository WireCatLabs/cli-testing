// Read-only profiler for one wcat run: times every SQLite statement and the disk bytes the main thread read during it.
// Loaded with NODE_OPTIONS=--import; writes JSON lines to $PROF_OUT. Records statement shapes only (no values).
import { appendFileSync, readFileSync, readdirSync } from "node:fs"
import { performance } from "node:perf_hooks"
import * as sqlite from "node:sqlite"
import net from "node:net"
import cp from "node:child_process"

const out = process.env.PROF_OUT
const launcher = process.argv.includes("--wcat-dispatch")
const program = !launcher && /wcat-wirecat\.js$/.test(process.argv[1] ?? "")
if (out && launcher) {
  const write0 = (o) => appendFileSync(out, `${JSON.stringify({ pid: process.pid, ...o })}\n`)
  write0({ ev: "launcher-hook", t: performance.now(), origin: performance.timeOrigin })
  process.on("exit", () => write0({ ev: "launcher-exit", t: performance.now(), origin: performance.timeOrigin }))
}
if (out && program) {
  const tid = process.pid
  const io = (path) => {
    try {
      const text = readFileSync(path, "utf8")
      const get = (k) => Number(text.match(new RegExp(`^${k}: (\\d+)`, "m"))?.[1] ?? 0)
      return { rb: get("read_bytes"), rchar: get("rchar") }
    } catch {
      return { rb: 0, rchar: 0 }
    }
  }
  const mainIo = () => io(`/proc/self/task/${tid}/io`)
  const now = () => performance.now()
  const write = (o) => appendFileSync(out, `${JSON.stringify(o)}\n`)
  const shape = (sql) =>
    String(sql)
      .replace(/'(?:[^']|'')*'/g, "?")
      .replace(/\b\d+(?:\.\d+)?\b/g, "?")
      .replace(/\s+/g, " ")
      .trim()
      .slice(0, 300)
  const frames = () => {
    const limit = Error.stackTraceLimit
    Error.stackTraceLimit = 60
    const stack = new Error().stack ?? ""
    Error.stackTraceLimit = limit
    const lines = stack.split("\n").slice(3)
    const keep = []
    for (const line of lines) {
      const m = line.match(/at (?:async )?([^\s(]*)\s*\(?(?:file:\/\/)?[^)]*?(cli-core|wirecat)\/dist\/([^):]+):(\d+)/)
      if (m) keep.push(`${m[1] || "?"}@${m[2] === "cli-core" ? "core" : "wcat"}/${m[3]}:${m[4]}`)
      if (keep.length >= 40) break
    }
    return keep
  }
  write({ ev: "hook", t: now(), origin: performance.timeOrigin, io: mainIo(), proc: io("/proc/self/io") })
  const proto = sqlite.DatabaseSync.prototype
  const prepare = proto.prepare
  const tuned = new WeakSet()
  proto.prepare = function (sql, ...rest) {
    if (process.env.PROF_PRAGMA && !tuned.has(this)) {
      tuned.add(this)
      this.exec(process.env.PROF_PRAGMA)
    }
    const EMU = process.env.PROF_EMULATE === "1"
    let effective = sql
    let substitute
    if (EMU && typeof sql === "string") {
      // The cli-core branch's changes, emulated at the SQL level on the installed release (read-only).
      if (
        /count\(\*\) AS count/.test(sql) &&
        /GROUP BY m\.chat_id$/.test(sql) &&
        sql.includes("CROSS JOIN messages m ")
      )
        effective = sql.replace("CROSS JOIN messages m ", "CROSS JOIN messages m INDEXED BY messages_by_id_scope ")
      if (sql.startsWith("SELECT count(DISTINCT k.content_hash) AS chunks")) {
        const live = sql.slice(sql.indexOf(" FROM chunks k")).replace("m.account_id = ?", "m.account_id = ?2")
        effective = `SELECT 1 AS chunks, EXISTS (SELECT 1 ${live} AND EXISTS (SELECT 1 FROM embeddings e WHERE e.model=?1 AND e.content_hash=k.content_hash)) AS embedded`
      }
      if (sql.startsWith("WITH only(id) AS (SELECT value FROM json_each(?)) SELECT DISTINCT person, tie")) {
        effective = sql.replace(
          "l.identity_id IN (SELECT r.identity_id FROM emails e JOIN email_recipients r ON r.email_id = e.id WHERE e.outgoing = 1 AND e.deleted_at IS NULL AND e.draft IS NOT 1 AND r.identity_id IS NOT NULL)",
          "EXISTS (SELECT 1 FROM email_recipients r JOIN emails e ON e.id = r.email_id WHERE r.identity_id = l.identity_id AND e.outgoing = 1 AND e.deleted_at IS NULL AND e.draft IS NOT 1)",
        )
        substitute = (params) => (params[0] === "[]" ? [] : undefined)
      }
      if (sql.includes("_vocab WHERE col = 'normalized_text' AND term IN")) {
        const tables = ["message_words", "document_words", "note_words", "email_words"]
        substitute = (params) => {
          const held = tables.map((t) =>
            prepare.call(this, `SELECT count(*) AS n FROM (SELECT 1 FROM ${t} WHERE ${t} MATCH ? LIMIT ?)`),
          )
          const rows = []
          for (const term of params.slice(0, params.length / tables.length)) {
            let count = 0
            for (const s of held) {
              if (count >= 4) break
              count += Number(s.get(`normalized_text : "${String(term).replaceAll('"', '""')}"`, 4 - count).n)
            }
            if (count) rows.push({ term, doc: count })
          }
          return rows
        }
      }
    }
    const st = prepare.call(this, effective, ...rest)
    const db = this
    const sh = shape(sql)
    for (const method of ["run", "all", "get", "iterate"]) {
      const original = st[method]
      if (typeof original !== "function") continue
      st[method] = function (...params) {
        if (
          process.env.PROF_QVEC &&
          /vector_index_int8_2\s+WHERE embedding MATCH/.test(sql) &&
          params[0] instanceof Uint8Array
        )
          appendFileSync(
            `${out}.qvec`,
            `${JSON.stringify({ kind: params[2], k: Number(params[1]), account: Number(params[3]), filtered: /rowid IN/.test(sql), v: Buffer.from(params[0]).toString("base64") })}\n`,
          )
        const a = mainIo()
        const t0 = now()
        let result
        const counting = () => {
          const fs = frames()
          return fs.some((f) => f.startsWith("countLucene@")) && fs.some((f) => /matchingPks@|countMatches@/.test(f))
        }
        if (EMU && method === "all" && /SELECT m\.id /.test(String(sql)) && counting()) result = []
        else result = substitute?.(params) ?? original.apply(this, params)
        const dt = now() - t0
        const b = mainIo()
        if (process.env.PROF_FULL && dt > Number(process.env.PROF_FULL)) {
          let plan = []
          let again
          try {
            plan = prepare
              .call(db, `EXPLAIN QUERY PLAN ${sql}`)
              .all(...params)
              .map((p) => `${p.id}\t${p.parent}\t${p.detail}`)
            if (process.env.PROF_AGAIN && method === "all") {
              const t1 = now()
              original.apply(this, params)
              again = now() - t1
            }
          } catch (error) {
            plan = [String(error)]
          }
          appendFileSync(
            `${out}.full`,
            `${JSON.stringify({ t: t0, dt, again, sql: String(sql), plan, params: params.map((v) => (v instanceof Uint8Array ? `blob${v.byteLength}` : typeof v === "bigint" ? Number(v) : v)) })}\n`,
          )
        }
        write({
          ev: "sql",
          t: t0,
          dt,
          rb: b.rb - a.rb,
          rows: Array.isArray(result) ? result.length : result ? 1 : 0,
          sql: sh,
          p: params.map((v) =>
            typeof v === "number"
              ? v
              : typeof v === "string"
                ? `s${v.length}`
                : v instanceof Uint8Array
                  ? `b${v.byteLength}`
                  : typeof v,
          ),
          at: frames(),
        })
        return result
      }
    }
    return st
  }
  const exec = proto.exec
  proto.exec = function (sql) {
    const a = mainIo()
    const t0 = now()
    const r = exec.call(this, sql)
    write({ ev: "exec", t: t0, dt: now() - t0, rb: mainIo().rb - a.rb, sql: shape(sql) })
    return r
  }
  const connect = net.createConnection
  net.createConnection = net.connect = function (...args) {
    const path = typeof args[0] === "object" ? args[0].path : args[0]
    write({ ev: "connect", t: now(), path: String(path).includes("embed") ? "embed-worker" : "other" })
    const s = connect.apply(this, args)
    s.once("close", () => write({ ev: "connect-close", t: now() }))
    return s
  }
  const spawn = cp.spawn
  cp.spawn = function (cmd, args, ...rest) {
    const arg = String(args?.[0] ?? "")
      .split("/")
      .slice(-2)
      .join("/")
    const setup = String(args?.[1] ?? "")
    const what = setup.includes('"rerank":true') ? "reranker" : arg
    write({ ev: "spawn", t: now(), cmd: String(cmd).split("/").pop(), arg: what })
    const child = spawn.call(this, cmd, args, ...rest)
    child.once("exit", () => write({ ev: "child-exit", t: now(), arg: what }))
    return child
  }
  // ESM named imports of built-ins see a patch only after this.
  ;(await import("node:module")).syncBuiltinESMExports()
  process.on("exit", () => {
    const threads = []
    for (const t of readdirSync("/proc/self/task")) {
      let comm = ""
      try {
        comm = readFileSync(`/proc/self/task/${t}/comm`, "utf8").trim()
      } catch {}
      threads.push({ tid: Number(t), comm, ...io(`/proc/self/task/${t}/io`) })
    }
    write({ ev: "exit", t: now(), io: mainIo(), proc: io("/proc/self/io"), threads })
  })
}
