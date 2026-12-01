// Row counts, table sizes (dbstat), the vector-size arithmetic and Q17 with and without CROSS JOIN, read-only.
// Usage: node counts.mjs <db>
import { DatabaseSync } from "node:sqlite"

const db = new DatabaseSync(process.argv[2], { readOnly: true })
const one = (sql) => db.prepare(sql).get()

const rows = {
  revisions: one("SELECT count(*) n FROM code_revisions").n,
  revisionFiles: one("SELECT count(*) n FROM code_revision_files").n,
  changes: one("SELECT count(*) n FROM code_changes").n,
  reviews: one("SELECT count(*) n FROM code_reviews").n,
  reviewsWithBody: one("SELECT count(*) n FROM code_reviews WHERE body IS NOT NULL AND body != ''").n,
  comments: one("SELECT count(*) n FROM code_comments").n,
  lineComments: one("SELECT count(*) n FROM code_comments WHERE path IS NOT NULL").n,
  releases: one("SELECT count(*) n FROM code_releases").n,
  containsRelations: one("SELECT count(*) n FROM code_relations WHERE kind = 'contains'").n,
}

const MB = 1048576
const sizes = db
  .prepare("SELECT name, round(sum(pgsize) / 1048576.0, 1) mb FROM dbstat GROUP BY name HAVING mb >= 1 ORDER BY mb DESC")
  .all()
const totalMb = one("SELECT sum(pgsize) b FROM dbstat").b / MB
const wordsMb = one("SELECT sum(pgsize) b FROM dbstat WHERE name LIKE 'code_%_words%'").b / MB
const fileTreesMb =
  one(`SELECT sum(pgsize) b FROM dbstat WHERE name IN (SELECT name FROM sqlite_master WHERE tbl_name = 'code_revision_files')
    OR name = 'code_revision_files'`).b / MB

// One chunk per text row is the design's assumption (CODE.md, open question 6); 384 dims is the e5-small size.
const texts = rows.revisions + rows.changes + rows.reviewsWithBody + rows.comments + rows.releases
const vectorMb = (n, dims) => +((n * dims * 4) / 1e6).toFixed(0)
const vectors = {
  texts,
  mb384: vectorMb(texts, 384),
  mb768: vectorMb(texts, 768),
  revisionsMb384: vectorMb(rows.revisions, 384),
  revisionsShare: +((100 * rows.revisions) / texts).toFixed(0),
}

const median = (a) => a.sort((x, y) => x - y)[Math.floor(a.length / 2)]
const time = (sql) => {
  const st = db.prepare(sql)
  const n = st.all().length
  const t = []
  for (let i = 0; i < 5; i++) {
    const s = process.hrtime.bigint()
    st.all()
    t.push(Number(process.hrtime.bigint() - s) / 1e6)
  }
  return { ms: +median(t).toFixed(2), rows: n, plan: db.prepare(`EXPLAIN QUERY PLAN ${sql}`).all().map((r) => r.detail) }
}
const HITS = `(SELECT rowid, rank FROM code_comment_words WHERE code_comment_words MATCH '"auth session"' ORDER BY rank LIMIT 20) w`
const q17 = {
  join: time(`SELECT k.id, c.number FROM ${HITS} JOIN code_comments k ON k.id = w.rowid
    JOIN code_changes c ON c.id = k.commentable_id AND k.commentable_type = 'code_change'`),
  crossJoin: time(`SELECT k.id, c.number FROM ${HITS} CROSS JOIN code_comments k ON k.id = w.rowid
    JOIN code_changes c ON c.id = k.commentable_id AND k.commentable_type = 'code_change'`),
}

console.log(
  JSON.stringify(
    {
      sqlite: one("SELECT sqlite_version() v").v,
      rows,
      totalMb: +totalMb.toFixed(1),
      wordIndexesMb: +wordsMb.toFixed(1),
      revisionFilesWithIndexesMb: +fileTreesMb.toFixed(1),
      revisionFilesMbPerMillionRows: +((fileTreesMb * 1e6) / rows.revisionFiles).toFixed(0),
      vectors,
      q17,
      sizes,
    },
    null,
    1,
  ),
)
