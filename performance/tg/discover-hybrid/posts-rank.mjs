// Builds the 5 rankings per query and the blind labelling pool. usage: node posts-rank.mjs <work dir>
// The work dir holds discovery.db (a copy), e5-small.{bin,json} and embeddinggemma.{bin,json} from posts-embed.mjs,
// and words<N>.json per query (N from 1, in the order of the queries file), each the output of
// `tg <profile> discover messages "<query>" --offline --all --json`.
// Methods: words, e5, gemma, hybrid-e5, hybrid-gemma (RRF k=60 of word rank and cosine rank, fixed before labelling).
// Every list is deduplicated by tg's textKey and limited to candidate chats, as rankPosts is.
// pool.txt and rankings.json hold post texts and post ids: keep them private.
import { createHash } from "node:crypto"
import { readFileSync, writeFileSync } from "node:fs"
import { join } from "node:path"
import { DatabaseSync } from "node:sqlite"

const work = process.argv[2]
const TOP = 15
const db = new DatabaseSync(join(work, "discovery.db"), { readOnly: true })
const posts = db
  .prepare(`SELECT p.id, p.post_id, p.text, c.username, c.telegram_id FROM posts p JOIN chats c ON c.id = p.chat_id
            WHERE c.status = 'candidate'`)
  .all()
const byId = new Map(posts.map((p) => [p.id, p]))
const byRef = new Map(posts.map((p) => [`${p.username ? `@${p.username}` : p.telegram_id}/${p.post_id}`, p.id]))
const textKey = (t) => t.toLowerCase().replace(/\s+/g, " ").trim().slice(0, 200)

const load = (m) => {
  const meta = JSON.parse(readFileSync(join(work, `${m}.json`), "utf8"))
  const buf = readFileSync(join(work, `${m}.bin`))
  const all = new Float32Array(buf.buffer, buf.byteOffset, buf.length / 4)
  const vec = (i) => all.subarray(i * meta.dims, (i + 1) * meta.dims)
  return { meta, vec }
}
const models = { e5: load("e5-small"), gemma: load("embeddinggemma") }
const dot = (a, b) => a.reduce((s, x, i) => s + x * b[i], 0)

const dedup = (ids) => {
  const seen = new Set()
  return ids.filter((id) => {
    const k = textKey(byId.get(id).text)
    if (seen.has(k)) return false
    seen.add(k)
    return true
  })
}
const rankings = []
for (const [q, query] of models.e5.meta.queries.entries()) {
  const words = JSON.parse(readFileSync(join(work, `words${q + 1}.json`), "utf8")).items.map((it) => {
    const id = byRef.get(`${it.chat}/${it.post_id}`)
    if (id === undefined) throw new Error(`unmapped ${it.chat}/${it.post_id}`)
    return id
  })
  const cos = {}
  const lists = { words: dedup(words) }
  for (const [name, { meta, vec }] of Object.entries(models)) {
    const qv = vec(meta.ids.length + q)
    cos[name] = new Map(meta.ids.map((id, i) => [id, dot(vec(i), qv)]))
    lists[name] = dedup([...cos[name].entries()].sort((a, b) => b[1] - a[1]).map(([id]) => id))
  }
  // Joined by textKey: the copy rankPosts keeps and the copy with the best cosine can be different rows.
  const key = (id) => textKey(byId.get(id).text)
  const wordRank = new Map(lists.words.map((id, i) => [key(id), i + 1]))
  for (const name of Object.keys(models)) {
    const cosRank = new Map(lists[name].map((id, i) => [id, i + 1]))
    const rrf = (id) => 1 / (60 + cosRank.get(id)) + (wordRank.has(key(id)) ? 1 / (60 + wordRank.get(key(id))) : 0)
    lists[`hybrid-${name}`] = dedup([...cosRank.keys()].sort((a, b) => rrf(b) - rrf(a)))
  }
  rankings.push({
    query,
    wordsFound: words.length,
    lists: Object.fromEntries(Object.entries(lists).map(([k, v]) => [k, v.slice(0, TOP)])),
  })
}
writeFileSync(join(work, "rankings.json"), JSON.stringify(rankings))

// Blind pool: one item per textKey, a hashed id, sorted by that id, text only: no query, method, score or rank.
const pool = new Map()
for (const r of rankings)
  for (const ids of Object.values(r.lists))
    for (const id of ids) {
      const k = textKey(byId.get(id).text)
      if (!pool.has(k))
        pool.set(k, {
          pid: createHash("sha1").update(`salt-7f3${k}`).digest("hex").slice(0, 8),
          text: byId.get(id).text,
        })
    }
const items = [...pool.values()].sort((a, b) => a.pid.localeCompare(b.pid))
writeFileSync(
  join(work, "pool.txt"),
  items.map((it) => `### ${it.pid}\n${it.text.slice(0, 900).replace(/\n+/g, " ")}\n`).join("\n"),
)
process.stdout.write(`pool ${items.length}\n`)
