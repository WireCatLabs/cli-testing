// IDEA-4's cost: the same searchAll with and without the person chats, in one process with the model kept warm.
// SQL statements are counted at node:sqlite; milliseconds are the median of RUNS calls each, taken in turns.
// WITHOUT is a copy of the branch's dist/ with one line changed in dist-noboost/services/search-all.js:
//   personHits = await inPersonChats();   ->   personHits = [];
// node cost.mjs [question …]   (the throwaway HOME's XDG paths set, as run.py's env(), so the model is found)
import { StatementSync } from "node:sqlite"

const WITH = "/home/leemour/Projects/AI/cli-core-wt-search-later/dist"
const WITHOUT = "/home/leemour/Projects/AI/cli-core-wt-search-later/dist-noboost"
const DB = "/home/leemour/.cache/agent-tmp/person-boost/db/wirecat.db"
const RUNS = 10
const QUESTIONS =
  process.argv.length > 2
    ? process.argv.slice(2)
    : [
        "where am I going with Mingxuan over the National Day holiday?",
        "when is the coffee cupping at Boss Shen's shop?",
        "what day is the cuping at Shen Xinyi's cafe",
        "what day is xinran comming home",
        "when is the sunrise shoot with Jianing?",
        "when is the trail race with Yunfei?",
      ]

let statements = 0
for (const call of ["all", "get", "run", "iterate"]) {
  const original = StatementSync.prototype[call]
  StatementSync.prototype[call] = function counted(...values) {
    statements += 1
    return original.apply(this, values)
  }
}

const { openStore } = await import(`${WITH}/store/store.js`)
const { meaningLane } = await import(`${WITH}/services/messages-meaning.js`)
const { warmEmbedders } = await import(`${WITH}/embeddings/embed.js`)
const builds = {
  with: (await import(`${WITH}/services/search-all.js`)).searchAll,
  without: (await import(`${WITHOUT}/services/search-all.js`)).searchAll,
}
const store = await openStore({ path: DB })
const account = { provider: "telegram", account: "1001" }
const embedders = warmEmbedders()
const app = { command: "wcat", name: "wcat", envPrefix: "WCAT" }
const meaning = meaningLane({ env: process.env, messenger: { app }, store: async () => store, embedders })
const once = async (search, text) => {
  statements = 0
  const started = performance.now()
  await search(store, account, { text, limit: 10 }, { app }, undefined, meaning)
  return { ms: performance.now() - started, statements }
}
const median = (values) => [...values].sort((a, b) => a - b)[Math.floor(values.length / 2)]

for (const text of QUESTIONS) {
  await once(builds.with, text)
  await once(builds.without, text)
  const runs = { with: [], without: [] }
  for (let n = 0; n < RUNS; n++) for (const name of ["without", "with"]) runs[name].push(await once(builds[name], text))
  const ms = (name) => median(runs[name].map(({ ms }) => ms))
  const sql = (name) => runs[name][0].statements
  process.stdout.write(
    `${JSON.stringify({
      text,
      ms_without: Math.round(ms("without")),
      ms_with: Math.round(ms("with")),
      added_ms: Math.round(ms("with") - ms("without")),
      statements_without: sql("without"),
      statements_with: sql("with"),
      added_statements: sql("with") - sql("without"),
    })}\n`,
  )
}
await embedders.close?.()
await store.close()
