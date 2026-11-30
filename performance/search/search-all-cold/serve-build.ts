// Store version 82's index build against a warm `commands --serve`: how long the build takes, and how long a
// `search all --quick` sent to the server waits while it runs.
//
//   node serve-build.ts prepare --core /abs/cli-core-clone --store /abs/bench-store.db --dir /abs/work-dir
//   node serve-build.ts build --core /abs/cli-core-clone --dir /abs/work-dir
//   node serve-build.ts serve --core /abs/cli-core-clone --dir /abs/work-dir [--elsewhere] [--v82] [--seconds 60]
//
// `prepare` turns a bench store (cli-core bench/search-all-quick, written at version 82) into the version 81 file an
// upgrade meets: the six indexes dropped, the old sender index back, version 82's row gone, then `VACUUM INTO`, so
// the build cannot reuse the dropped indexes' free pages. The v82 file is vacuumed too, so both lie on the disk alike. `build` times one writable `openStore` of a copy with a cold
// file cache, in a process of its own: what the first writable open after the upgrade costs. `serve` starts a
// `commands --serve` of the clone's own code (the command server test CLI, with the store, as tg starts one) on a cold
// copy of the v81 file, waits 1.5 s (the server's idle work starts after 1 s without a request) and then sends a
// `search all --quick` every 250 ms, one after another, until `--seconds` after it got ready. Each answer's
// time from send to answer is recorded, with the store version a separate read connection saw when it was sent.
// `--elsewhere` builds the indexes in another process 1.2 s after the server is ready, as a sync or `store migrate`
// would. `--v82` serves the already built file instead (the baseline). Throwaway HOME, D-Bus off, synthetic data.
import { execFileSync, spawn } from "node:child_process"
import { copyFileSync, existsSync, mkdirSync, rmSync, statSync, writeFileSync } from "node:fs"
import { createRequire } from "node:module"
import { join, resolve } from "node:path"
import { createInterface } from "node:readline"
import { DatabaseSync } from "node:sqlite"
import { parseArgs } from "node:util"

const { positionals, values: args } = parseArgs({
  allowPositionals: true,
  options: {
    core: { type: "string" },
    store: { type: "string" },
    dir: { type: "string" },
    elsewhere: { type: "boolean", default: false },
    v82: { type: "boolean", default: false },
    seconds: { type: "string", default: "60" },
  },
})
const QUERIES = ["ana", "mar", "inf", "val", "pay", "inv", "mee", "fli", "hot", "bud"]
const EVERY_MS = 250
// The server starts its idle work after 1 s without a request; Ctrl+K comes after that.
const ELSEWHERE_AFTER_MS = 1_200
const FIRST_AFTER_MS = 1_500
// The bench store leaves rows unindexed, as a sync past its budget does; draining all of them is not the question.
const UPKEEP_FOR_MS = 10_000

const core = resolve(args.core ?? "")
const dir = resolve(args.dir ?? "")
const V81 = join(dir, "v81.db")
const V82 = join(dir, "v82.db")
const WORK = join(dir, "work.db")

const evict = (file: string) => {
  for (const path of [file, `${file}-wal`, `${file}-shm`])
    if (existsSync(path)) execFileSync("dd", [`if=${path}`, "iflag=nocache", "count=0", "status=none"])
}
const fresh = (from: string) => {
  for (const path of [WORK, `${WORK}-wal`, `${WORK}-shm`]) rmSync(path, { force: true })
  copyFileSync(from, WORK)
  evict(WORK)
}
const versionOf = (file: string) => {
  const db = new DatabaseSync(file, { readOnly: true })
  try {
    return (db.prepare("SELECT max(version) AS v FROM schema_migrations").get() as { v: number }).v
  } finally {
    db.close()
  }
}
const env = (store: string): NodeJS.ProcessEnv => {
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
    CHAT_CONFIG_DIR: join(dir, "config"),
    CHAT_STATE_DIR: join(dir, "chat-state"),
    CHAT_CACHE_DIR: join(dir, "cache"),
    CHAT_PROFILE: "",
    MESSAGING_STORE: store,
    DBUS_SESSION_BUS_ADDRESS: "disabled:",
    NO_COLOR: "1",
  }
}

const UNDO_82 =
  "DROP INDEX messages_by_sender_identity_id_outgoing_chat_id; " +
  "DROP INDEX messages_by_chat_id_outgoing_sender_identity_id; " +
  "DROP INDEX messages_by_sent_at; DROP INDEX emails_by_sent_or_received; " +
  "DROP INDEX messages_by_id_scope; DROP INDEX emails_by_id_scope; " +
  "CREATE INDEX messages_by_sender_identity_id ON messages (sender_identity_id); " +
  "DELETE FROM schema_migrations WHERE version >= 82;"
// The test CLI's provider is `chat`: the bench's messenger account becomes its, so the messages lane reads it.
const AS_CHAT = "UPDATE accounts SET provider = 'chat' WHERE provider = 'telegram' AND external_id = '100';"

const prepare = () => {
  mkdirSync(join(dir, "home"), { recursive: true })
  const store = resolve(args.store ?? "")
  if (versionOf(store) !== 82) throw new Error(`${store} is not at version 82`)
  rmSync(V82, { force: true })
  rmSync(V81, { force: true })
  const v82 = new DatabaseSync(store, { readOnly: true })
  v82.exec(`VACUUM INTO '${V82}'`)
  v82.close()
  const chat = new DatabaseSync(V82)
  chat.exec(AS_CHAT)
  chat.close()
  mkdirSync(join(dir, "config"), { recursive: true })
  writeFileSync(join(dir, "config/config.json"), JSON.stringify({ profiles: { work: {} } }))
  mkdirSync(join(dir, "chat-state/accounts"), { recursive: true })
  writeFileSync(join(dir, "chat-state/accounts/work.json"), JSON.stringify({ account: "100" }))
  const scratch = join(dir, "undo.db")
  copyFileSync(V82, scratch)
  const db = new DatabaseSync(scratch)
  db.exec(UNDO_82)
  db.exec(`VACUUM INTO '${V81}'`)
  db.close()
  rmSync(scratch, { force: true })
  const count = (table: string) => {
    const read = new DatabaseSync(V81, { readOnly: true })
    const n = (read.prepare(`SELECT count(*) AS n FROM ${table}`).get() as { n: number }).n
    read.close()
    return n
  }
  console.log(
    `v81 ${(statSync(V81).size / 2 ** 20).toFixed(0)} MB, v82 ${(statSync(V82).size / 2 ** 20).toFixed(0)} MB, ` +
      `${count("messages")} messages, ${count("emails")} mail`,
  )
}

// One writable open of the store, as the first sync or `store migrate` after the upgrade makes it.
const open = async () => {
  const { openStore } = await import(join(core, "dist/store/store.js"))
  const started = performance.now()
  const store = await openStore({ path: WORK, command: "chat", version: "0.0.0-bench", warn: () => {} })
  const opened = performance.now() - started
  // The server's idle work after the open: upkeep in 50 ms slices, as `indexWhileIdle` runs it.
  let longest = 0
  let slices = 0
  const upkeepStarted = performance.now()
  for (;;) {
    const stop = Date.now() + 50
    const sliceStarted = performance.now()
    const built = await store.searchIndex.upkeep({ until: () => Date.now() >= stop })
    longest = Math.max(longest, performance.now() - sliceStarted)
    slices += 1
    if (built.done || performance.now() - upkeepStarted > UPKEEP_FOR_MS) break
  }
  const upkeepMs = performance.now() - upkeepStarted
  await store.close()
  console.log(
    JSON.stringify({
      openMs: Math.round(opened),
      upkeepMs: Math.round(upkeepMs),
      slices,
      longestSliceMs: Math.round(longest),
    }),
  )
}

const child = (mode: string, store: string) =>
  new Promise<string>((done, fail) => {
    const run = spawn(process.execPath, [import.meta.filename, mode, "--core", core, "--dir", dir], {
      env: env(store),
      stdio: ["ignore", "pipe", "inherit"],
    })
    let out = ""
    run.stdout.on("data", (chunk) => {
      out += chunk
    })
    run.on("close", (code) => (code === 0 ? done(out) : fail(new Error(`${mode} exited ${code}`))))
  })

const build = async () => {
  fresh(args.v82 ? V82 : V81)
  const started = performance.now()
  const out = await child("open", WORK)
  console.log(
    `${JSON.stringify({ ...JSON.parse(out), processMs: Math.round(performance.now() - started), version: versionOf(WORK) })}`,
  )
}

const ENTRY = `import { errorObjectOf, exitCodeOfError, renderError } from "@wirecat/cli-base"
import { startCli } from "../../src/cli/entry.js"
import { run } from "../../src/cli/program.js"
import { app, sharedProgram } from "../../src/testing/shared-program.js"

await startCli({
  app,
  sqlite: true,
  run: ({ args }) => run(args, sharedProgram),
  fail: (error) => {
    const object = errorObjectOf(error)
    process.stderr.write(\`\${renderError(object, { cli: app.command, interactive: false })}\\n\`)
    return exitCodeOfError(object)
  },
})
`

// The command server test CLI of the clone, with the store as tg has it, bundled from source.
const serverCli = async () => {
  const folder = join(core, "bench/serve-build")
  mkdirSync(folder, { recursive: true })
  writeFileSync(join(folder, "serve-cli.ts"), ENTRY)
  const { build: bundle } = createRequire(join(core, "package.json"))("esbuild")
  await bundle({
    entryPoints: [join(folder, "serve-cli.ts")],
    outdir: join(folder, "out"),
    bundle: true,
    splitting: true,
    platform: "node",
    format: "esm",
    logLevel: "silent",
    packages: "external",
  })
  return join(folder, "out/serve-cli.js")
}

const serve = async () => {
  fresh(args.v82 ? V82 : V81)
  const cli = await serverCli()
  const server = spawn(process.execPath, [cli, "commands", "--serve"], {
    env: env(WORK),
    stdio: ["pipe", "pipe", "inherit"],
  })
  const lines = createInterface({ input: server.stdout })[Symbol.asyncIterator]()
  const next = async () => JSON.parse((await lines.next()).value as string)
  const ready = performance.now()
  await next()
  const at = () => Math.round(performance.now() - ready)
  let built: { startedAt: number; endedAt?: number } | undefined
  const elsewhere = args.elsewhere
    ? new Promise<void>((done) =>
        setTimeout(() => {
          built = { startedAt: at() }
          void child("open", WORK).then(() => {
            if (built) built.endedAt = at()
            done()
          })
        }, ELSEWHERE_AFTER_MS),
      )
    : Promise.resolve()
  const rows: { sentAt: number; ms: number; code: number; version: number; query: string }[] = []
  const until = Number(args.seconds) * 1000
  await new Promise((wait) => setTimeout(wait, FIRST_AFTER_MS))
  for (let id = 1; at() < until; id++) {
    const query = QUERIES[(id - 1) % QUERIES.length] as string
    const version = versionOf(WORK)
    const sentAt = at()
    server.stdin.write(`${JSON.stringify({ id, argv: ["work", "search", "all", "--quick", query, "--json"] })}\n`)
    const answer = await next()
    rows.push({ sentAt, ms: at() - sentAt, code: answer.code, version, query })
    await new Promise((wait) => setTimeout(wait, EVERY_MS))
  }
  await elsewhere
  server.stdin.end()
  const sorted = (list: number[]) => [...list].sort((a, b) => a - b)
  const pct = (list: number[], p: number) => sorted(list)[Math.min(list.length - 1, Math.floor(list.length * p))] ?? 0
  const ms = rows.map((row) => row.ms)
  console.log(
    JSON.stringify({
      mode: args.v82 ? "v82" : args.elsewhere ? "v81, built in another process" : "v81",
      requests: rows.length,
      failed: rows.filter((row) => row.code !== 0).length,
      p50: pct(ms, 0.5),
      p95: pct(ms, 0.95),
      max: Math.max(...ms),
      versionAtEnd: versionOf(WORK),
      ...(built ? { elsewhereBuild: built } : {}),
    }),
  )
  for (const row of rows.filter((row) => row.ms > 200 || row.code !== 0)) console.log(JSON.stringify(row))
}

const modes: Record<string, () => unknown> = { prepare, build, open, serve }
const mode = modes[positionals[0] ?? ""]
if (!mode) throw new Error("mode: prepare, build or serve")
await mode()
