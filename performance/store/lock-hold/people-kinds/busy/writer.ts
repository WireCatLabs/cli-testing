import { DatabaseSync } from "node:sqlite"

const [path, everyMs] = process.argv.slice(2) as [string, string]
const sql = new DatabaseSync(path)
sql.exec("PRAGMA busy_timeout = 5000")
let n = 0
setInterval(() => {
  sql
    .prepare("INSERT OR REPLACE INTO store_settings (key, value, at) VALUES ('synthetic.busy', ?, ?)")
    .run(String(n++), n)
}, Number(everyMs))
