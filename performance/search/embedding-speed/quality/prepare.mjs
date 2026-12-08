// Synthetic inputs from the round-3 corpus (written from scratch, no real data):
//   quality.json  1,000 passages (500 of 60-250 characters, 500 cut at ~500) for cosine against the full model
//   chunks.json   a search slice: every dev key record plus 2,000 others, cut into ~1,200-character chunks
//   queries.json  the 51 dev questions with their key records
import { mkdirSync, readFileSync, writeFileSync } from "node:fs"
import { join } from "node:path"

const [data, outDir] = process.argv.slice(2)
const rows = readFileSync(join(data, "corpus/1x/corpus.jsonl"), "utf8")
  .trim()
  .split("\n")
  .map((line) => JSON.parse(line))
  .filter((row) => row.text?.trim())
let seed = 11
const random = () => {
  seed = (seed * 1103515245 + 12345) % 2 ** 31
  return seed / 2 ** 31
}
const shuffled = (list) =>
  list
    .map((item) => [random(), item])
    .sort((a, b) => a[0] - b[0])
    .map(([, item]) => item)
const flat = (text) => text.replace(/\s+/g, " ").trim()

const short = shuffled(rows.map((row) => flat(row.text)).filter((text) => text.length >= 60 && text.length <= 250))
const long = shuffled(
  rows
    .map((row) => flat(row.text))
    .filter((text) => text.length >= 520)
    .map((text) => text.slice(0, text.lastIndexOf(" ", 500))),
)
const quality = [...short.slice(0, 500), ...long.slice(0, 500)]

const questions = JSON.parse(readFileSync(join(data, "questions/dev/questions.json"), "utf8"))
const keys = new Map(
  JSON.parse(readFileSync(join(data, "questions/dev/key.json"), "utf8")).map((key) => [key.question_id, key.sources]),
)
const queries = questions
  .filter((question) => keys.get(question.id)?.length)
  .map((question) => ({ id: question.id, text: question.text, sources: keys.get(question.id) }))
const wanted = new Set(queries.flatMap((query) => query.sources))
const slice = [
  ...rows.filter((row) => wanted.has(row.id)),
  ...shuffled(rows.filter((row) => !wanted.has(row.id))).slice(0, 2000),
]
const chunks = slice.flatMap((row) => {
  const text = row.text.trim()
  const parts = []
  for (let at = 0; at < text.length; at += 1200) parts.push({ record: row.id, text: text.slice(at, at + 1200) })
  return parts
})

mkdirSync(outDir, { recursive: true })
writeFileSync(join(outDir, "quality.json"), JSON.stringify({ texts: quality }))
writeFileSync(
  join(outDir, "chunks.json"),
  JSON.stringify({ texts: chunks.map((chunk) => chunk.text), records: chunks.map((chunk) => chunk.record) }),
)
writeFileSync(join(outDir, "queries.json"), JSON.stringify({ texts: queries.map((query) => query.text), queries }))
process.stdout.write(
  `quality ${quality.length}, slice ${slice.length} records (${wanted.size} keys found ${slice.filter((row) => wanted.has(row.id)).length}), chunks ${chunks.length}, queries ${queries.length}\n`,
)
