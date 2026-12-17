// Runs cli-core's real `serve` command over a synthetic store with a stand-in messenger that delivers one new message
// every `everyMs`, and samples memory every 5 s. Writes a JSON line per sample to stdout and, with --snapshot, a V8
// heap snapshot at the end.
// usage: node --expose-gc serve.mjs <cli-core dist> <store path> <seconds> [everyMs=500] [--snapshot <file>]
import { appendFileSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs"
import { tmpdir } from "node:os"
import { join, resolve } from "node:path"
import { pathToFileURL } from "node:url"
import v8 from "node:v8"

const args = process.argv.slice(2)
const snapshotAt = args.indexOf("--snapshot")
const snapshot = snapshotAt >= 0 ? args.splice(snapshotAt, 2)[1] : undefined
const allocAt = args.indexOf("--alloc")
const alloc = allocAt >= 0 ? args.splice(allocAt, 2)[1] : undefined
// Every allocation, collected or not: serve churns, and what it frees again is what lifts the heap high-water mark.
const session = alloc ? new (await import("node:inspector")).Session() : undefined
const post = (method, params) =>
  new Promise((done, fail) => session.post(method, params, (error, result) => (error ? fail(error) : done(result))))
if (session) {
  session.connect()
  await post("HeapProfiler.startSampling", {
    samplingInterval: 32768,
    includeObjectsCollectedByMajorGC: true,
    includeObjectsCollectedByMinorGC: true,
  })
}
const [dist, path, secondsArg, everyArg = "500"] = args
const load = (file) => import(pathToFileURL(join(resolve(dist), file)).href)
const { run } = await load("cli/program.js")
const { settingsFor } = await load("cli/settings.js")
const { serveCommand } = await load("cli/messenger/serve-command.js")

const root = mkdtempSync(join(process.env.BENCH_TMP ?? tmpdir(), "serve-mem-"))
const env = {
  ...process.env,
  CHAT_PROFILE: "default",
  CHAT_STATE_DIR: join(root, "state"),
  CHAT_CONFIG_DIR: join(root, "config"),
  MESSAGING_STORE: resolve(path),
}
const app = { command: "chat", appName: "chat-cli", envPrefix: "CHAT", description: "bench", version: "1.0.0" }
const log = join(root, "serve.log")
process.stderr.write(`log ${log}\n`)
const stop = new AbortController()
let sent = 0
const CHATS = Number(process.env.BENCH_CHATS ?? 0)
const chat = (i) => ({
  id: String(1000 + i),
  title: `Chat 0-${i}`,
  kind: i % 3 === 0 ? "private" : "group",
  unreadCount: 0,
  lastMessageAt: new Date().toISOString(),
  participantsCount: 10,
})
const missed = (chatId, n) =>
  Array.from({ length: n }, (_, i) => ({
    id: String(9_000_000 + i),
    chatId,
    chatTitle: `Chat ${chatId}`,
    senderId: String(90_000 + i),
    senderName: `Late ${i}`,
    timestamp: new Date(Date.now() - (n - i) * 60_000).toISOString(),
    editedAt: null,
    text: `missed while down ${i} пропущено сообщение ${chatId}`,
    outgoing: false,
    attachments: [],
    replyTo: null,
    forwardedFrom: null,
    reactions: null,
  }))
const connect = async () => ({
  self: () => "500",
  ...(CHATS > 0
    ? {
        resolve: async (id) => chat(Number(id) - 1000),
        chats: async ({ offset, limit = 100 }) => {
          const items = Array.from({ length: Math.max(0, Math.min(limit, CHATS - offset)) }, (_, i) => chat(offset + i))
          return { items, hasMore: offset + items.length < CHATS }
        },
        history: async (chatId, { before }) => ({ items: before ? [] : missed(chatId, 30), hasMore: false }),
      }
    : {}),
  close: async () => {},
  watch: async (onEvent, stopped, onReady) => {
    onReady?.()
    const timer = setInterval(() => {
      sent++
      const chatId = String(1000 + (sent % 200))
      onEvent({
        event: "message",
        message: {
          id: String(10_000_000 + sent),
          chatId,
          chatTitle: `Chat ${chatId}`,
          senderId: "2001",
          senderName: "Synthetic",
          timestamp: new Date().toISOString(),
          editedAt: null,
          text: `live message ${sent} привет как дела встреча завтра ${sent.toString(36)}`,
          outgoing: false,
          attachments: [],
          replyTo: null,
          forwardedFrom: null,
          reactions: null,
        },
      })
    }, Number(everyArg))
    await new Promise((done) => stopped.addEventListener("abort", done, { once: true }))
    clearInterval(timer)
  },
})
const messenger = {
  app,
  provider: "chat",
  resolveSettings: settingsFor(app).resolveSettings,
  connect,
  chatArgument: "a chat",
}

const anonKb = () => {
  const text = readFileSync("/proc/self/smaps_rollup", "utf8")
  return Number(text.match(/^Anonymous:\s+(\d+)/m)?.[1] ?? 0)
}
const t0 = Date.now()
const sample = (label) => {
  const m = process.memoryUsage()
  const h = v8.getHeapStatistics()
  const mb = (n) => Math.round(n / 1048576)
  process.stdout.write(
    `${JSON.stringify({
      label,
      s: Math.round((Date.now() - t0) / 1000),
      sent,
      rss: mb(m.rss),
      anon: Math.round(anonKb() / 1024),
      heapUsed: mb(m.heapUsed),
      heapTotal: mb(m.heapTotal),
      external: mb(m.external),
      arrayBuffers: mb(m.arrayBuffers),
      malloced: mb(h.malloced_memory),
    })}\n`,
  )
}
globalThis.gc?.()
sample("start")
const timer = setInterval(() => sample("tick"), 5000)
setTimeout(() => stop.abort(), Number(secondsArg) * 1000)
const code = await run(
  ["serve", "--json"],
  { app, commands: () => [serveCommand(messenger)] },
  {
    startSyncDelayMs: 1000,
    streams: {
      data: (t) => appendFileSync(`${log}`, `summary ${t}\n`),
      diagnostic: (t) => appendFileSync(log, `${t}\n`),
      progress: () => {},
    },
    tty: false,
    env,
    signal: stop.signal,
  },
).catch((error) => {
  process.stderr.write(`${error?.stack ?? error}\n`)
  return 99
})
clearInterval(timer)
sample("stopped")
globalThis.gc?.()
sample("after-gc")
if (snapshot) v8.writeHeapSnapshot(snapshot)
if (session) writeFileSync(alloc, JSON.stringify((await post("HeapProfiler.stopSampling")).profile))
process.stderr.write(`serve exited ${code}\n`)
