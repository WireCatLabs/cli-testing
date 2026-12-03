// The built cli-core under test: <cli-core checkout>/dist/bundle/index.js
const CORE = process.env.CLI_CORE_BUNDLE
const [, , DB, NAME, SUBJECT, TELEGRAM_ID] = process.argv
const say = (line) => process.stdout.write(`${line}\n`)

const { openStore, personHistory, personContext } = await import(CORE)
const store = await openStore({ path: DB })
const telegram = (await store.accounts.storedAccounts()).find(({ provider }) => provider === "telegram")
const person = await store.people.personOf({ provider: "telegram", id: TELEGRAM_ID })
say(`person:${person.uid} identities ${person.identities.map(({ provider, id }) => `${provider}:${id}`).join(", ")}`)
const history = await personHistory(store, `person:${person.uid}`, { limit: 100 })
const kinds = {}
for (const item of history.items) kinds[item.kind] = (kinds[item.kind] ?? 0) + 1
const holds = history.items.some(({ title }) => title?.includes(SUBJECT))
say(`person:<id> history by kind ${JSON.stringify(kinds)}; holds «${SUBJECT}»: ${holds}`)
const asMessenger = await personContext(store, { provider: "telegram", account: telegram.account }, NAME, {
  messages: 100,
})
say(`telegram:<name> context holds «${SUBJECT}»: ${JSON.stringify(asMessenger).includes(SUBJECT)}`)
await store.close()
