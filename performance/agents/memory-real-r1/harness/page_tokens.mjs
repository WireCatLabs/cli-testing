// NEED-84 A: tokens of each page in a page pass, o200k_base (the GPT-5 family's encoding, as Codex reads it).
// node page_tokens.mjs <gpt-tokenizer dir> <pages dir> [<pages dir> ...]  → one line per dir: pages, total, mean
import { readdirSync, readFileSync } from "node:fs"
import { join } from "node:path"

const [tokenizer, ...dirs] = process.argv.slice(2)
const { encode } = await import(join(tokenizer, "esm/encoding/o200k_base.js"))
for (const dir of dirs) {
  const counts = readdirSync(dir)
    .filter((name) => /^[A-Za-z0-9]+\.json$/.test(name) && name !== "summary.json")
    .map((name) => JSON.parse(readFileSync(join(dir, name), "utf8")))
    .filter((page) => typeof page.stdout === "string")
    .map((page) => encode(page.stdout).length)
  const total = counts.reduce((a, b) => a + b, 0)
  process.stdout.write(
    `${dir}: pages ${counts.length}, tokens total ${total}, mean ${Math.round(total / counts.length)}\n`,
  )
}
