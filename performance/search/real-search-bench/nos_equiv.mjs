// NEED-96 B (2026-12-17): cli-core's newestOfSame by title, before (3.22.10 dist) and after (the worktree's dist), on
// a documents-only extract of the owner's live store. Every titled document is an anchor, the window from its time to
// now, as the later lane asks. Prints counts and timings only: no title, no text.
//   node nos_equiv.mjs <extract.db> <old later.js> <new later.js>
import { DatabaseSync } from "node:sqlite"

const [db, oldPath, newPath] = process.argv.slice(2)
const database = new DatabaseSync(db, { readOnly: true })
const anchors = database
  .prepare(
    "SELECT d.id, d.title, coalesce(d.external_updated_at, d.updated_at) AS at FROM documents d WHERE d.title IS NOT NULL",
  )
  .all()
const now = Date.now()
const result = {}
const refs = {}
for (const [name, path] of [
  ["old", oldPath],
  ["new", newPath],
]) {
  const { laterIndexOver } = await import(path)
  const started = performance.now()
  const index = laterIndexOver(database)
  refs[name] = []
  for (const anchor of anchors)
    refs[name].push((await index.newestOfSame({ title: anchor.title, after: anchor.at, until: now }))?.ref ?? null)
  result[name] = { ms: Math.round(performance.now() - started), found: refs[name].filter(Boolean).length }
}
const differ = refs.old.filter((ref, n) => ref !== refs.new[n]).length
process.stdout.write(`${JSON.stringify({ anchors: anchors.length, ...result, differ })}\n`)
