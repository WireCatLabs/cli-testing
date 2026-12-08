// Two synthetic passage sets from the round-3 corpus (written from scratch, no real data):
// "short" like a Telegram message (60-250 characters), "long" like a conversation chunk (~500 characters).
import { mkdirSync, readFileSync, writeFileSync } from "node:fs"
import { join } from "node:path"

const [corpus, outDir, count = "300"] = process.argv.slice(2)
const rows = readFileSync(corpus, "utf8")
  .trim()
  .split("\n")
  .map((line) => JSON.parse(line))
let seed = 7
const random = () => {
  seed = (seed * 1103515245 + 12345) % 2 ** 31
  return seed / 2 ** 31
}
const shuffled = (list) =>
  list
    .map((item) => [random(), item])
    .sort((a, b) => a[0] - b[0])
    .map(([, item]) => item)

const short = shuffled(
  rows
    .map((row) => row.text?.replace(/\s+/g, " ").trim() ?? "")
    .filter((text) => text.length >= 60 && text.length <= 250),
).slice(0, Number(count))

const long = shuffled(
  rows
    .filter((row) => ["mail", "note", "document", "transcript"].includes(row.kind))
    .map((row) => row.text.replace(/\s+/g, " ").trim())
    .filter((text) => text.length >= 520)
    .map((text) => text.slice(0, text.lastIndexOf(" ", 500))),
).slice(0, Number(count))

mkdirSync(outDir, { recursive: true })
for (const [name, texts] of [
  ["short", short],
  ["long", long],
]) {
  const mean = Math.round(texts.reduce((sum, text) => sum + text.length, 0) / texts.length)
  writeFileSync(join(outDir, `${name}.json`), JSON.stringify({ texts }))
  process.stdout.write(`${name}: ${texts.length} texts, mean ${mean} characters\n`)
}
