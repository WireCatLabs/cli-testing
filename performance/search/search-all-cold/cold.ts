// Cold file cache cost of cli-core's `search all`, commit by commit, on the seeded synthetic store of
// cli-core's bench/search-all-quick.
//
//   node cold.ts bisect --core /abs/cli-core-clone --work /abs/work-dir --commits 3e19f111,2e120376,...
//   node cold.ts measure --core /abs/cli-core-clone --dir /abs/work-dir/bench-<sha> [--quick] [--as-is] [--kinds]
//   node cold.ts report --work /abs/work-dir --commits 3e19f111,2e120376,...
//   node cold.ts latency --dir /abs/work-dir/bench-<sha>
//
// `bisect` checks out each commit in the given clone (it must be a clone of its own: it is reset), installs, builds,
// builds the store with the bench's own generator (bench.ts as of cli-core 2abc4e03, the same recipe at every
// commit), drains every index queue and runs `measure` in a fresh process. `measure` pushes the store file out of the
// OS file cache before each search with `dd iflag=nocache count=0` (posix_fadvise DONTNEED, no root), then times one
// search cold and the same search warm, and records the bytes the process read from the disk (/proc/self/io).
// Everything runs under a throwaway HOME with D-Bus off; the store is synthetic and lives in the work folder.
import { execFileSync, spawnSync } from "node:child_process"
import {
  closeSync,
  copyFileSync,
  existsSync,
  mkdirSync,
  openSync,
  readFileSync,
  readSync,
  rmSync,
  statSync,
  writeFileSync,
} from "node:fs"
import { join, relative, resolve } from "node:path"
import { DatabaseSync } from "node:sqlite"
import { parseArgs } from "node:util"

const { positionals, values: args } = parseArgs({
  allowPositionals: true,
  options: {
    core: { type: "string" },
    work: { type: "string" },
    dir: { type: "string" },
    commits: { type: "string" },
    quick: { type: "boolean", default: false },
    kinds: { type: "boolean", default: false },
    queries: { type: "string", default: "50" },
    "bench-commit": { type: "string", default: "2abc4e036" },
    "as-is": { type: "boolean", default: false },
    "upkeep-only": { type: "boolean", default: false },
    "no-limit": { type: "boolean", default: false },
  },
})
const TEMPLATE_NAME = "store-v1-seed42.db"
const LIMIT = 20
const PROBE = ["ana", "mar", "inf", "val", "pay"]

const evict = (file: string) => {
  for (const path of [file, `${file}-wal`, `${file}-shm`])
    if (existsSync(path)) execFileSync("dd", [`if=${path}`, "iflag=nocache", "count=0", "status=none"])
}
const cachedBytes = (file: string) => Number(execFileSync("fincore", ["-b", "-n", "-o", "RES", file]).toString().trim())
const readBytes = () => Number(/read_bytes: (\d+)/.exec(readFileSync("/proc/self/io", "utf8"))?.[1] ?? 0)

const isolatedEnv = (dir: string, store: string): NodeJS.ProcessEnv => {
  const home = join(dir, "home")
  return {
    PATH: process.env.PATH,
    TMPDIR: process.env.TMPDIR,
    HOME: home,
    XDG_CONFIG_HOME: join(home, ".config"),
    XDG_DATA_HOME: join(home, ".local/share"),
    XDG_STATE_HOME: join(home, ".local/state"),
    XDG_CACHE_HOME: join(home, ".cache"),
    WIRECAT_STATE_DIR: join(dir, "state"),
    MESSAGING_STORE: store,
    SEARCH_BENCH_DIR: dir,
    DBUS_SESSION_BUS_ADDRESS: "disabled:",
    NO_COLOR: "1",
  }
}

// --- bisect ---------------------------------------------------------------------------------------------------------

const run = (command: string, argv: string[], options: { cwd?: string; env?: NodeJS.ProcessEnv } = {}) => {
  const done = spawnSync(command, argv, { stdio: "inherit", ...options })
  if (done.status !== 0) throw new Error(`${command} ${argv.join(" ")} exited ${done.status}`)
}

const bisect = () => {
  const core = resolve(args.core as string)
  const work = resolve(args.work as string)
  const script = resolve(import.meta.filename)
  for (const sha of (args.commits as string).split(",")) {
    const dir = join(work, `bench-${sha}`)
    mkdirSync(join(dir, "home"), { recursive: true })
    mkdirSync(join(dir, "state"), { recursive: true })
    console.error(`== ${sha}`)
    run("git", ["-C", core, "checkout", "--quiet", "--force", "--detach", sha])
    run("pnpm", ["install", "--frozen-lockfile", "--silent"], { cwd: core })
    run("pnpm", ["build"], { cwd: core })
    if (!existsSync(join(dir, TEMPLATE_NAME))) {
      // The bench's generator, cut off after the store is written.
      const source = execFileSync("git", [
        "-C",
        core,
        "show",
        `${args["bench-commit"]}:bench/search-all-quick/bench.ts`,
      ])
        .toString()
        // cli-core's chat kinds are dialog, group, channel, saved and unknown; `private` matched no tie.
        .replace('kind: i % 4 === 0 ? "private" : "group"', 'kind: i % 4 === 0 ? "dialog" : "group"')
        .replace(
          "const store = counts(TEMPLATE)",
          'writeFileSync(join(WORK, "queries.json"), JSON.stringify(QUERIES))\nprocess.exit(0)\nconst store = counts(TEMPLATE)',
        )
      const builder = join(core, "bench/cold-build/build.ts")
      mkdirSync(join(core, "bench/cold-build"), { recursive: true })
      writeFileSync(builder, source)
      run(process.execPath, [builder, "--wcat", "none"], { env: isolatedEnv(dir, join(dir, TEMPLATE_NAME)) })
      rmSync(join(core, "bench/cold-build"), { recursive: true, force: true })
    }
    const extra = [
      ...(args.quick ? ["--quick"] : []),
      ...(args["as-is"] ? ["--as-is"] : []),
      ...(args["upkeep-only"] ? ["--upkeep-only"] : []),
      ...(args["no-limit"] ? ["--no-limit"] : []),
      "--queries",
      args.queries as string,
    ]
    run(process.execPath, [script, "measure", "--core", core, "--dir", dir, ...extra])
  }
}

// --- measure --------------------------------------------------------------------------------------------------------

interface Run {
  total: number
  mb: number
  error?: string
  limited: string[]
}
interface Row {
  kind: "all" | "lane"
  lane?: string
  mode: string
  text: string
  cold: Run
  warm: Run
}

const pct = (values: number[], p: number) => {
  const sorted = [...values].sort((a, b) => a - b)
  return sorted[Math.min(sorted.length - 1, Math.ceil((p / 100) * sorted.length) - 1)] ?? Number.NaN
}

const measure = async () => {
  const core = resolve(args.core as string)
  const dir = resolve(args.dir as string)
  const template = join(dir, TEMPLATE_NAME)
  // --as-is searches the bench's own template as it was written: rows waiting for upkeep, people kinds not worked out.
  // --upkeep-only drains with the store's upkeep alone, as a sync leaves it: no writable people list stored the kinds.
  const drained = args["as-is"]
    ? template
    : join(dir, args.kinds ? "drained-kinds.db" : args["upkeep-only"] ? "drained-upkeep.db" : "drained.db")
  for (const path of [template, drained]) if (relative(dir, path).startsWith("..")) throw new Error("store outside dir")
  const isolated = isolatedEnv(dir, drained)
  for (const key of Object.keys(process.env)) delete process.env[key]
  Object.assign(process.env, isolated)
  // --no-limit lifts the 2 s search time limit for this run, so a slow disk moment cannot cut a lane short and hide
  // the bytes it would read. The file is put back before the results are written.
  const limits = join(core, "dist/search/lucene/types.js")
  const limitsSource = readFileSync(limits, "utf8")
  if (args["no-limit"]) {
    if (!limitsSource.includes("milliseconds: 2000")) throw new Error("no 2 s time limit to lift in dist")
    writeFileSync(limits, limitsSource.replace("milliseconds: 2000", "milliseconds: 60000"))
  }
  process.on("exit", () => writeFileSync(limits, limitsSource))
  const dist = (path: string) => import(join(core, "dist", path))
  const { openStore } = await dist("store/store.js")
  const { searchAll } = await dist("services/search-all.js")
  const { searchStore } = await dist("services/messages-archive-search.js")
  const commit = execFileSync("git", ["-C", core, "rev-parse", "--short=9", "HEAD"]).toString().trim()
  const messenger = { app: { command: "tg" }, hintCommand: "wcat" }
  const MEMO = { provider: "notes", account: "internal" }
  const search = (store: unknown, text: string, request: Record<string, unknown>) =>
    searchAll(
      store,
      MEMO,
      { text, limit: LIMIT, env: process.env, meetingScopes: ["personal", "work"], ...request },
      messenger,
      (query: unknown) => searchStore(store, MEMO, query, messenger),
    )

  const queries = JSON.parse(readFileSync(join(dir, "queries.json"), "utf8")).start3.slice(0, Number(args.queries))
  if (!existsSync(drained)) {
    copyFileSync(template, drained)
    const store = await openStore({ path: drained })
    const index = store.searchIndex
    for (let i = 0; i < 100; i++) {
      const filled = await index.fillSearchIndex({})
      if (!filled.normalized && !filled.indexed && !filled.terms) break
    }
    if (typeof index.fillStems === "function") await index.fillStems({})
    if (typeof index.upkeep === "function")
      for (let i = 0; i < 50; i++) if ((await index.upkeep())?.done !== false) break
    // Before P3 a writable search drained the document and event queues; from P3 on it reads only.
    if (!args["upkeep-only"]) for (const text of queries) await search(store, text, {})
    if (args.kinds) await store.people.list({ kind: "all", limit: 1 })
    await store.close()
    const db = new DatabaseSync(drained)
    db.exec("PRAGMA wal_checkpoint(TRUNCATE)")
    db.close()
  }
  const db = new DatabaseSync(drained, { readOnly: true })
  const tables = (db.prepare("SELECT name FROM sqlite_master WHERE type IN ('table')").all() as { name: string }[]).map(
    ({ name }) => name,
  )
  const pending = Object.fromEntries(
    tables
      .filter((name) => /pending/.test(name))
      .map((name) => [name, (db.prepare(`SELECT count(*) AS n FROM "${name}"`).get() as { n: number }).n])
      .filter(([, n]) => (n as number) > 0),
  )
  const userVersion = Object.values(db.prepare("PRAGMA user_version").get() ?? {})[0]
  const kindsNull = tables.includes("persons")
    ? (db.prepare("SELECT count(*) AS n FROM persons WHERE kind IS NULL").get() as { n: number }).n
    : null
  const persons = tables.includes("persons")
    ? (db.prepare("SELECT count(*) AS n FROM persons").get() as { n: number }).n
    : null
  db.close()
  evict(drained)
  const evictedTo = cachedBytes(drained)

  const slow: string[] = []
  const write = process.stderr.write.bind(process.stderr)
  process.stderr.write = ((chunk: string | Uint8Array, ...rest: unknown[]) => {
    const text = String(chunk)
    if (text.startsWith("sql ")) {
      slow.push(text.trim())
      return true
    }
    return write(chunk as string, ...(rest as []))
  }) as typeof process.stderr.write

  const once = async (text: string, request: Record<string, unknown>, cold: boolean) => {
    if (cold) evict(drained)
    slow.length = 0
    const bytes = readBytes()
    const t0 = performance.now()
    const store = await openStore({ path: drained, readOnly: true })
    const t1 = performance.now()
    let found: { items: unknown[]; searched?: string[]; skipped?: { resource: string; code: string }[] } | undefined
    let error: string | undefined
    try {
      found = await search(store, text, request)
    } catch (caught) {
      error = String((caught as Error).message ?? caught).slice(0, 120)
    }
    const t2 = performance.now()
    await store.close()
    return {
      open: t1 - t0,
      search: t2 - t1,
      total: t2 - t0,
      mb: (readBytes() - bytes) / 2 ** 20,
      hits: found?.items.length ?? 0,
      searched: found?.searched ?? [],
      limited: (found?.skipped ?? []).filter(({ code }) => /time/.test(code)).map(({ resource }) => resource),
      error,
      slow: [...slow],
    }
  }

  const modes: [string, Record<string, unknown>][] = [
    ["default", {}],
    ["--exact", { exact: true }],
    ...(args.quick ? ([["quick", { quick: true }]] as [string, Record<string, unknown>][]) : []),
  ]
  for (const text of queries.slice(0, 3)) await once(text, {}, false)
  process.env.WIRECAT_SQL_SLOW_MS = "100"
  const rows: Row[] = []
  for (const [mode, request] of modes)
    for (const text of queries) {
      const cold = await once(text, request, true)
      const warm = await once(text, request, false)
      rows.push({ kind: "all", mode, text, cold, warm })
    }
  const lanes = (await once("ana", {}, false)).searched
  for (const lane of lanes)
    for (const text of PROBE) {
      const cold = await once(text, { only: [lane] }, true)
      const warm = await once(text, { only: [lane] }, false)
      rows.push({ kind: "lane", lane, mode: "default", text, cold, warm })
    }
  if (args.quick)
    for (const lane of lanes)
      for (const text of PROBE) {
        const cold = await once(text, { only: [lane], quick: true }, true)
        const warm = await once(text, { only: [lane], quick: true }, false)
        rows.push({ kind: "lane", lane, mode: "quick", text, cold, warm })
      }

  const environment = {
    date: new Date().toISOString(),
    commit,
    node: process.version,
    store: {
      mb: Math.round(statSync(drained).size / 2 ** 20),
      user_version: userVersion,
      tables: tables.length,
      pending,
    },
    persons,
    persons_kind_null: kindsNull,
    kinds_stored: Boolean(args.kinds),
    as_is: Boolean(args["as-is"]),
    upkeep_only: Boolean(args["upkeep-only"]),
    no_limit: Boolean(args["no-limit"]),
    cold: { method: "dd iflag=nocache count=0", cached_bytes_after: evictedTo },
    lanes,
  }
  const variant = args["as-is"] ? "-as-is" : args.kinds ? "-kinds" : args["upkeep-only"] ? "-upkeep" : ""
  const out = join(dir, `result-${commit}${variant}${args["no-limit"] ? "-no-limit" : ""}.json`)
  writeFileSync(out, `${JSON.stringify({ environment, rows }, null, 1)}\n`)

  const line = (label: string, list: Row[]) => {
    const cold = list.map((r) => r.cold.total)
    const warm = list.map((r) => r.warm.total)
    const mb = list.map((r) => r.cold.mb)
    // A lane past the time limit is skipped; a search whose every lane is, or a single lane, throws instead.
    const limited = list.filter((r) => r.cold.limited.length || /time limit/.test(r.cold.error ?? "")).length
    return `| ${label} | ${pct(cold, 50).toFixed(0)} / ${pct(cold, 95).toFixed(0)} | ${pct(warm, 50).toFixed(0)} / ${pct(warm, 95).toFixed(0)} | ${pct(mb, 50).toFixed(1)} / ${pct(mb, 95).toFixed(1)} | ${limited}/${list.length} |`
  }
  const lines = [
    `## ${commit}`,
    "",
    "```json",
    JSON.stringify(environment),
    "```",
    "",
    "| rows | cold ms p50 / p95 | warm ms p50 / p95 | cold MB read p50 / p95 | time-limited |",
    "| --- | --- | --- | --- | --- |",
  ]
  for (const [mode] of modes)
    lines.push(
      line(
        `all, ${mode}, start3 (${queries.length})`,
        rows.filter((r) => r.kind === "all" && r.mode === mode),
      ),
    )
  for (const mode of args.quick ? ["default", "quick"] : ["default"])
    for (const lane of lanes)
      lines.push(
        line(
          `${lane}, ${mode} (${PROBE.length})`,
          rows.filter((r) => r.kind === "lane" && r.lane === lane && r.mode === mode),
        ),
      )
  const md = lines.join("\n")
  writeFileSync(out.replace(/\.json$/, ".md"), `${md}\n`)
  console.log(md)
}

// --- report ---------------------------------------------------------------------------------------------------------

/** One table over the commits: the whole search, then each lane's cold ms and MB read, p50 of the probe queries. */
const report = () => {
  const work = resolve(args.work as string)
  const LANES = ["messages", "mail", "notes", "events", "meetings", "tracker", "people"]
  const whole = [
    "| commit | cold ms p50 / p95 | cold MB p50 / p95 | warm ms p50 / p95 | --exact cold ms p50 |",
    "| --- | --- | --- | --- | --- |",
  ]
  const lanes = [`| commit | ${LANES.join(" | ")} |`, `| --- | ${LANES.map(() => "---").join(" | ")} |`]
  for (const sha of (args.commits as string).split(",")) {
    const dir = join(work, `bench-${sha}`)
    const file = execFileSync("ls", [dir])
      .toString()
      .split("\n")
      .find((name) => /^result-[0-9a-f]+\.json$/.test(name))
    if (!file) continue
    const { rows } = JSON.parse(readFileSync(join(dir, file), "utf8")) as { rows: Row[] }
    const all = rows.filter((r) => r.kind === "all" && r.mode === "default")
    const exact = rows.filter((r) => r.kind === "all" && r.mode === "--exact")
    const p = (list: Row[], pick: (r: Row) => number, q: number) =>
      pct(list.map(pick), q)
    whole.push(
      `| ${sha} | ${p(all, (r) => r.cold.total, 50).toFixed(0)} / ${p(all, (r) => r.cold.total, 95).toFixed(0)} | ` +
        `${p(all, (r) => r.cold.mb, 50).toFixed(1)} / ${p(all, (r) => r.cold.mb, 95).toFixed(1)} | ` +
        `${p(all, (r) => r.warm.total, 50).toFixed(0)} / ${p(all, (r) => r.warm.total, 95).toFixed(0)} | ` +
        `${p(exact, (r) => r.cold.total, 50).toFixed(0)} |`,
    )
    const cells = LANES.map((lane) => {
      const of = rows.filter((r) => r.kind === "lane" && r.mode === "default" && r.lane === lane)
      return of.length
        ? `${p(of, (r) => r.cold.total, 50).toFixed(0)} ms, ${p(of, (r) => r.cold.mb, 50).toFixed(1)} MB`
        : "—"
    })
    lanes.push(`| ${sha} | ${cells.join(" | ")} |`)
  }
  console.log([...whole, "", ...lanes].join("\n"))
}

/** The disk's cold random-read time right now: 500 reads of 4 KiB at random pages of the store, after eviction. */
const latency = () => {
  const file = resolve(args.dir as string, "drained.db")
  evict(file)
  const fd = openSync(file, "r")
  const pages = Math.floor(statSync(file).size / 4096)
  const buffer = Buffer.alloc(4096)
  let seed = 1
  const next = () => {
    seed = (seed * 48271) % 2147483647
    return seed
  }
  const t0 = performance.now()
  for (let i = 0; i < 500; i++) readSync(fd, buffer, 0, 4096, (next() % pages) * 4096)
  const ms = performance.now() - t0
  closeSync(fd)
  console.log(`500 random 4 KiB reads cold: ${ms.toFixed(0)} ms, ${((ms / 500) * 1000).toFixed(0)} µs each`)
}

if (positionals[0] === "bisect") bisect()
else if (positionals[0] === "latency") latency()
else if (positionals[0] === "measure") await measure()
else if (positionals[0] === "report") report()
else throw new Error("usage: cold.ts bisect|measure|report|latency …")
