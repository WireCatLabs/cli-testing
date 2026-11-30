// How long each statement of a store migration takes with a cold file cache, what it reads and how large each new
// index is: the cost of the first open after an upgrade.
//
//   node index-build.ts /abs/copy-of-a-store.db /abs/cli-core-clone/drizzle/<migration>/migration.sql
//
// Run it on a copy: it changes the store.
import { execFileSync } from "node:child_process"
import { readFileSync } from "node:fs"
import { DatabaseSync } from "node:sqlite"

const [store, migration] = process.argv.slice(2) as [string, string]
const statements = readFileSync(migration, "utf8")
  .split("--> statement-breakpoint")
  .map((sql) => sql.trim())
  .filter(Boolean)
const db = new DatabaseSync(store)
const readBytes = () => Number(/read_bytes: (\d+)/.exec(readFileSync("/proc/self/io", "utf8"))?.[1] ?? 0)
console.log("version", (db.prepare("SELECT max(version) AS v FROM schema_migrations").get() as { v: number }).v)
let total = 0
for (const sql of statements) {
  execFileSync("dd", [`if=${store}`, "iflag=nocache", "count=0", "status=none"])
  const bytes = readBytes()
  const t0 = performance.now()
  db.exec(sql)
  const ms = performance.now() - t0
  total += ms
  const name = /INDEX (?:IF EXISTS )?`(\w+)`/.exec(sql)?.[1] ?? sql.slice(0, 40)
  const size = sql.startsWith("DROP")
    ? 0
    : ((db.prepare("SELECT sum(pgsize) AS b FROM dbstat WHERE name = ?").get(name) as { b: number }).b ?? 0) / 2 ** 20
  console.log(
    `${name.padEnd(52)} ${ms.toFixed(0).padStart(6)} ms cold ${((readBytes() - bytes) / 2 ** 20).toFixed(1).padStart(6)} MB read ${size.toFixed(2)} MB`,
  )
}
console.log("total", total.toFixed(0), "ms")
