import { mkdtempSync, writeFileSync } from "node:fs"
import { tmpdir } from "node:os"
import { join } from "node:path"
import { expect, it } from "vitest"
import { documentListRequest } from "./cli/listings.js"
import { searchEvents } from "./services/events-search.js"
import { listDocuments } from "./services/listings.js"
import { searchNotes } from "./services/notes-search.js"
import { openStore } from "./store/store.js"

const OUT = process.env.P1_BENCH_OUT ?? join(tmpdir(), "p1-bench.json")
const DOCS = 3000
const EVENTS = 3000
const RUNS = 10
const env = { WIRECAT_STATE_DIR: mkdtempSync(join(tmpdir(), "no-model-")) }

const SYLLABLES = ["asic", "miner", "value", "plan", "report", "budget", "lantern", "quokka", "vector", "ledger"]
const RU = ["отчёт", "счет", "ёлка", "бюджет", "план", "майнер"]
let seed = 7
const next = () => {
  seed = (seed * 1103515245 + 12345) % 2147483648
  return seed
}
const pick = <T>(list: T[]) => list[next() % list.length] as T
const camel = () =>
  Array.from({ length: 2 + (next() % 2) }, () => pick(SYLLABLES))
    .map((word) => word[0]?.toUpperCase() + word.slice(1))
    .join("")
const title = () => (next() % 3 === 0 ? `${pick(RU)} ${camel()}` : `${camel()} ${pick(SYLLABLES)} notes`)

const STARTS = ["asi", "min", "val", "pla", "rep", "bud", "lan", "quo", "vec", "led", "отч", "сче", "ёлк", "бюд", "пла"]
const PIECES = [
  "ine",
  "alu",
  "por",
  "dge",
  "ter",
  "okk",
  "cto",
  "dger",
  "sicm",
  "nerv",
  "тчё",
  "чет",
  "лка",
  "джет",
  "йне",
]

const p = (runs: number[], q: number) =>
  +(runs.toSorted((a, b) => a - b)[Math.floor(q * (runs.length - 1))] ?? 0).toFixed(2)

it("times title queries on a synthetic store", { timeout: 600_000 }, async () => {
  const store = await openStore({ path: join(mkdtempSync(join(tmpdir(), "p1-bench-")), "store.db") })
  const folder = (await store.notes.addFolder({ name: "Synthetic" })).id
  for (let i = 0; i < DOCS; i++)
    await store.notes.saveFileNote({
      folderId: folder,
      path: `d${i}.md`,
      title: title(),
      text: `body ${pick(SYLLABLES)}`,
    })
  await store.accounts.registerProvider({
    name: "google-calendar",
    kind: "events",
    aliases: ["gcal", "calendar"],
    command: "gcal",
  })
  const account = await store.accounts.saveAccount({ provider: "google-calendar", account: "bench" }, { name: null })
  const [calendar] = await store.calendar.saveCalendars(
    account,
    [{ externalId: "c", title: "Bench", timezone: "UTC", accessRole: "owner", primary: true, syncByDefault: true }],
    1,
  )
  const at = Date.parse("2026-11-01T09:00:00Z")
  await store.calendar.saveEntries(
    (calendar as { id: number }).id,
    Array.from({ length: EVENTS }, (_, i) => ({
      externalId: `e${i}`,
      kind: "single",
      status: "confirmed",
      title: title(),
      startsAt: at + i * 3_600_000,
      endsAt: at + i * 3_600_000 + 1_800_000,
    })) as never,
    1,
  )
  const lanes = {
    "search notes": (q: string) => searchNotes(store, q, { env }).then(({ items }) => items.length),
    "search notes --exact": (q: string) =>
      searchNotes(store, q, { env, exact: true }).then(({ items }) => items.length),
    "documents list": (q: string) =>
      listDocuments(store, documentListRequest([q], { limit: 50, page: 1, zone: "UTC" })).then(
        ({ items }) => items.length,
      ),
    "search events": (q: string) => searchEvents(store, q, { env }).then(({ items }) => items.length),
  }
  const result: Record<string, Record<string, { p50_ms: number; p95_ms: number; hits: number; zero: number }>> = {}
  for (const [lane, run] of Object.entries(lanes)) {
    result[lane] = {}
    for (const [set, queries] of Object.entries({ "3-letter starts": STARTS, "pieces inside words": PIECES })) {
      const runs: number[] = []
      let hits = 0
      let zero = 0
      for (const q of queries) {
        await run(q)
        for (let i = 0; i < RUNS; i++) {
          const start = performance.now()
          const n = await run(q)
          runs.push(performance.now() - start)
          if (i === 0) {
            hits += n
            if (n === 0) zero++
          }
        }
      }
      ;(result[lane] as Record<string, unknown>)[set] = { p50_ms: p(runs, 0.5), p95_ms: p(runs, 0.95), hits, zero }
    }
  }
  writeFileSync(OUT, JSON.stringify({ docs: DOCS, events: EVENTS, runs: RUNS, result }, null, 2))
  await store.close()
  expect(result).toBeDefined()
})
