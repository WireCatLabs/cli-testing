// Time only: the same searches through two cli-core builds in one process, called in turns, so both see the same load
// on a shared machine. Each build opens its own store on the same database, with its model kept warm.
// BEFORE=<dist> AFTER=<dist> RUNS=10 node ab.mjs [question …]   (the throwaway HOME's XDG paths set, as for cost.mjs)
const RUNS = Number(process.env.RUNS ?? 10)
const DB = `${process.env.XDG_DATA_HOME}/WireCat/wirecat.db`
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
        "where is the anniversary dinner?",
        "where is my parking space?",
      ]
const account = { provider: "telegram", account: "1001" }
const app = { command: "wcat", name: "wcat", envPrefix: "WCAT" }
const build = async (dist) => {
  const { openStore } = await import(`${dist}/store/store.js`)
  const { meaningLane } = await import(`${dist}/services/messages-meaning.js`)
  const { warmEmbedders } = await import(`${dist}/embeddings/embed.js`)
  const { searchAll } = await import(`${dist}/services/search-all.js`)
  const store = await openStore({ path: DB })
  const embedders = warmEmbedders()
  const meaning = meaningLane({ env: process.env, messenger: { app }, store: async () => store, embedders })
  return {
    search: (text) => searchAll(store, account, { text, limit: 10 }, { app }, undefined, meaning),
    close: async () => {
      await embedders.close?.()
      await store.close()
    },
  }
}
const builds = { before: await build(process.env.BEFORE), after: await build(process.env.AFTER) }
const median = (values) => [...values].sort((a, b) => a - b)[Math.floor(values.length / 2)]
for (const text of QUESTIONS) {
  const ms = { before: [], after: [] }
  for (const name of ["before", "after"]) await builds[name].search(text)
  for (let n = 0; n < RUNS; n++)
    for (const name of n % 2 ? ["after", "before"] : ["before", "after"]) {
      const started = performance.now()
      await builds[name].search(text)
      ms[name].push(performance.now() - started)
    }
  const before = Math.round(median(ms.before))
  const after = Math.round(median(ms.after))
  process.stdout.write(`${JSON.stringify({ text, ms_before: before, ms_after: after, saved_ms: before - after })}\n`)
}
for (const one of Object.values(builds)) await one.close()
