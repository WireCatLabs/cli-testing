import { spawn } from "node:child_process"
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs"
import { join } from "node:path"
import { DatabaseSync } from "node:sqlite"

// Does SQLite's automatic checkpoint, run inside the COMMIT call, keep another process from the write lock?
// A: builds a large WAL with autocheckpoint off, then sets wal_autocheckpoint=1000 and commits one tiny row (NORMAL),
// so that COMMIT runs a checkpoint of the whole WAL. B: writes a tiny row (BEGIN IMMEDIATE, INSERT, COMMIT) every ms,
// busy_timeout 0, and logs each success. Synthetic rows only.
const now = () => performance.timeOrigin + performance.now()
const sleep = (ms) => Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms)

if (process.argv[2] === "probe") {
  const [, , , path, stopAt, sync] = process.argv
  const db = new DatabaseSync(path)
  db.exec(`PRAGMA busy_timeout = 0; PRAGMA synchronous = ${sync}; PRAGMA wal_autocheckpoint = 0`)
  const insert = db.prepare("INSERT INTO probe (at) VALUES (?)")
  const got = []
  while (now() < Number(stopAt)) {
    const tried = now()
    try {
      db.exec("BEGIN IMMEDIATE")
      insert.run(tried)
      db.exec("COMMIT")
      got.push([tried, now()])
    } catch {
      try {
        db.exec("ROLLBACK")
      } catch {}
    }
    sleep(1)
  }
  writeFileSync(`${path}.probe.json`, JSON.stringify(got))
  process.exit(0)
}

const base = process.argv[2]
const WAL_MB = Number(process.env.WAL_MB ?? 200)
const PROBE_SYNC = process.env.PROBE_SYNC ?? "NORMAL"
const folder = mkdtempSync(join(base, "ckpt-"))
const path = join(folder, "store.db")
const db = new DatabaseSync(path)
db.exec(`PRAGMA busy_timeout = 5000; PRAGMA journal_mode = WAL; PRAGMA journal_size_limit = ${64 * 1024 * 1024};
  PRAGMA synchronous = NORMAL; PRAGMA wal_autocheckpoint = 0;
  CREATE TABLE rows (id INTEGER PRIMARY KEY, body BLOB NOT NULL); CREATE TABLE probe (id INTEGER PRIMARY KEY, at REAL)`)
const insert = db.prepare("INSERT INTO rows (body) VALUES (randomblob(4000))")
for (let mb = 0; mb < WAL_MB; mb += 4) {
  db.exec("BEGIN IMMEDIATE")
  for (let r = 0; r < 1000; r++) insert.run()
  db.exec("COMMIT")
}
const walPages = Object.values(db.prepare("PRAGMA wal_checkpoint(NOOP)").get() ?? {})
const stopAt = now() + 30_000
const probe = spawn(process.execPath, [import.meta.filename, "probe", path, String(stopAt), PROBE_SYNC], {
  stdio: "inherit",
})
const done = new Promise((resolve) => probe.on("exit", resolve))
sleep(500)
db.exec("PRAGMA wal_autocheckpoint = 1000")
db.exec("BEGIN IMMEDIATE")
db.exec("INSERT INTO rows (body) VALUES (x'00')")
const commitStart = now()
db.exec("COMMIT")
const commitEnd = now()
const after = Object.values(db.prepare("PRAGMA wal_checkpoint(NOOP)").get() ?? {})
await done
const got = JSON.parse(readFileSync(`${path}.probe.json`, "utf8"))
const inside = got.filter(([, at]) => at > commitStart && at < commitEnd)
let longest = 0
for (let i = 1; i < got.length; i++) longest = Math.max(longest, got[i][1] - got[i - 1][1])
const probeCommit = got.map(([a, b]) => b - a).sort((x, y) => x - y)
process.stdout.write(
  `${JSON.stringify({
    walMb: WAL_MB,
    probeSync: PROBE_SYNC,
    walBefore: walPages,
    walAfter: after,
    commitMs: Number((commitEnd - commitStart).toFixed(1)),
    probeWritesDuringCommit: inside.length,
    probeWrites: got.length,
    probeLongestGapMs: Number(longest.toFixed(1)),
    probeWriteMaxMs: Number(probeCommit.at(-1).toFixed(1)),
  })}\n`,
)
db.close()
rmSync(folder, { recursive: true })
