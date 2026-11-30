// Every statement each lane of `search all` runs, with the bytes it read from the disk cold and its time cold and
// warm, and the query plan of each one that read or took the most. It says which statements read a row per
// candidate, lane by lane.
//
//   node statements.ts --core /abs/cli-core-clone --dir /abs/work-dir/bench-<sha> [--store drained.db] > out.md
//
// One read-only search per lane and probe query, with `only: [lane]` and the time limit lifted: cold (the store
// pushed out of the OS cache first), then the same search warm. "MB" is `read_bytes` from /proc/self/io taken
// around each statement call; Node runs the statements on one thread, so nothing else reads in between.
import { execFileSync } from "node:child_process"
import { existsSync, readFileSync, writeFileSync } from "node:fs"
import { join, resolve } from "node:path"
import { DatabaseSync } from "node:sqlite"
import { parseArgs } from "node:util"

const { values: args } = parseArgs({
  options: {
    core: { type: "string" },
    dir: { type: "string" },
    store: { type: "string", default: "drained.db" },
    top: { type: "string", default: "4" },
  },
})
const core = resolve(args.core as string)
const dir = resolve(args.dir as string)
const store = join(dir, args.store as string)
const PROBE = ["ana", "mar", "val"]

const evict = (file: string) => {
  for (const path of [file, `${file}-wal`, `${file}-shm`])
    if (existsSync(path)) execFileSync("dd", [`if=${path}`, "iflag=nocache", "count=0", "status=none"])
}
const readBytes = () => Number(/read_bytes: (\d+)/.exec(readFileSync("/proc/self/io", "utf8"))?.[1] ?? 0)

const home = join(dir, "home")
const env = {
  PATH: process.env.PATH,
  HOME: home,
  XDG_CONFIG_HOME: join(home, ".config"),
  XDG_DATA_HOME: join(home, ".local/share"),
  XDG_STATE_HOME: join(home, ".local/state"),
  XDG_CACHE_HOME: join(home, ".cache"),
  WIRECAT_STATE_DIR: join(dir, "state"),
  MESSAGING_STORE: store,
  DBUS_SESSION_BUS_ADDRESS: "disabled:",
}
for (const key of Object.keys(process.env)) delete process.env[key]
Object.assign(process.env, env)
const limits = join(core, "dist/search/lucene/types.js")
const limitsSource = readFileSync(limits, "utf8")
writeFileSync(limits, limitsSource.replace("milliseconds: 2000", "milliseconds: 60000"))
process.on("exit", () => writeFileSync(limits, limitsSource))

interface Run {
  sql: string
  params: unknown[]
  ms: number
  mb: number
}
const runs: Run[] = []
const prepare = DatabaseSync.prototype.prepare
DatabaseSync.prototype.prepare = function (this: DatabaseSync, sql: string) {
  const statement = prepare.call(this, sql)
  const methods = statement as unknown as Record<string, (...params: unknown[]) => unknown>
  for (const method of ["all", "get", "run", "iterate"] as const) {
    const original = methods[method] as (...params: unknown[]) => unknown
    methods[method] = (...params: unknown[]) => {
      const bytes = readBytes()
      const t0 = performance.now()
      const result = original.apply(statement, params)
      runs.push({ sql, params, ms: performance.now() - t0, mb: (readBytes() - bytes) / 2 ** 20 })
      return result
    }
  }
  return statement
} as typeof prepare

const dist = (path: string) => import(join(core, "dist", path))
const { openStore } = await dist("store/store.js")
const { searchAll } = await dist("services/search-all.js")
const { searchStore } = await dist("services/messages-archive-search.js")
const messenger = { app: { command: "tg" }, hintCommand: "wcat" }
const MEMO = { provider: "notes", account: "internal" }

const once = async (text: string, only?: string[]) => {
  const opened = await openStore({ path: store, readOnly: true })
  try {
    return await searchAll(
      opened,
      MEMO,
      { text, limit: 20, env: process.env, meetingScopes: ["personal", "work"], ...(only ? { only } : {}) },
      messenger,
      (query: unknown) => searchStore(opened, MEMO, query, messenger),
    )
  } finally {
    await opened.close()
  }
}

const lanes: string[] = (await once("ana")).searched
interface Held {
  sql: string
  params: unknown[]
  runs: number
  coldMs: number
  coldMb: number
  warmMs: number
}
const out: string[] = [`# Statements per lane, ${args.store}`, ""]
const summary = ["| lane | cold MB | cold ms | warm ms | statements |", "| --- | --- | --- | --- | --- |"]
const details: string[] = []
const db = new DatabaseSync(store, { readOnly: true })
db.function("wc_time_limit", { varargs: true }, () => 1)
for (const lane of lanes) {
  const held = new Map<string, Held>()
  let coldMb = 0
  let coldMs = 0
  let warmMs = 0
  for (const text of PROBE) {
    evict(store)
    runs.length = 0
    let bytes = readBytes()
    let t0 = performance.now()
    await once(text, [lane])
    coldMs += performance.now() - t0
    coldMb += (readBytes() - bytes) / 2 ** 20
    for (const run of runs) {
      const one = held.get(run.sql) ?? { sql: run.sql, params: run.params, runs: 0, coldMs: 0, coldMb: 0, warmMs: 0 }
      one.runs += 1
      one.coldMs += run.ms
      one.coldMb += run.mb
      held.set(run.sql, one)
    }
    runs.length = 0
    bytes = readBytes()
    t0 = performance.now()
    await once(text, [lane])
    warmMs += performance.now() - t0
    for (const run of runs) {
      const one = held.get(run.sql)
      if (one) one.warmMs += run.ms
    }
  }
  const n = PROBE.length
  summary.push(
    `| ${lane} | ${(coldMb / n).toFixed(1)} | ${(coldMs / n).toFixed(0)} | ${(warmMs / n).toFixed(0)} | ${held.size} |`,
  )
  const worst = [...held.values()]
    .sort((a, b) => b.coldMb - a.coldMb || b.warmMs - a.warmMs)
    .slice(0, Number(args.top))
    .filter((one) => one.coldMb / n >= 0.2 || one.warmMs / n >= 5)
  details.push(`## ${lane}`, "")
  if (!worst.length) details.push("No statement read 0.2 MB or took 5 ms warm.", "")
  for (const one of worst) {
    details.push(
      `**${(one.coldMb / n).toFixed(2)} MB cold, ${(one.coldMs / n).toFixed(0)} ms cold, ${(one.warmMs / n).toFixed(0)} ms warm** per search (${one.runs / n} runs)`,
      "",
      "```sql",
      `${one.sql.replace(/\s+/g, " ").slice(0, 1500)}${one.sql.length > 1500 ? " …" : ""}`,
      "```",
      "",
      "```text",
    )
    try {
      for (const row of db.prepare(`EXPLAIN QUERY PLAN ${one.sql}`).all(...(one.params as never[])) as {
        detail: string
      }[])
        details.push(row.detail)
    } catch (error) {
      details.push(`no plan: ${(error as Error).message}`)
    }
    details.push("```", "")
  }
}
db.close()
console.log([...out, ...summary, "", ...details].join("\n"))
