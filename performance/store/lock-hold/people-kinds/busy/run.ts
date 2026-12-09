import { spawn } from "node:child_process"
import { mkdtempSync } from "node:fs"
import { tmpdir } from "node:os"
import { join } from "node:path"
import { DatabaseSync } from "node:sqlite"

const dist = process.argv[2] as string
const everyMs = process.argv[3] ?? "300"
const { openStore } = await import(join(dist, "store/store.js"))
const path = join(mkdtempSync(join(tmpdir(), "kinds-busy-")), "wirecat.db")
const at = Date.UTC(2026, 10, 1)
const TG = { provider: "telegram", account: "1" }
const MAIL = { provider: "email", account: "me@example.test" }
const store = await openStore({ path, now: () => at })
await store.accounts.saveAccount(TG, { name: "Synthetic" })
await store.accounts.saveAccount(MAIL, { name: "Synthetic mail" })
await store.people.savePeople(TG, [{ id: "1", name: "Me" }])
await store.people.linkToOwner({ provider: "telegram", id: "1" })
// A store other processes write to all the time: a second process commits one row every `everyMs` while the people
// kinds pass runs, and each pass is timed with how many people it left without a kind. Synthetic rows only.
for (let from = 0; from < 20_000; from += 1000)
  await store.people.savePeople(
    TG,
    Array.from({ length: 1000 }, (_, n) => ({ id: String(100 + from + n), name: `P ${from + n}` })),
  )
for (let from = 0; from < 10_000; from += 1000)
  await store.people.savePeople(
    MAIL,
    Array.from({ length: 1000 }, (_, n) => ({
      id: `s${from + n}@synthetic-co${(from + n) % 300}.com`,
      name: `S ${from + n}`,
    })),
  )
const sql = new DatabaseSync(path)
sql.exec("PRAGMA busy_timeout = 5000")
await store.people.list({ limit: 1, kind: "all" })
const writer = spawn(process.execPath, [join(import.meta.dirname, "writer.ts"), path, everyMs], { stdio: "inherit" })
const left = () => Number(sql.prepare("SELECT count(*) AS n FROM persons WHERE kind IS NULL").get()?.n)
for (const count of [4_900, 30_000]) {
  sql
    .prepare("UPDATE persons SET kind = NULL WHERE id IN (SELECT id FROM persons ORDER BY random() LIMIT ?)")
    .run(count)
  const passes = []
  for (let pass = 0; pass < 6 && left() > 0; pass++) {
    const began = performance.now()
    await store.people.list({ limit: 1, kind: "all" })
    passes.push({ ms: Math.round(performance.now() - began), left: left() })
  }
  process.stdout.write(`${JSON.stringify({ cleared: count, everyMs, passes })}\n`)
}
writer.kill()
sql.close()
await store.close()
