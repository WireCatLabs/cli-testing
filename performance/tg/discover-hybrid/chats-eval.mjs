// Offline old-vs-new comparison of `discover chats` ranking on a COPY of discovery.db. No Telegram, no store.
// usage: node chats-eval.mjs <tg-cli worktree, built> <copy of discovery.db> <out dir> <account> <topics.json> [floor] [nearest]
// <account> is the tg account whose observations rank the chats, passed explicitly: the script never picks one.
// topics.json: [{ "topic": "...", "also": ["...", "..."] }], the topic and its extra words as `discover chats` takes them.
// The report holds chat names and descriptions: keep it private.
import { copyFileSync, mkdirSync, readFileSync, writeFileSync } from "node:fs"
import { join } from "node:path"
import { pathToFileURL } from "node:url"

const [worktree, source, out, account, topicsFile, floorArg, nearestArg] = process.argv.slice(2)
if (!account || !topicsFile) throw new Error("usage: chats-eval.mjs <worktree> <db copy> <out> <account> <topics.json>")
mkdirSync(out, { recursive: true })
const work = join(out, "work.db")
copyFileSync(source, work)
const imp = (p) => import(pathToFileURL(join(worktree, p)).href)
const { DiscoveryDb } = await imp("dist/discover/db.js")
const { rankChats, termsOf } = await imp("dist/discover/rank.js")
const { chatNearness, chatProfiles } = await imp("dist/discover/chat-meaning.js")
const { openMeetingEmbedder } = await import(
  pathToFileURL(join(worktree, "node_modules/@wirecat/cli-core/dist/bundle/index.js")).href
)

const topics = JSON.parse(readFileSync(topicsFile, "utf8"))
const floor = Number(floorArg ?? 0.85)
const nearest = Number(nearestArg ?? 30)
const db = await DiscoveryDb.open(work)
const profiles = chatProfiles(db)
const open = () => openMeetingEmbedder("e5-small", { env: process.env })
const row = (one, i) => ({
  rank: i + 1,
  chat: one.chat.username ? `@${one.chat.username}` : one.chat.telegramId,
  title: one.chat.title,
  description: one.chat.description?.slice(0, 200) ?? null,
  kind: one.chat.kind,
  members: one.chat.members,
  score: one.score,
  similarity: one.similarity ?? null,
  maybe_person: one.maybePerson,
  off_topic: one.offTopic,
  why: one.why,
})
const report = { floor, nearest, profiles: profiles.length, topics: [] }
for (const { topic, also } of topics) {
  const terms = termsOf(topic, also)
  const started = Date.now()
  const near = await chatNearness(db, terms, open, (line) => process.stderr.write(`${line}\n`))
  if ("unavailable" in near) throw new Error(near.unavailable)
  const values = [...near.cosine.values()].sort((a, b) => b - a)
  const pct = (p) => values[Math.min(values.length - 1, Math.floor(p * values.length))]
  const old = rankChats(db, account, terms)
  const fresh = rankChats(db, account, terms, { cosine: near.cosine, floor, nearest })
  const oldTop = old.slice(0, 20).map(row)
  const newTop = fresh.slice(0, 20).map(row)
  const oldIds = new Set(oldTop.map((one) => one.chat))
  const newIds = new Set(newTop.map((one) => one.chat))
  report.topics.push({
    topic,
    ms: Date.now() - started,
    cosine: { n: values.length, max: values[0], p01: pct(0.01), p05: pct(0.05), p10: pct(0.1), p50: pct(0.5) },
    aboveFloor: values.filter((v) => v >= floor).length,
    listedOld: old.length,
    listedNew: fresh.length,
    overlapTop20: [...newIds].filter((id) => oldIds.has(id)).length,
    meaningOnlyInTop20: newTop.filter((one) => one.why.length === 1 && one.why[0].startsWith("near in meaning")).length,
    old: oldTop,
    new: newTop,
  })
}
db.close()
writeFileSync(join(out, `chats-f${floor}-n${nearest}.json`), JSON.stringify(report, null, 2))
for (const [i, t] of report.topics.entries())
  process.stdout.write(
    `topic ${i + 1}: cos max ${t.cosine.max?.toFixed(3)} p1 ${t.cosine.p01?.toFixed(3)} p5 ${t.cosine.p05?.toFixed(3)} p50 ${t.cosine.p50?.toFixed(3)} ≥floor ${t.aboveFloor}/${t.cosine.n}; listed ${t.listedOld}→${t.listedNew}; top20 overlap ${t.overlapTop20}, meaning-only ${t.meaningOnlyInTop20}; ${t.ms} ms\n`,
  )
