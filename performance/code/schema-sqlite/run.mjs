// The whole measurement in one command. The work folder needs about 5 GB free at scale 1: the store, its WITHOUT ROWID
// variant and two copies the write test changes. Outputs land in <work>/out (README: how they map to results/).
// Usage: node run.mjs <work folder> [scale=1]
import { execFileSync } from "node:child_process"
import { copyFileSync, mkdirSync, rmSync, writeFileSync } from "node:fs"
import { join } from "node:path"
import { fileURLToPath } from "node:url"

const [work, scale = "1"] = process.argv.slice(2)
if (!work) {
  console.error("usage: node run.mjs <work folder> [scale=1]")
  process.exit(2)
}
const here = fileURLToPath(new URL(".", import.meta.url))
const out = join(work, "out")
mkdirSync(out, { recursive: true })
const db = (name) => join(work, name)

const step = (file, script, args, env = {}) => {
  console.error(`${file}: node ${script} ${args.join(" ")}`)
  const text = execFileSync(process.execPath, ["--no-warnings", join(here, script), ...args], {
    encoding: "utf8",
    env: { ...process.env, ...env },
    maxBuffer: 256 * 1024 * 1024,
  })
  writeFileSync(join(out, file), text)
}
const copyDb = (from, to) => {
  for (const s of ["-wal", "-shm"]) rmSync(db(to) + s, { force: true })
  copyFileSync(db(from), db(to))
  copyFileSync(db(from.replace(/\.db$/, ".truth.json")), db(to.replace(/\.db$/, ".truth.json")))
}

step("01-ddl.txt", "schema.mjs", [])
step("02-gen.txt", "gen.mjs", [db("store.db"), scale])
step("03-queries.txt", "queries.mjs", [db("store.db")])
step("04-checks.json", "checks.mjs", [db("store.db")])
step("05-variant-build.txt", "variant.mjs", [db("store.db"), db("variant.db")])
step("06-variant-queries.txt", "queries.mjs", [db("variant.db")])
step("07-ancestry.json", "ancestry.mjs", [db("store.db")])
copyDb("store.db", "write-a.db")
copyDb("variant.db", "write-b.db")
step("08-write-a.txt", "write.mjs", [db("write-a.db")])
step("08-write-b.txt", "write.mjs", [db("write-b.db")])
step("09-noslash-store.txt", "noslash.mjs", [db("store.db")])
step("09-noslash-variant.txt", "noslash.mjs", [db("variant.db")])
step("10-small-gen.txt", "gen.mjs", [db("small.db"), "0.02"])
step("10-small-queries.txt", "queries.mjs", [db("small.db")])
step("11-extra.json", "extra.mjs", [db("store.db")])
step("13-counts.json", "counts.mjs", [db("store.db")])
step("13-counts-variant.json", "counts.mjs", [db("variant.db")])
console.error(`done: ${out}`)
