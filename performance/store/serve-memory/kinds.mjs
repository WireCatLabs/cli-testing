// One incremental people pass (serve's upkeep after a few new senders arrived) on a store: makes `stale` people's
// kinds stale, runs the pass, and reports how much JS it allocated (sampled, freed objects included), its time and
// the heap high-water mark. Works on a copy: it writes.
// usage: node --expose-gc kinds.mjs <cli-core dist> <store copy> [stale=10] [rounds=5]
import { Session } from "node:inspector/promises"
import { join, resolve } from "node:path"
import { pathToFileURL } from "node:url"

const [dist, path, staleArg = "10", roundsArg = "5"] = process.argv.slice(2)
const load = (file) => import(pathToFileURL(join(resolve(dist), file)).href)
const { openStore } = await load("store/store.js")
const { openCache } = await load("store/open.js")
const { storeKinds } = await load("store/sqlite/people-list.js")

await (await openStore({ path })).close()
const database = await openCache(resolve(path))
const count = (sql) => Number(database.prepare(sql).get()?.n)
const sizes = {
  persons: count("SELECT count(*) AS n FROM persons"),
  identities: count("SELECT count(*) AS n FROM identities"),
  organizations: count("SELECT count(*) AS n FROM organizations"),
  emails: count("SELECT count(*) AS n FROM emails"),
}
// The first pass settles whatever the build left stale; the rounds then measure the steady case.
storeKinds(database)
globalThis.gc()
const baseRssMb = Math.round(process.memoryUsage().rss / 1048576)
const session = new Session()
session.connect()
const rounds = []
for (let round = 0; round < Number(roundsArg); round++) {
  database
    .prepare("UPDATE persons SET kind = NULL WHERE id IN (SELECT id FROM persons ORDER BY random() LIMIT ?)")
    .run(Number(staleArg))
  globalThis.gc()
  const before = process.memoryUsage().heapUsed
  await session.post("HeapProfiler.startSampling", {
    samplingInterval: 16384,
    includeObjectsCollectedByMajorGC: true,
    includeObjectsCollectedByMinorGC: true,
  })
  let peak = before
  const watch = setInterval(() => {
    peak = Math.max(peak, process.memoryUsage().heapUsed)
  }, 1)
  const started = performance.now()
  storeKinds(database, process.env.KINDS_CHUNK ? { chunk: Number(process.env.KINDS_CHUNK) } : {})
  const ms = performance.now() - started
  peak = Math.max(peak, process.memoryUsage().heapUsed)
  clearInterval(watch)
  const { profile } = await session.post("HeapProfiler.stopSampling")
  if (process.env.KINDS_PROFILE)
    (await import("node:fs")).writeFileSync(process.env.KINDS_PROFILE, JSON.stringify(profile))
  let allocated = 0
  const walk = (node) => {
    allocated += node.selfSize
    for (const child of node.children) walk(child)
  }
  walk(profile.head)
  rounds.push({
    ms: Math.round(ms),
    heapTotalMb: Math.round(process.memoryUsage().heapTotal / 1048576),
    maxRssMb: Math.round(process.resourceUsage().maxRSS / 1024),
    allocatedMb: Math.round(allocated / 1048576),
    peakAboveMb: Math.round((peak - before) / 1048576),
  })
}
database.close()
process.stdout.write(
  `${JSON.stringify({ store: path, chunk: process.env.KINDS_CHUNK ?? "default", baseRssMb, stale: Number(staleArg), sizes, rounds })}\n`,
)
