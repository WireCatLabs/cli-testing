// Proposed fixes applied to a copy of the store: child lists WITHOUT ROWID, UNIQUE release tag per repository.
// Usage: node variant.mjs <source db> <target db>
import { copyFileSync, rmSync } from "node:fs"
import { open } from "./schema.mjs"

const SRC = process.argv[2]
const DST = process.argv[3]
for (const s of ["", "-wal", "-shm"]) rmSync(DST + s, { force: true })
copyFileSync(SRC, DST)
copyFileSync(SRC.replace(/\.db$/, ".truth.json"), DST.replace(/\.db$/, ".truth.json"))
const db = open(DST)
db.exec("PRAGMA foreign_keys = OFF; PRAGMA cache_size = -1000000")

const CHILDREN = ["code_revision_files", "code_revision_parents", "code_change_files", "code_change_revisions"]
const t0 = Date.now()
db.exec("BEGIN")
for (const t of CHILDREN) {
  const { sql } = db.prepare("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = ?").get(t)
  const indexes = db.prepare("SELECT sql FROM sqlite_master WHERE type = 'index' AND tbl_name = ? AND sql IS NOT NULL").all(t)
  db.exec(sql.replace(`CREATE TABLE ${t}`, `CREATE TABLE ${t}_new`).replace(/\)\s*$/, ") WITHOUT ROWID"))
  db.exec(`INSERT INTO ${t}_new SELECT * FROM ${t} ORDER BY 1, 2`)
  db.exec(`DROP TABLE ${t}`)
  db.exec(`ALTER TABLE ${t}_new RENAME TO ${t}`)
  for (const { sql: i } of indexes) db.exec(i)
}
db.exec("DROP INDEX code_releases_by_tag")
db.exec("CREATE UNIQUE INDEX code_releases_by_tag ON code_releases (repository_id, tag_name)")
db.exec("COMMIT")
db.exec("PRAGMA foreign_keys = ON")
console.log({ rebuiltMs: Date.now() - t0, fkViolations: db.prepare("PRAGMA foreign_key_check").all().length })
db.exec("VACUUM")
db.close()
