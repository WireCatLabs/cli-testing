import { writeFileSync } from "node:fs"

// The built cli-core under test: <cli-core checkout>/dist/bundle/index.js
const CORE = process.env.CLI_CORE_BUNDLE
const [, , DB, OUT, CONFIRM] = process.argv

const { openStore } = await import(CORE)
const store = await openStore({ path: DB })
const scan = await store.people.scanMatches()
const proposals = (await store.people.linkProposals({ limit: 500, offset: 0 })).items
const rows = proposals.map((p) => ({
  id: p.id,
  signal: p.signal,
  score: p.score,
  reason: p.reason,
  persons: p.persons,
}))
if (CONFIRM === "confirm")
  for (const p of proposals) await store.people.decideLink(p.id, { confirm: true, by: "owner" })
writeFileSync(OUT, JSON.stringify({ merged: scan.merged, proposed: scan.proposed.length, proposals: rows }, null, 1))
const scores = {}
for (const p of rows) scores[`${p.signal} ${p.score}`] = (scores[`${p.signal} ${p.score}`] ?? 0) + 1
process.stdout.write(
  `scan merged ${scan.merged.length}, proposed ${scan.proposed.length}, by signal and score ${JSON.stringify(scores)}\n`,
)
await store.close()
