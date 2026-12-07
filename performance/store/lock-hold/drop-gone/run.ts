import { spawn } from "node:child_process"
import { mkdtempSync, readdirSync, readFileSync, rmdirSync, rmSync, statSync, writeFileSync } from "node:fs"
import { join, resolve } from "node:path"
import { DatabaseSync } from "node:sqlite"

// How long the embed step's sweep of gone messages holds the store's write lock on a large account, and how long a
// second process waits for the lock meanwhile. Synthetic rows only, in a new folder under the second argument.
// node run.ts <cli-core checkout with dist built> <folder on the disk to measure> [messages] [gone per 1,000]
const role = process.argv[2]
const now = () => performance.timeOrigin + performance.now()

if (role === "probe") {
  const [, , , path, stopFile, out] = process.argv as string[]
  const db = new DatabaseSync(path as string)
  db.exec("PRAGMA busy_timeout = 0")
  let last = now()
  let longest = 0
  let tries = 0
  const pause = new Int32Array(new SharedArrayBuffer(4))
  for (;;) {
    try {
      statSync(stopFile as string)
      break
    } catch {}
    tries += 1
    try {
      db.exec("BEGIN IMMEDIATE")
      db.exec("ROLLBACK")
      const at = now()
      longest = Math.max(longest, at - last)
      last = at
    } catch {}
    Atomics.wait(pause, 0, 0, 1)
  }
  longest = Math.max(longest, now() - last)
  writeFileSync(out as string, JSON.stringify({ longestWaitMs: Math.round(longest), tries }))
  process.exit(0)
}

const dist = join(resolve(process.argv[2] as string), "dist")
const base = resolve(process.argv[3] as string)
const MESSAGES = Number(process.argv[4] ?? 1_000_000)
const GONE_PER_1000 = Number(process.argv[5] ?? 10)
const STEP = 100_000
const account = { provider: "example", account: "invented-bench" }

const { openStore } = await import(join(dist, "store/store.js"))
const { openCache } = await import(join(dist, "store/open.js"))
const folder = mkdtempSync(join(base, "drop-gone-"))
const path = join(folder, "wirecat.db")

const seedMessage = (id: string, n: number) => ({
  id,
  chatId: "room",
  senderId: null,
  senderName: null,
  timestamp: new Date(Date.UTC(2026, 0, 1) + n * 1000).toISOString(),
  editedAt: null,
  text: `Invented message ${n} about the quarterly plan`,
  outgoing: false,
  attachments: [],
  replyTo: null,
  forwardedFrom: null,
  reactions: null,
})

const built = performance.now()
{
  const store = await openStore({ path })
  await store.accounts.saveAccount(account, { name: "Invented" })
  await store.messages.saveMessages(account, "room", [seedMessage("seed", 0)], { via: "bench" })
  const [seed] = await store.vectors.messagesToEmbed(account, { model: "invented-model", after: 0, limit: 1 })
  await store.vectors.saveMessageVectors(account, "invented-model", 4, [
    { messagePk: seed.messagePk, hash: "seed-hash", length: 10, occurredAt: 1, vector: new Float32Array(4) },
  ])
  await store.close()
}

// Copies of the seed row, its chunk and its vector, written in steps straight through SQLite: the store's own save
// would take hours for a million messages. The message triggers still run.
// Through the build's own open: the chunk and vector triggers need its vector extension.
const db = await openCache(path)
db.exec("PRAGMA synchronous = NORMAL; PRAGMA foreign_keys = OFF")
const columns = (table: string) =>
  db
    .prepare(`PRAGMA table_info(${table})`)
    .all()
    .map(({ name }) => String(name))
    .filter((name) => !["id"].includes(name))
const copy = (table: string, replace: Record<string, string>, from: string) => {
  const names = columns(table)
  return `INSERT INTO ${table} (${names.join(", ")}) SELECT ${names.map((name) => replace[name] ?? `s.${name}`).join(", ")} FROM ${from}`
}
db.exec(`CREATE TEMP TABLE numbers (value INTEGER PRIMARY KEY);
  WITH RECURSIVE n(value) AS (SELECT 1 UNION ALL SELECT value + 1 FROM n WHERE value < ${MESSAGES})
  INSERT INTO temp.numbers SELECT value FROM n`)
const seedId = Number(db.prepare("SELECT id FROM messages WHERE external_id = 'seed'").get()?.id)
for (let from = 1; from <= MESSAGES; from += STEP) {
  const to = Math.min(MESSAGES, from + STEP - 1)
  db.exec("BEGIN")
  db.exec(
    copy(
      "messages",
      {
        external_id: "'m' || n.value",
        text: "'Invented message ' || n.value || ' about the quarterly plan'",
        sent_at: "s.sent_at + n.value",
        normalized_text: "'invented message ' || n.value || ' about the quarterly plan'",
      },
      `messages s, temp.numbers n WHERE s.id = ${seedId} AND n.value BETWEEN ${from} AND ${to}`,
    ),
  )
  db.exec("COMMIT")
}
db.exec("DELETE FROM message_stems_pending; DELETE FROM mention_pending; DELETE FROM involvement_pending")
const seedChunk = Number(
  db.prepare("SELECT id FROM chunks WHERE chunkable_type = 'message' AND chunkable_id = ?").get(seedId)?.id,
)
for (let from = 1; from <= MESSAGES; from += STEP) {
  db.exec("BEGIN")
  db.exec(
    copy(
      "chunks",
      { chunkable_id: "m.id", content_hash: "'h' || m.id" },
      `chunks s, messages m WHERE s.id = ${seedChunk} AND m.external_id IN (SELECT 'm' || value FROM temp.numbers
        WHERE value BETWEEN ${from} AND ${Math.min(MESSAGES, from + STEP - 1)})`,
    ),
  )
  db.exec(
    copy(
      "embeddings",
      { content_hash: "'h' || m.id" },
      `embeddings s, messages m WHERE s.content_hash = 'seed-hash' AND m.external_id IN (SELECT 'm' || value
        FROM temp.numbers WHERE value BETWEEN ${from} AND ${Math.min(MESSAGES, from + STEP - 1)})`,
    ),
  )
  db.exec("COMMIT")
}
db.exec(`UPDATE messages SET deleted_at = 1 WHERE external_id LIKE 'm%' AND (id % 1000) < ${GONE_PER_1000}`)
db.exec("PRAGMA wal_checkpoint(TRUNCATE)")
const counts = {
  messages: Number(db.prepare("SELECT count(*) AS n FROM messages").get()?.n),
  chunks: Number(db.prepare("SELECT count(*) AS n FROM chunks").get()?.n),
  gone: Number(db.prepare("SELECT count(*) AS n FROM messages WHERE deleted_at IS NOT NULL").get()?.n),
}
db.close()
const buildSeconds = Math.round((performance.now() - built) / 1000)
const storeBytes = statSync(path).size

const stopFile = join(folder, "stop")
const probeFile = join(folder, "probe.json")
const probe = spawn(process.execPath, [import.meta.filename, "probe", path, stopFile, probeFile])
const probeDone = new Promise((done) => probe.on("exit", done))
await new Promise((done) => setTimeout(done, 500))

// Every write the sweep made, by the first caller frame the lock line names.
const holds: Record<string, number[]> = {}
const stderr = process.stderr.write.bind(process.stderr)
process.stderr.write = ((chunk: string | Uint8Array, ...rest: unknown[]) => {
  const line = String(chunk)
  const held = /^lock (\d+) ms commit.*: (\S+)/.exec(line)
  if (held) {
    const caller = String(held[2])
    holds[caller] = [...(holds[caller] ?? []), Number(held[1])]
    return true
  }
  return (stderr as (...args: unknown[]) => boolean)(chunk, ...rest)
}) as typeof process.stderr.write

process.env.WIRECAT_LOCK_SLOW_MS = "0"
const store = await openStore({ path })
const started = performance.now()
const dropped = await store.vectors.dropGoneMessages(account)
const sweepMs = Math.round(performance.now() - started)
await store.close()
writeFileSync(stopFile, "")
await probeDone
const probeResult = JSON.parse(readFileSync(probeFile, "utf8"))

const result = {
  cliCore: JSON.parse(readFileSync(join(dist, "..", "package.json"), "utf8")).version,
  messages: counts.messages,
  chunks: counts.chunks,
  goneMessages: counts.gone,
  storeMB: Math.round(storeBytes / 1024 / 1024),
  buildSeconds,
  dropped,
  sweepMs,
  writes: Object.fromEntries(
    Object.entries(holds).map(([caller, ms]) => [caller, { writes: ms.length, longestHoldMs: Math.max(...ms) }]),
  ),
  probeLongestWaitMs: probeResult.longestWaitMs,
}
process.stdout.write(`${JSON.stringify(result)}\n`)
for (const file of readdirSync(folder)) rmSync(join(folder, file))
rmdirSync(folder)
