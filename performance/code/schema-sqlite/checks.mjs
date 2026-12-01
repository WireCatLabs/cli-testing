// Correctness: path-prefix ranges, short-sha ranges, sha → change recall (Q8/Q9), release → changes recall (Q13).
// Usage: node checks.mjs <db>
import { readFileSync } from "node:fs"
import { open } from "./schema.mjs"

const DB = process.argv[2]
const db = open(DB)
const truth = JSON.parse(readFileSync(DB.replace(/\.db$/, ".truth.json"), "utf8"))
const next = (s) => s.slice(0, -1) + String.fromCharCode(s.charCodeAt(s.length - 1) + 1)

// 1. path ranges against a brute-force prefix test over every row of the repository
const all = db.prepare("SELECT rowid AS k, path FROM code_revision_files WHERE repository_id = 1").all()
const folders = ["src/auth/", "src/billing/", "docs/", "src/", "packages/core/src/"]
const deep = db.prepare("SELECT path FROM code_revision_files WHERE repository_id = 1 AND path LIKE '%/%/%/%/%' LIMIT 1 OFFSET 999").get().path
folders.push(`${deep.split("/").slice(0, 4).join("/")}/`)
const range = db.prepare("SELECT count(*) n FROM code_revision_files WHERE repository_id = 1 AND path >= ? AND path < ?")
const pathResults = folders.map((f) => {
  const brute = all.filter((r) => r.path.startsWith(f)).length
  const got = range.get(f, next(f)).n
  return { folder: f, range: got, brute, ok: got === brute }
})
// path:src/auth without a slash: the file and the folder, never src/auth.ts, src/auth-old/, src/auth0/
const noSlash = db.prepare(`SELECT count(*) n FROM code_revision_files WHERE repository_id = 1
  AND (path = 'src/auth' OR (path >= 'src/auth/' AND path < 'src/auth0'))`).get().n
const noSlashBrute = all.filter((r) => r.path === "src/auth" || r.path.startsWith("src/auth/")).length
const nearMiss = all.filter((r) => /^src\/(auth\.ts|auth-old\/|auth0\/)/.test(r.path)).length
pathResults.push({ folder: "src/auth (no slash)", range: noSlash, brute: noSlashBrute, ok: noSlash === noSlashBrute, nearMissRowsExcluded: nearMiss })

// 2. short sha ranges: 500 random revisions, 7-char prefix, lower and upper case input
const shas = db.prepare("SELECT repository_id r, external_id s FROM code_revisions ORDER BY (id * 7919) % 100003 LIMIT 500").all()
const shaRange = db.prepare("SELECT external_id FROM code_revisions WHERE repository_id = ? AND external_id >= ? AND external_id < ? LIMIT 3")
const byRepo = new Map()
for (const r of db.prepare("SELECT repository_id r, external_id s FROM code_revisions").iterate()) {
  if (!byRepo.has(r.r)) byRepo.set(r.r, [])
  byRepo.get(r.r).push(r.s)
}
let shaOk = 0
let ambiguous = 0
let upperMiss = 0
const lastChar = {}
for (const { r, s } of shas) {
  const p = s.slice(0, 7)
  const got = shaRange.all(r, p, next(p)).map((x) => x.external_id)
  const brute = byRepo.get(r).filter((x) => x.startsWith(p))
  if (got.length === Math.min(3, brute.length) && got.every((g) => brute.includes(g))) shaOk++
  if (brute.length > 1) ambiguous++
  const P = p.toUpperCase()
  if (P !== p && shaRange.all(r, P, next(P)).length === 0) upperMiss++
  lastChar[p.at(-1)] = (lastChar[p.at(-1)] ?? 0) + 1
}

// 3. Q8/Q9: a sha from git blame/log on main → the change that brought it, by the doc's two ways
const toChange = db.prepare(`SELECT c.number FROM code_change_revisions cr JOIN code_changes c ON c.id = cr.change_id
  WHERE cr.repository_id = ? AND cr.revision_external_id = ?
  UNION SELECT number FROM code_changes WHERE repository_id = ? AND merge_revision_external_id = ?`)
const recall = (list) => {
  let hit = 0
  for (const [repo, sha, number] of list) if (toChange.all(repo, sha, repo, sha).some((x) => x.number === number)) hit++
  return { total: list.length, found: hit, pct: +((100 * hit) / list.length).toFixed(1) }
}
const shaToChange = {
  squashCommit: recall(truth.squash),
  mergeCommitBranchCommit: recall(truth.mergeCommitBranch),
  rebasedCommitNotLast: recall(truth.rebasedMid),
}

// 4. Q13: release → changes, the doc's route vs merge revision vs both, against the seeded truth
const viaRevisions = db.prepare(`SELECT DISTINCT c.number FROM code_relations k
  JOIN code_change_revisions cr ON cr.revision_id = k.to_id JOIN code_changes c ON c.id = cr.change_id AND c.state = 'merged'
  WHERE k.from_type = 'code_release' AND k.from_id = ? AND k.kind = 'contains'`)
const viaMerge = db.prepare(`SELECT DISTINCT c.number FROM code_relations k JOIN code_revisions v ON v.id = k.to_id
  JOIN code_changes c ON c.repository_id = v.repository_id AND c.merge_revision_external_id = v.external_id
  WHERE k.from_type = 'code_release' AND k.from_id = ? AND k.kind = 'contains'`)
const releases = truth.releases.map(({ tag, releaseId, changes }) => {
  const want = new Set(changes)
  const a = new Set(viaRevisions.all(releaseId).map((x) => x.number))
  const b = new Set(viaMerge.all(releaseId).map((x) => x.number))
  const both = new Set([...a, ...b])
  const hits = (s) => [...want].filter((n) => s.has(n)).length
  const extra = (s) => [...s].filter((n) => !want.has(n)).length
  return { tag, truth: want.size, docRoute: hits(a), docExtra: extra(a), mergeRoute: hits(b), both: hits(both), bothExtra: extra(both) }
})

console.log(JSON.stringify({ pathResults, sha: { sampled: shas.length, ok: shaOk, ambiguous7: ambiguous, upperCaseInputMisses: upperMiss, lastChar },
  shaToChange, releases }, null, 2))
