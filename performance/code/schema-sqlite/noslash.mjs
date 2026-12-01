// path:src/auth (file or folder) with repository_id IN, as OR and as UNION, on a given db
import { open } from "./schema.mjs"
const db = open(process.argv[2])
const R = "1,2,3,4,5,6,7,8,9,10,11,12", T = Date.UTC(2026, 11, 1) - 90 * 86400000
const forms = {
  or: `SELECT DISTINCT revision_id FROM code_revision_files WHERE repository_id IN (${R}) AND (path = 'src/auth' OR (path >= 'src/auth/' AND path < 'src/auth0')) AND committed_at >= ${T}`,
  unionAll: `SELECT revision_id FROM code_revision_files WHERE repository_id IN (${R}) AND path = 'src/auth' AND committed_at >= ${T}
    UNION SELECT revision_id FROM code_revision_files WHERE repository_id IN (${R}) AND path >= 'src/auth/' AND path < 'src/auth0' AND committed_at >= ${T}`,
}
for (const [k, s] of Object.entries(forms)) {
  const st = db.prepare(s); st.all(); const t = []
  for (let i = 0; i < 5; i++) { const a = process.hrtime.bigint(); st.all(); t.push(Number(process.hrtime.bigint() - a) / 1e6) }
  console.log(k, "ms", t.sort((a, b) => a - b)[2].toFixed(1), "rows", st.all().length, db.prepare(`EXPLAIN QUERY PLAN ${s}`).all().map((r) => r.detail).join(" | "))
}
