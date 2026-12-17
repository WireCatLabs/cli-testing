// Adds people to a synthetic store the way a messenger's sync saves them (`savePeople`): spread over accounts, a
// share with a work address at one of many company domains. No organization comes of them: the people pass builds
// those from mail. The addresses avoid the reserved test domains (`.example` and the like), which memo hides as test
// data. Then settles the whole people pass once, as the first serve after such a sync would.
// usage: node people.mjs <cli-core dist> <store path> <people> [accounts=4]
import { join, resolve } from "node:path"
import { pathToFileURL } from "node:url"

const [dist, path, peopleArg, accountsArg = "4"] = process.argv.slice(2)
const load = (file) => import(pathToFileURL(join(resolve(dist), file)).href)
const { openStore } = await load("store/store.js")
const { openCache } = await load("store/open.js")
const { storeKinds } = await load("store/sqlite/people-list.js")
const people = Number(peopleArg)
const accounts = Number(accountsArg)

let seed = 7
const random = () => {
  seed = (seed * 1103515245 + 12345) % 2 ** 31
  return seed / 2 ** 31
}
const store = await openStore({ path })
const perAccount = Math.ceil(people / accounts)
for (let a = 0; a < accounts; a++) {
  const key = { provider: "chat", account: String(500 + a) }
  for (let offset = 0; offset < perAccount; offset += 1000) {
    const batch = Array.from({ length: Math.min(1000, perAccount - offset) }, (_, i) => {
      const n = a * perAccount + offset + i
      const work = random() < 0.3
      return {
        id: String(1_000_000 + n),
        name: `Person ${n}`,
        username: random() < 0.5 ? `user${n}` : null,
        isBot: random() < 0.01,
        ...(work ? { email: `person${n}@company${Math.floor(random() * 3000)}.io` } : {}),
      }
    })
    await store.people.savePeople(key, batch)
  }
}
await store.close()
const database = await openCache(resolve(path))
const started = performance.now()
storeKinds(database)
const count = (sql) => Number(database.prepare(sql).get()?.n)
process.stdout.write(
  `${JSON.stringify({
    path,
    persons: count("SELECT count(*) AS n FROM persons"),
    identities: count("SELECT count(*) AS n FROM identities"),
    organizations: count("SELECT count(*) AS n FROM organizations"),
    wholePassMs: Math.round(performance.now() - started),
    peakRssMb: Math.round(process.resourceUsage().maxRSS / 1024),
  })}\n`,
)
database.close()
