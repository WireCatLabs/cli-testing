// Run one captured statement, or a variant of it, read-only; print time, rows, MB read and a hash of the ids.
// usage: node ab.mjs <file.full> <index> <variant> [--plan]
import { readFileSync } from "node:fs"
import { createHash } from "node:crypto"
import { DatabaseSync } from "node:sqlite"

const [file, index, variant, plan] = process.argv.slice(2)
const r = readFileSync(file, "utf8").trim().split("\n").map((l) => JSON.parse(l))[Number(index)]
let sql = r.sql
let params = r.params.map((v) => (typeof v === "string" && /^blob\d+$/.test(v) ? new Uint8Array(Number(v.slice(4))) : v))
const OUT = "EXISTS (SELECT 1 FROM messages o INDEXED BY messages_by_chat_id_outgoing_sender_identity_id WHERE o.chat_id = m.chat_id AND o.outgoing = 1 AND o.sender_identity_id IS m.sender_identity_id AND o.rowid = m.id)"
const keysOnly = (s) => s.replace(/,m\.sent_at DESC, ac\.provider.*$/s, "")
if (variant === "placed-scope-out") {
  sql = keysOnly(sql.replace("SELECT m.id AS id, f.rank AS relevance FROM d CROSS JOIN messages m ", "SELECT m.id AS id, f.rank IS NULL AS k0, coalesce((SELECT min(tier) FROM s WHERE s.id=m.id), 6) AS k1, f.rank AS k2 FROM d CROSS JOIN messages m INDEXED BY messages_by_id_scope ").replace("(m.outgoing = 1)", OUT))
  params = params.slice(0, -1)
}
if (variant === "placed-noscope") {
  sql = `${sql.slice(0, sql.indexOf(" SELECT m.id AS id, f.rank AS relevance FROM d CROSS JOIN"))} SELECT m.id AS id, f.rank IS NULL AS k0, coalesce((SELECT min(tier) FROM s WHERE s.id=m.id), 6) AS k1, f.rank AS k2 FROM d m LEFT JOIN f ON f.id=m.id ORDER BY f.rank IS NULL, coalesce((SELECT min(tier) FROM s WHERE s.id=m.id), 6),f.rank`
  params = params.slice(0, sql.split("?").length - 1)
}
if (variant === "email-people") sql = sql.replaceAll(/FROM \(SELECT id, account_id, email_thread_id AS chat_id(.*?)FROM emails\) r /gs, (all) => all.replace("FROM emails) r ", "FROM emails INDEXED BY emails_by_id_scope) r "))
const io = () => Number(readFileSync("/proc/self/io", "utf8").match(/^read_bytes: (\d+)/m)[1])
const db = new DatabaseSync("/home/leemour/.local/share/WireCat/wirecat.db", { readOnly: true })
db.exec("PRAGMA query_only=ON")
db.function("wc_time_limit", { varargs: true }, () => 1)
if (plan) for (const p of db.prepare(`EXPLAIN QUERY PLAN ${sql}`).all(...params)) if (/SEARCH|SCAN (m|o|emails|messages)\b/.test(p.detail)) console.log(`  ${p.id}\t${p.detail}`)
const a = io()
const t = performance.now()
const rows = db.prepare(sql).all(...params)
const ids = rows.map((x) => Number(x.id)).sort((x, y) => x - y)
console.log(`${variant}: ${(performance.now() - t).toFixed(0)} ms, ${rows.length} rows, ${((io() - a) / 1e6).toFixed(1)} MB, ids ${createHash("sha1").update(ids.join(",")).digest("hex").slice(0, 10)}`)
