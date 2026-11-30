// What the messages and mail lanes find, hit by hit, so a change meant to read less can be shown to find the same.
//
//   node hits.ts record --core /abs/cli-core-clone --dir /abs/work-dir/bench-<sha> --out /abs/hits-<sha>.json
//   node hits.ts diff /abs/hits-<before>.json /abs/hits-<after>.json
//
// `record` runs, warm and with the time limit lifted, every query in every mode through cli-core's `searchAll` with
// `only: [lane]` and through `searchStore` for the same lane, and keeps each answer whole: the hits in order with their
// refs, how they were found, their scores and exact flags, the total and whether there is more. `diff` prints every query whose
// answer differs and exits 1 if any does. Both stores are built by the same generator, so their rows are the same.
import { readFileSync, writeFileSync } from "node:fs"
import { join, resolve } from "node:path"
import { parseArgs } from "node:util"

const { positionals, values: args } = parseArgs({
  allowPositionals: true,
  options: { core: { type: "string" }, dir: { type: "string" }, out: { type: "string" } },
})

const LANES = ["messages", "mail"] as const
const MODES: [string, Record<string, unknown>][] = [
  ["default", {}],
  ["--exact", { exact: true }],
  ["quick", { quick: true }],
]
/** Beside the 50 word starts: whole words, two words, an OR, a phrase, a NOT and filters. */
const EXTRA = ["invoice", "anna valencia", "pay OR invoice", '"next week"', "mar -valencia", "ana date:2026", "is:unread val"]

const record = async () => {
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
  const limits = join(core, "dist/search/lucene/types.js")
  const limitsSource = readFileSync(limits, "utf8")
  writeFileSync(limits, limitsSource.replace("milliseconds: 2000", "milliseconds: 60000"))
  process.on("exit", () => writeFileSync(limits, limitsSource))

  const dist = (path: string) => import(join(core, "dist", path))
  const { openStore } = await dist("store/store.js")
  const { searchAll } = await dist("services/search-all.js")
  const { searchStore } = await dist("services/messages-archive-search.js")
  const messenger = { app: { command: "tg" }, hintCommand: "wcat" }
  const MEMO = { provider: "notes", account: "internal" }
  const queries: string[] = [...JSON.parse(readFileSync(join(dir, "queries.json"), "utf8")).start3, ...EXTRA]

  readFileSync(store)
  const opened = await openStore({ path: store, readOnly: true })
  const answers: Record<string, unknown> = {}
  const answer = async (key: string, work: () => Promise<unknown>) => {
    try {
      answers[key] = await work()
    } catch (error) {
      answers[key] = { error: String((error as Error).message ?? error) }
    }
  }
  for (const lane of LANES)
    for (const [mode, request] of MODES)
      for (const text of queries) {
        await answer(`all ${lane} ${mode} ${text}`, async () => {
          const found = await searchAll(
            opened,
            MEMO,
            { text, limit: 20, env: process.env, meetingScopes: ["personal", "work"], only: [lane], ...request },
            messenger,
            (query: unknown) => searchStore(opened, MEMO, query, messenger),
          )
          return { items: found.items, hasMore: found.hasMore, total: found.total, skipped: found.skipped, by: found[lane] }
        })
        await answer(`store ${lane} ${mode} ${text}`, async () => {
          const found = await searchStore(
            opened,
            MEMO,
            { text, kind: lane, limit: 20, ...(lane === "messages" ? { source: "all" } : {}), ...request },
            messenger,
          )
          return { items: found.items, hasMore: found.hasMore, total: found.total }
        })
      }
  await opened.close()
  writeFileSync(resolve(args.out as string), `${JSON.stringify(answers, null, 1)}\n`)
  const hits = Object.values(answers).reduce<number>(
    (sum, one) => sum + (((one as { items?: unknown[] }).items ?? []) as unknown[]).length,
    0,
  )
  console.log(`${Object.keys(answers).length} answers, ${hits} hits, written to ${resolve(args.out as string)}`)
}

const diff = () => {
  const [a, b] = positionals.slice(1).map((path) => JSON.parse(readFileSync(resolve(path), "utf8")))
  const keys = [...new Set([...Object.keys(a), ...Object.keys(b)])]
  const differing = keys.filter((key) => JSON.stringify(a[key]) !== JSON.stringify(b[key]))
  for (const key of differing) console.log(`differs: ${key}`)
  const hits = (answers: Record<string, { items?: unknown[] }>) =>
    Object.values(answers).reduce((sum, one) => sum + (one.items ?? []).length, 0)
  const errors = (answers: Record<string, { error?: string }>) =>
    Object.values(answers).filter((one) => one.error !== undefined).length
  console.log(
    `${keys.length} answers compared, ${differing.length} differ; hits ${hits(a)} and ${hits(b)}; ` +
      `errors ${errors(a)} and ${errors(b)}`,
  )
  if (differing.length) process.exit(1)
}

if (positionals[0] === "record") await record()
else if (positionals[0] === "diff") diff()
else throw new Error("usage: hits.ts record|diff …")
