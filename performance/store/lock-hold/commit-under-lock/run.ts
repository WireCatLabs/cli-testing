import { spawn } from "node:child_process"
import { mkdtempSync, readdirSync, readFileSync, rmdirSync, rmSync, writeFileSync } from "node:fs"
import { join } from "node:path"
import { DatabaseSync } from "node:sqlite"

// Which part of a COMMIT keeps another process from the write lock: the WAL sync, the automatic checkpoint, or both.
// Process A commits pages of rows; process B tries BEGIN IMMEDIATE every millisecond with no busy wait and records
// when it got the lock. Both log on one clock. Synthetic rows only, in a new folder under the first argument.
// Variant from the environment: SYNCHRONOUS=FULL|NORMAL, AUTOCHECKPOINT=<pages> (0 = off, explicit PASSIVE
// checkpoints after every CHECKPOINT_EVERY commits instead, timed apart), DISK_WRITER=1 runs a writer of 1 MB
// synced blocks on the same disk meanwhile, as other programs on the owner's machine do.
const role = process.argv[2]
const now = () => performance.timeOrigin + performance.now()

if (role === "probe") {
  const path = process.argv[3] as string
  const db = new DatabaseSync(path)
  db.exec("PRAGMA busy_timeout = 0")
  const got: number[] = []
  const stopAt = Number(process.argv[4])
  while (now() < stopAt) {
    try {
      db.exec("BEGIN IMMEDIATE")
      got.push(now())
      db.exec("ROLLBACK")
    } catch {}
    Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 1)
  }
  writeFileSync(`${path}.probe.json`, JSON.stringify(got))
  process.exit(0)
}

if (role === "disk") {
  const file = process.argv[3] as string
  const stopAt = Number(process.argv[4])
  const block = Buffer.alloc(1024 * 1024, 7)
  const { openSync, writeSync, fsyncSync, closeSync, ftruncateSync } = await import("node:fs")
  const fd = openSync(file, "w")
  for (let n = 0; now() < stopAt; n++) {
    writeSync(fd, block)
    fsyncSync(fd)
    if (n % 256 === 255) ftruncateSync(fd, 0)
  }
  closeSync(fd)
  process.exit(0)
}

const base = process.argv[2] as string
const SYNCHRONOUS = process.env.SYNCHRONOUS ?? "FULL"
const AUTOCHECKPOINT = Number(process.env.AUTOCHECKPOINT ?? 1000)
const CHECKPOINT_EVERY = Number(process.env.CHECKPOINT_EVERY ?? 40)
const COMMITS = Number(process.env.COMMITS ?? 400)
const ROWS = Number(process.env.ROWS ?? 100)
const folder = mkdtempSync(join(base, "commit-under-lock-"))
const path = join(folder, "store.db")
const db = new DatabaseSync(path)
db.exec(`PRAGMA busy_timeout = 5000; PRAGMA journal_mode = WAL; PRAGMA journal_size_limit = ${64 * 1024 * 1024};
  PRAGMA synchronous = ${SYNCHRONOUS}; PRAGMA wal_autocheckpoint = ${AUTOCHECKPOINT};
  CREATE TABLE rows (id INTEGER PRIMARY KEY, body BLOB NOT NULL)`)
const insert = db.prepare("INSERT INTO rows (body) VALUES (?)")
const body = new Uint8Array(1500).fill(3)

const runMs = COMMITS * 40 + 5_000
const stopAt = now() + runMs
const children = [spawn(process.execPath, [import.meta.filename, "probe", path, String(stopAt)])]
if (process.env.DISK_WRITER)
  children.push(spawn(process.execPath, [import.meta.filename, "disk", join(folder, "disk-load"), String(stopAt)]))
const probeDone = new Promise((resolve) => children[0]?.on("exit", resolve))
await new Promise((resolve) => setTimeout(resolve, 300))

type Commit = { began: number; bodyEnd: number; commitEnd: number; checkpointEnd?: number }
const commits: Commit[] = []
for (let n = 0; n < COMMITS; n++) {
  const began = now()
  db.exec("BEGIN IMMEDIATE")
  for (let r = 0; r < ROWS; r++) insert.run(body)
  const bodyEnd = now()
  db.exec("COMMIT")
  const commit: Commit = { began, bodyEnd, commitEnd: now() }
  if (AUTOCHECKPOINT === 0 && n % CHECKPOINT_EVERY === CHECKPOINT_EVERY - 1) {
    db.exec("PRAGMA wal_checkpoint(PASSIVE)")
    commit.checkpointEnd = now()
  }
  commits.push(commit)
  await new Promise((resolve) => setTimeout(resolve, 20))
}
await probeDone
for (const child of children.slice(1)) child.kill()
const got: number[] = JSON.parse(readFileSync(`${path}.probe.json`, "utf8"))

// For each commit: did the probe get the lock while the COMMIT call ran, and while the checkpoint after it ran?
const within = (from: number, to: number) => got.some((at) => at > from + 2 && at < to - 2)
const quantile = (values: number[], q: number) => {
  const sorted = [...values].sort((a, b) => a - b)
  return Number((sorted[Math.min(sorted.length - 1, Math.floor(q * sorted.length))] ?? 0).toFixed(1))
}
const commitMs = commits.map((c) => c.commitEnd - c.bodyEnd)
const long = commits.filter((c) => c.commitEnd - c.bodyEnd >= 20)
const checkpoints = commits.filter((c) => c.checkpointEnd !== undefined)
let longestGap = 0
for (let i = 1; i < got.length; i++) longestGap = Math.max(longestGap, (got[i] as number) - (got[i - 1] as number))
const result = {
  synchronous: SYNCHRONOUS,
  autocheckpoint: AUTOCHECKPOINT,
  diskWriter: Boolean(process.env.DISK_WRITER),
  commits: COMMITS,
  rowsPerCommit: ROWS,
  commitMs: { p50: quantile(commitMs, 0.5), p90: quantile(commitMs, 0.9), max: quantile(commitMs, 1) },
  commitsOver20ms: long.length,
  longCommitsWhereProbeGotLockInside: long.filter((c) => within(c.bodyEnd, c.commitEnd)).length,
  explicitCheckpoints: checkpoints.length,
  checkpointMs: checkpoints.length
    ? {
        p50: quantile(
          checkpoints.map((c) => (c.checkpointEnd as number) - c.commitEnd),
          0.5,
        ),
        max: quantile(
          checkpoints.map((c) => (c.checkpointEnd as number) - c.commitEnd),
          1,
        ),
      }
    : null,
  checkpointsOver20msWhereProbeGotLockInside: checkpoints.filter(
    (c) => (c.checkpointEnd as number) - c.commitEnd >= 20 && within(c.commitEnd, c.checkpointEnd as number),
  ).length,
  checkpointsOver20ms: checkpoints.filter((c) => (c.checkpointEnd as number) - c.commitEnd >= 20).length,
  probeLocks: got.length,
  probeLongestWaitMs: Number(longestGap.toFixed(1)),
}
process.stdout.write(`${JSON.stringify(result)}\n`)
db.close()
for (const file of readdirSync(folder)) rmSync(join(folder, file))
rmdirSync(folder)
