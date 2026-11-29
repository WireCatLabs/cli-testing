// node bench.mjs <built cli-core checkout> <copy of the bench store> <label>
// Times messages and notes search on the synthetic bench store: default mode and --exact, per query length.
import { createReadStream } from "node:fs"
import { homedir } from "node:os"
import { join } from "node:path"
import { createInterface } from "node:readline"

const [root, file, label] = process.argv.slice(2)
const DATA = process.env.SEARCHBENCH_DATA ?? join(homedir(), ".cache", "cli-core", "searchbench")
const CORPUS = join(DATA, "corpus-100000.tsv")
const NOTES = 3000
const ROUNDS = 20
const { openStore } = await import(join(root, "dist/store/index.js"))
const { searchStore, searchNotes } = await import(join(root, "dist/services/index.js"))

const store = await openStore({ path: file })
// A fresh store fills its word indexes on the first searches; timed searches must not pay for that.
await store.searchIndex.fillSearchIndex()
const account = { provider: "max", account: "bench" }
const QUERIES = {
  "1-2 letters": ["a", "an", "ко", "pa", "в"],
  "3 letters": ["val", "emp", "pas", "con", "ква", "док", "при", "wha", "ges", "hol"],
  "3-letter function words": ["and", "for", "для", "the"],
  "4+ letters": ["vale", "empa", "pasap", "квар", "valencia"],
}

const existing = await searchNotes(store, "valencia", { limit: 1, timezone: "UTC", env: {} })
if (existing.items.length === 0) {
  const folder = await store.notes.addFolder({ name: "bench" })
  const lines = createInterface({ input: createReadStream(CORPUS), crlfDelay: Infinity })
  let body = []
  let made = 0
  for await (const line of lines) {
    body.push(line.split("\t")[5])
    if (body.length < 20) continue
    const words = body[0].split(" ").slice(0, 3).join(" ")
    await store.notes.saveFileNote({ folderId: folder.id, path: `n${made}.md`, title: words, text: body.join("\n") })
    body = []
    if (++made >= NOTES) break
  }
  await searchNotes(store, "valencia", { limit: 1, timezone: "UTC", env: {} })
}

const state = await store.notes.indexState()
if (state.pending !== 0) throw new Error(`notes index not drained: ${JSON.stringify(state)}`)

const pctl = (values, p) => {
  const sorted = [...values].sort((a, b) => a - b)
  return sorted[Math.min(sorted.length - 1, Math.floor((p / 100) * sorted.length))]
}
const run = {
  messages: (text, exact) =>
    searchStore(store, account, { text, limit: 20, timezone: "UTC", ...(exact ? { exact } : {}) }),
  notes: (text, exact) =>
    searchNotes(store, text, { limit: 20, timezone: "UTC", env: {}, ...(exact ? { exact } : {}) }),
}
const rows = [
  `### ${label}`,
  "",
  "| kind | mode | group | query | first ms | p50 ms | p95 ms | hits |",
  "|---|---|---|---|---|---|---|---|",
]
for (const [kind, search] of Object.entries(run))
  for (const exact of [false, true])
    for (const [group, queries] of Object.entries(QUERIES))
      for (const q of queries) {
        const samples = []
        let first = 0
        let hits = 0
        for (let i = 0; i <= ROUNDS; i++) {
          const t = performance.now()
          let found
          try {
            found = await search(q, exact)
            hits = found.items.length
          } catch (error) {
            hits = `ERR ${String(error.message).slice(0, 40)}`
          }
          const ms = performance.now() - t
          if (i === 0) first = ms
          else samples.push(ms)
        }
        rows.push(
          `| ${kind} | ${exact ? "--exact" : "default"} | ${group} | ${q} | ${first.toFixed(1)} | ${pctl(samples, 50).toFixed(1)} | ${pctl(samples, 95).toFixed(1)} | ${hits} |`,
        )
      }
process.stdout.write(`${rows.join("\n")}\n`)
await store.close()
