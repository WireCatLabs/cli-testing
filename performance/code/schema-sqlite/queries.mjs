// Q1–Q19 as CODE.md describes them: EXPLAIN QUERY PLAN, flags, warm median of 5.
// Usage: node queries.mjs <db> [label]
import { readFileSync } from "node:fs"
import { open } from "./schema.mjs"

const DB = process.argv[2]
const db = open(DB)
const truth = JSON.parse(readFileSync(DB.replace(/\.db$/, ".truth.json"), "utf8"))
const NOW = Date.UTC(2026, 11, 1)
const DAY = 86_400_000
const ACCT1_REPOS = "1,2,3,4,5,6,7,8,9,10,11,12"
const one = (sql, ...p) => db.prepare(sql).get(...p)

const P = {
  now: NOW,
  m3: NOW - 90 * DAY,
  m6: NOW - 182 * DAY,
  wk: NOW - 7 * DAY,
  m30: NOW - 30 * DAY,
  me: 1,
}
const change = one(`SELECT id, number, repository_id FROM code_changes WHERE repository_id = 1 AND state = 'merged' ORDER BY id DESC LIMIT 1 OFFSET ${DB.includes("small") ? 50 : 500}`)
const sha = one(`SELECT external_id FROM code_revisions WHERE repository_id = 1 ORDER BY id DESC LIMIT 1 OFFSET ${DB.includes("small") ? 77 : 777}`).external_id
const rel = truth.releases[2] ?? one("SELECT tag_name AS tag FROM code_releases WHERE repository_id = 1 LIMIT 1")
const eng = one("SELECT value FROM mentions m JOIN code_changes c ON c.id = m.source_id WHERE c.state = 'open' LIMIT 1").value
const trackerItem = one("SELECT to_id FROM code_relations WHERE kind = 'closes' LIMIT 1").to_id

const FILE_RANGE = "path >= 'src/auth/' AND path < 'src/auth0'"

export const QUERIES = [
  { q: "Q1", note: "repo:, path range, 3 months, → revisions → change (2 ways) → closes", sql: `
WITH f AS (SELECT DISTINCT revision_id FROM code_revision_files
           WHERE repository_id = 1 AND ${FILE_RANGE} AND committed_at >= ${P.m3})
SELECT r.external_id, r.title, r.author_identity_id, r.committed_at, c.number, rel.target_external_ref
FROM f JOIN code_revisions r ON r.id = f.revision_id
LEFT JOIN code_changes c ON c.id = coalesce(
  (SELECT change_id FROM code_change_revisions cr WHERE cr.repository_id = r.repository_id AND cr.revision_external_id = r.external_id),
  (SELECT id FROM code_changes m WHERE m.repository_id = r.repository_id AND m.merge_revision_external_id = r.external_id))
LEFT JOIN code_relations rel ON rel.from_type = 'code_change' AND rel.from_id = c.id AND rel.kind = 'closes'
ORDER BY r.committed_at DESC LIMIT 100` },
  { q: "Q1-norepo", note: "same, repository_id IN (12 repos of account 1)", sql: `
WITH f AS (SELECT DISTINCT revision_id FROM code_revision_files
           WHERE repository_id IN (${ACCT1_REPOS}) AND ${FILE_RANGE} AND committed_at >= ${P.m3})
SELECT r.external_id, r.title, r.committed_at FROM f JOIN code_revisions r ON r.id = f.revision_id
ORDER BY r.committed_at DESC LIMIT 100` },
  { q: "Q1-noslash", note: "path:src/auth (file OR folder) with repo IN", sql: `
SELECT DISTINCT revision_id FROM code_revision_files
WHERE repository_id IN (${ACCT1_REPOS}) AND (path = 'src/auth' OR (${FILE_RANGE})) AND committed_at >= ${P.m3}` },
  { q: "Q2", note: "changes on the issue's paths, merged in 90 days before it, revert count", sql: `
SELECT c.id, c.number, c.merged_at,
  (SELECT count(*) FROM code_relations r WHERE r.to_type = 'code_change' AND r.to_id = c.id AND r.kind = 'reverts') AS reverts
FROM code_changes c
WHERE c.id IN (SELECT change_id FROM code_change_files WHERE repository_id = 1 AND path IN ('src/auth.ts', 'src/billing/invoice.ts'))
  AND c.merged_at < ${P.m3} AND c.merged_at >= ${P.m3 - 90 * DAY}
ORDER BY reverts DESC, c.merged_at DESC LIMIT 20` },
  { q: "Q3", note: "agents' changes this week by state", sql: `
SELECT agent, state, count(*) FROM code_changes
WHERE account_id = 1 AND agent IS NOT NULL AND external_created_at >= ${P.wk} GROUP BY agent, state` },
  { q: "Q3-rev", note: "agents' revisions this week", sql: `
SELECT agent, count(*) FROM code_revisions
WHERE account_id = 1 AND agent IS NOT NULL AND committed_at >= ${P.wk} GROUP BY agent` },
  { q: "Q4", note: "words over 5 corpora, 2,000-candidate cap each", sql: [
    "change", "review", "comment", "revision", "release"].map((w) =>
    `SELECT rowid, rank FROM code_${w}_words WHERE code_${w}_words MATCH 'auth session' ORDER BY rank LIMIT 2000`) },
  { q: "Q5", note: "one change's context: card, reviews, comments, revisions, relations, mentions", sql: [
    `SELECT * FROM code_changes WHERE repository_id = 1 AND number = ${change.number}`,
    `SELECT * FROM code_reviews WHERE change_id = ${change.id} ORDER BY submitted_at`,
    `SELECT * FROM code_comments WHERE commentable_type = 'code_change' AND commentable_id = ${change.id} ORDER BY external_created_at`,
    `SELECT * FROM code_change_revisions WHERE change_id = ${change.id} ORDER BY position`,
    `SELECT * FROM code_relations WHERE from_type = 'code_change' AND from_id = ${change.id}`,
    `SELECT * FROM code_relations WHERE to_type = 'code_change' AND to_id = ${change.id}`,
    `SELECT * FROM mentions WHERE target_type = 'code_change' AND target_id = ${change.id}`] },
  { q: "Q6", note: `mentions:${eng}, open changes`, sql: `
SELECT c.repository_id, c.number FROM mentions m JOIN code_changes c ON c.id = m.source_id
WHERE m.kind = 'tracker-key' AND m.value = '${eng}' AND m.source_type = 'code_change' AND c.state = 'open'` },
  { q: "Q7", note: "who knows src/billing/, recency-weighted, repo:", sql: `
SELECT author_identity_id, count(*) n, sum(1.0 / (1 + (${NOW} - committed_at) / (30.0 * ${DAY}))) w
FROM code_revision_files WHERE repository_id = 1 AND path >= 'src/billing/' AND path < 'src/billing0'
GROUP BY author_identity_id ORDER BY w DESC LIMIT 10` },
  { q: "Q7-norepo", note: "same, repository_id IN", sql: `
SELECT author_identity_id, count(*) n, sum(1.0 / (1 + (${NOW} - committed_at) / (30.0 * ${DAY}))) w
FROM code_revision_files WHERE repository_id IN (${ACCT1_REPOS}) AND path >= 'src/billing/' AND path < 'src/billing0'
GROUP BY author_identity_id ORDER BY w DESC LIMIT 10` },
  { q: "Q8/Q9", note: "short sha (7) → revision → change", sql: [
    `SELECT id, external_id FROM code_revisions WHERE repository_id = 1 AND external_id >= '${sha.slice(0, 7)}' AND external_id < '${sha.slice(0, 6)}${String.fromCharCode(sha.charCodeAt(6) + 1)}' LIMIT 2`,
    `SELECT change_id FROM code_change_revisions WHERE repository_id = 1 AND revision_external_id = '${sha}'
     UNION SELECT id FROM code_changes WHERE repository_id = 1 AND merge_revision_external_id = '${sha}'`] },
  { q: "Q8-norepo", note: "short sha without repo: repository_id IN", sql:
    `SELECT repository_id, id FROM code_revisions WHERE repository_id IN (${ACCT1_REPOS}) AND external_id >= '${sha.slice(0, 7)}' AND external_id < '${sha.slice(0, 6)}${String.fromCharCode(sha.charCodeAt(6) + 1)}' LIMIT 2` },
  { q: "Q10", note: "agent changes reverted within 7 days (change or merge revision)", sql: `
SELECT c.id FROM code_changes c
WHERE c.account_id = 1 AND c.agent IS NOT NULL AND c.external_created_at >= ${P.now - 365 * DAY} AND c.merged_at IS NOT NULL AND (
  EXISTS (SELECT 1 FROM code_relations r JOIN code_changes rc ON rc.id = r.from_id
          WHERE r.to_type = 'code_change' AND r.to_id = c.id AND r.kind = 'reverts' AND r.from_type = 'code_change'
            AND rc.external_created_at <= c.merged_at + 7 * ${DAY})
  OR EXISTS (SELECT 1 FROM code_revisions mr JOIN code_relations r ON r.to_type = 'code_revision' AND r.to_id = mr.id AND r.kind = 'reverts'
          WHERE mr.repository_id = c.repository_id AND mr.external_id = c.merge_revision_external_id))` },
  { q: "Q11", note: "latency, merged in 30 days, agents vs people", sql: `
SELECT agent IS NOT NULL AS by_agent, count(*), avg(first_review_at - external_created_at), avg(merged_at - external_created_at)
FROM code_changes WHERE account_id = 1 AND merged_at >= ${P.m30} GROUP BY by_agent` },
  { q: "Q12", note: "open changes waiting for my review", sql: `
SELECT c.repository_id, c.number FROM code_relations r JOIN code_changes c ON c.id = r.from_id
WHERE r.to_type = 'code_identity' AND r.to_id = ${P.me} AND r.kind = 'review-requested' AND r.deleted_at IS NULL
  AND r.from_type = 'code_change' AND c.state = 'open'` },
  { q: "Q13-doc", note: `release ${rel.tag}: contains → change_revisions_by_revision only (as the doc routes it)`, sql: `
SELECT DISTINCT c.number FROM code_releases rl
JOIN code_relations k ON k.from_type = 'code_release' AND k.from_id = rl.id AND k.kind = 'contains'
JOIN code_change_revisions cr ON cr.revision_id = k.to_id
JOIN code_changes c ON c.id = cr.change_id AND c.state = 'merged'
WHERE rl.repository_id = 1 AND rl.tag_name = '${rel.tag}'` },
  { q: "Q13-fixed", note: "same plus merge_revision_external_id", sql: `
SELECT DISTINCT c.number FROM code_releases rl
JOIN code_relations k ON k.from_type = 'code_release' AND k.from_id = rl.id AND k.kind = 'contains'
JOIN code_revisions v ON v.id = k.to_id
JOIN code_changes c ON c.repository_id = v.repository_id AND c.merge_revision_external_id = v.external_id
WHERE rl.repository_id = 1 AND rl.tag_name = '${rel.tag}'` },
  { q: "Q14", note: "hot files 6 months: by_time → files by PK, group by path", sql: `
SELECT f.path, count(*) n FROM code_revisions r JOIN code_revision_files f ON f.revision_id = r.id
WHERE r.repository_id = 1 AND r.committed_at >= ${P.m6} GROUP BY f.path ORDER BY n DESC LIMIT 20` },
  { q: "Q14-comments", note: "review comments per path, 6 months", sql: `
SELECT path, count(*) n FROM code_comments WHERE repository_id = 1 AND path IS NOT NULL AND external_created_at >= ${P.m6}
GROUP BY path ORDER BY n DESC LIMIT 20` },
  { q: "Q14-fix", note: "fix: commits per path, 6 months", sql: `
SELECT f.path, count(*) n FROM code_revisions r JOIN code_revision_files f ON f.revision_id = r.id
WHERE r.repository_id = 1 AND r.committed_at >= ${P.m6} AND r.title_folded LIKE 'fix%' GROUP BY f.path ORDER BY n DESC LIMIT 20` },
  { q: "Q15", note: "repo by name, latest release", sql: [
    `SELECT * FROM code_repositories WHERE account_id = 1 AND full_name_folded = 'org1/monorepo'`,
    `SELECT * FROM code_releases WHERE repository_id = 1 ORDER BY published_at DESC LIMIT 1`] },
  { q: "Q16", note: "closing change of a tracker item (rest is tracker)", sql: `
SELECT from_type, from_id FROM code_relations WHERE to_type = 'tracker_item' AND to_id = ${trackerItem} AND kind = 'closes'` },
  { q: "Q17", note: "phrase in review comments → change merge time", sql: `
SELECT k.id, k.url, c.number, c.merged_at FROM (SELECT rowid, rank FROM code_comment_words WHERE code_comment_words MATCH '"auth session"' ORDER BY rank LIMIT 20) w
JOIN code_comments k ON k.id = w.rowid JOIN code_changes c ON c.id = k.commentable_id AND k.commentable_type = 'code_change'` },
  { q: "Q18", note: "a board card's change by external id (rest is tracker)", sql: `
SELECT id FROM code_changes WHERE account_id = 1 AND external_id = '${7_000_000 + change.id}'` },
  { q: "Q19", note: "commits that changed README.md", sql: `
SELECT r.external_id, r.title, f.committed_at FROM code_revision_files f JOIN code_revisions r ON r.id = f.revision_id
WHERE f.repository_id = 1 AND f.path = 'README.md' ORDER BY f.committed_at DESC LIMIT 20` },
  { q: "Q1-alt-time", note: "time first: by_time → files by PK → path filter", sql: `
SELECT DISTINCT r.id FROM code_revisions r JOIN code_revision_files f ON f.revision_id = r.id
WHERE r.repository_id = 1 AND r.committed_at >= ${P.m3} AND f.path >= 'src/auth/' AND f.path < 'src/auth0'` },
]

const BIG = ["code_revision_files", "code_revisions", "code_changes", "code_comments", "code_change_files", "code_relations", "mentions"]
const flags = (plan) => {
  const out = []
  for (const d of plan) {
    const m = d.match(/^SCAN (\w+)(?! VIRTUAL)/)
    if (m && BIG.some((t) => d.startsWith(`SCAN ${t}`) || d.includes(`(${t})`))) out.push(d)
    else if (m && /SCAN \w+$/.test(d) && !/^SCAN (f|w|walk)\b/.test(d)) out.push(d)
    if (d.includes("TEMP B-TREE")) out.push(d)
  }
  return out
}
const median = (a) => a.sort((x, y) => x - y)[Math.floor(a.length / 2)]

const results = []
for (const { q, note, sql } of QUERIES) {
  const list = Array.isArray(sql) ? sql : [sql]
  const plan = list.flatMap((s) => db.prepare(`EXPLAIN QUERY PLAN ${s}`).all().map((r) => r.detail))
  const stmts = list.map((s) => db.prepare(s))
  let rows = 0
  for (const st of stmts) rows += st.all().length
  const times = []
  for (let i = 0; i < 5; i++) {
    const t = process.hrtime.bigint()
    for (const st of stmts) st.all()
    times.push(Number(process.hrtime.bigint() - t) / 1e6)
  }
  results.push({ q, note, ms: Number(median(times).toFixed(2)), rows, flags: flags(plan), plan })
}
for (const r of results) {
  console.log(`\n## ${r.q} — ${r.note}\nms=${r.ms} rows=${r.rows} flags=${JSON.stringify(r.flags)}`)
  for (const d of r.plan) console.log(`  ${d}`)
}
console.log("\n| Q | ms | rows | flags |")
for (const r of results) console.log(`| ${r.q} | ${r.ms} | ${r.rows} | ${r.flags.join("; ") || "-"} |`)
