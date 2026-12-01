// Write side on a loaded store: pages of 100 revisions with parents, files, word rows and generation, one transaction
// per page, all indexes and foreign keys on (the store's pragmas). Usage: node write.mjs <db copy> [pages=50]
import { open } from "./schema.mjs"

const DB = process.argv[2]
const PAGES = Number(process.argv[3] ?? 50)
const db = open(DB)
let seed = 99
const rnd = () => {
  seed = (seed * 16807) % 2147483647
  return (seed - 1) / 2147483646
}
const paths = db.prepare("SELECT DISTINCT path FROM code_revision_files WHERE repository_id = 1 LIMIT 20000").all().map((r) => r.path)
const hex = () => Array.from({ length: 40 }, () => "0123456789abcdef"[Math.floor(rnd() * 16)]).join("")

const rev = db.prepare(`INSERT INTO code_revisions (account_id, repository_id, external_id, author_identity_id, committer_identity_id,
  committed_at, authored_at, title, title_folded, body, normalized_text, files_count, files_state, generation, seen_at, created_at, updated_at)
  VALUES (1, 1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'complete', ?, 0, 0, 0)`)
const parent = db.prepare(`INSERT INTO code_revision_parents (revision_id, position, repository_id, parent_external_id, parent_id)
  VALUES (?, 0, 1, ?, ?)`)
const file = db.prepare(`INSERT INTO code_revision_files (revision_id, position, repository_id, path, status, additions, deletions,
  committed_at, author_identity_id) VALUES (?, ?, 1, ?, 'modified', 3, 1, ?, ?)`)
const words = db.prepare("INSERT INTO code_revision_words (rowid, normalized_text) VALUES (?, ?)")
const parentGen = db.prepare("SELECT id, generation FROM code_revisions WHERE repository_id = 1 AND external_id = ?")
let head = db.prepare("SELECT external_id FROM code_revisions WHERE repository_id = 1 ORDER BY id DESC LIMIT 1").get().external_id
let t = Date.UTC(2026, 11, 2)

let revs = 0
let files = 0
const start = process.hrtime.bigint()
for (let p = 0; p < PAGES; p++) {
  db.exec("BEGIN")
  for (let i = 0; i < 100; i++) {
    const sha = hex()
    const par = parentGen.get(head)
    t += 60_000
    const n = Math.max(1, Math.round(-Math.log(1 - rnd()) * 6.2))
    const text = `feat: synthetic change number ${revs} touches ${n} files`
    const id = rev.run(sha, 5, 5, t, t, text, text, null, text, n, Math.max(t, par.generation + 1)).lastInsertRowid
    parent.run(id, head, par.id)
    for (let k = 0; k < n; k++) file.run(id, k, paths[Math.floor(rnd() * paths.length)], t, 5)
    words.run(id, text)
    head = sha
    revs++
    files += n
  }
  db.exec("COMMIT")
}
const ms = Number(process.hrtime.bigint() - start) / 1e6
console.log(JSON.stringify({ db: DB, pages: PAGES, revisions: revs, files, ms: +ms.toFixed(0),
  usPerRevision: +((ms * 1000) / revs).toFixed(0), usPerFileRow: +((ms * 1000) / files).toFixed(1) }))
