// What quick mode finds for the 50 three-letter word starts, by kind, warm. Run it before and after a change to
// `newestOnly` in cli-core's search-all to see what the newest-rows window leaves out.
//
//   node kinds.ts --core /abs/cli-core-clone --dir /abs/work-dir/bench-<sha>
import { readFileSync } from "node:fs"
import { join, resolve } from "node:path"
import { parseArgs } from "node:util"

const { values: args } = parseArgs({ options: { core: { type: "string" }, dir: { type: "string" } } })
const core = resolve(args.core as string)
const dir = resolve(args.dir as string)
const store = join(dir, "drained.db")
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

const dist = (path: string) => import(join(core, "dist", path))
const { openStore } = await dist("store/store.js")
const { searchAll } = await dist("services/search-all.js")
const { searchStore } = await dist("services/messages-archive-search.js")
const messenger = { app: { command: "tg" }, hintCommand: "wcat" }
const MEMO = { provider: "notes", account: "internal" }
const queries: string[] = JSON.parse(readFileSync(join(dir, "queries.json"), "utf8")).start3

// Warm: the whole file in the OS cache first, so the time limit never cuts a search short.
readFileSync(store)
const kinds: Record<string, number> = {}
const opened = await openStore({ path: store, readOnly: true })
for (const text of queries) {
  const found = await searchAll(
    opened,
    MEMO,
    { text, limit: 20, env: process.env, meetingScopes: ["personal", "work"], quick: true },
    messenger,
    (query: unknown) => searchStore(opened, MEMO, query, messenger),
  )
  for (const { kind } of found.items as { kind: string }[]) kinds[kind] = (kinds[kind] ?? 0) + 1
}
await opened.close()
console.log(
  Object.entries(kinds)
    .sort(([, a], [, b]) => b - a)
    .map(([kind, n]) => `${kind} ${n}`)
    .join(", "),
)
