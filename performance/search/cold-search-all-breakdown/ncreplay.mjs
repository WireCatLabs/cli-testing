// namedChat's count by chat, replayed read-only with every messages account in place of the one it read.
// usage: node ncreplay.mjs <file.full> <index> <accounts.json>
import { readFileSync } from "node:fs"
import { DatabaseSync } from "node:sqlite"
const [file, index, accFile] = process.argv.slice(2)
const r = readFileSync(file, "utf8").trim().split("\n").map((l) => JSON.parse(l))[Number(index)]
const acc = JSON.parse(readFileSync(accFile, "utf8"))
const one = "(ac.provider=? AND ac.external_id=?)"
const sql = r.sql.replace(one, `(${Array.from({ length: acc.length / 2 }, () => "ac.provider=? AND ac.external_id=?").join(" OR ")})`)
const at = r.params.findIndex((v, i) => v === "notes" && r.params[i + 1] === "internal")
const params = [...r.params.slice(0, at), ...acc, ...r.params.slice(at + 2)]
const io = () => Number(readFileSync("/proc/self/io", "utf8").match(/^read_bytes: (\d+)/m)[1])
const db = new DatabaseSync("/home/leemour/.local/share/WireCat/wirecat.db", { readOnly: true })
db.exec("PRAGMA query_only=ON")
db.function("wc_time_limit", { varargs: true }, () => 1)
const a = io(), t = performance.now()
const groups = db.prepare(sql).all(...params).sort((x, y) => y.count - x.count)
const ms = performance.now() - t, mb = (io() - a) / 1e6
const total = groups.reduce((s, g) => s + g.count, 0)
const kind = db.prepare("SELECT c.kind FROM chats c JOIN accounts ac ON ac.id=c.account_id WHERE ac.provider=? AND ac.external_id=? AND c.external_id=?")
const dialogs = []
for (const g of groups) { if (dialogs.length === 2) break; if (g.id != null && kind.get(g.provider, g.account, g.id)?.kind === "dialog") dialogs.push(g.count) }
const [best, next] = dialogs
const candidate = best >= 3 && !(next && next * 2 > best) && best >= total * 0.05
console.log(`${ms.toFixed(0)} ms, ${mb.toFixed(1)} MB, ${groups.length} chats, ${total} hits, top dialogs ${dialogs.join("/")}, passes count gates: ${candidate}`)
