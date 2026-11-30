// The warm time of one lane of cli-core's `search all`, in one process, so builds can be compared back to back.
//
//   node warm.ts --core /abs/cli-core-clone --dir /abs/work-dir/bench-<sha> [--lane messages] [--reps 15]
//
// Opens the drained bench store read-only, searches each probe query once to warm the cache and the code, then times
// it `--reps` more times and prints the median per query and their sum. Everything runs under a throwaway HOME with
// D-Bus off; the store is synthetic and lives in the work folder. Run the builds to compare in turns, several rounds:
// on a shared machine a single round says little.
import { join, resolve } from "node:path"
import { parseArgs } from "node:util"

const { values: args } = parseArgs({
  options: {
    core: { type: "string" },
    dir: { type: "string" },
    lane: { type: "string", default: "messages" },
    reps: { type: "string", default: "15" },
  },
})
const PROBE = ["ana", "mar", "inf", "val", "pay"]
const core = resolve(args.core as string)
const dir = resolve(args.dir as string)
const store = join(dir, "drained.db")
const home = join(dir, "home")
for (const key of Object.keys(process.env)) if (key !== "PATH" && key !== "TMPDIR") delete process.env[key]
Object.assign(process.env, {
  HOME: home,
  XDG_CONFIG_HOME: join(home, ".config"),
  XDG_DATA_HOME: join(home, ".local/share"),
  XDG_STATE_HOME: join(home, ".local/state"),
  XDG_CACHE_HOME: join(home, ".cache"),
  WIRECAT_STATE_DIR: join(dir, "state"),
  MESSAGING_STORE: store,
  DBUS_SESSION_BUS_ADDRESS: "disabled:",
})

const dist = (path: string) => import(join(core, "dist", path))
const { openStore } = await dist("store/store.js")
const { searchAll } = await dist("services/search-all.js")
const { searchStore } = await dist("services/messages-archive-search.js")
const messenger = { app: { command: "tg" }, hintCommand: "wcat" }
const MEMO = { provider: "notes", account: "internal" }
const opened = await openStore({ path: store, readOnly: true })
const search = (text: string) =>
  searchAll(
    opened,
    MEMO,
    { text, limit: 20, env: process.env, meetingScopes: ["personal", "work"], only: [args.lane] },
    messenger,
    (query: unknown) => searchStore(opened, MEMO, query, messenger),
  )

const medians: number[] = []
for (const text of PROBE) {
  await search(text)
  const times: number[] = []
  for (let i = 0; i < Number(args.reps); i++) {
    const started = performance.now()
    await search(text)
    times.push(performance.now() - started)
  }
  times.sort((a, b) => a - b)
  medians.push(times[Math.floor(times.length / 2)] as number)
}
await opened.close()
const sum = medians.reduce((total, ms) => total + ms, 0)
console.log(`${PROBE.map((text, i) => `${text} ${medians[i]?.toFixed(1)}`).join("  ")}  sum ${sum.toFixed(0)} ms`)
