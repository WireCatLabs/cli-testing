// Builds the before/after tables from measure-after.mjs output folders.
// node quality-table.mjs <out dir> <out dir with simulated keywords>
import { readdirSync, readFileSync } from "node:fs"

const [plain, keyed] = process.argv.slice(2)
const load = (dir) =>
  Object.fromEntries(
    readdirSync(dir)
      .filter((f) => f.endsWith(".json"))
      .map((f) => [f, JSON.parse(readFileSync(`${dir}/${f}`, "utf8"))]),
  )
const a = load(plain)
const k = keyed ? load(keyed) : {}
const mark = (x) => (x.top === undefined ? "n/a" : x.top ? "first" : x.found ? "shown" : "missing")
const lines = [
  "| CLI | query | right command | before (8 matches) | after (≤5) | after, with the keywords below | before chars | after chars |",
  "|---|---|---|---|---|---|---:|---:|",
]
const sizes = ["| CLI | no words, before | no words, after |", "|---|---:|---:|"]
const totals = { before: { top: 0, found: 0 }, after: { top: 0, found: 0 }, keyed: { top: 0, found: 0 }, judged: 0 }
for (const [file, run] of Object.entries(a)) {
  const keyedRows = k[file]?.rows ?? []
  for (const [i, r] of run.rows.entries()) {
    if (r.query === "(no words)") {
      sizes.push(`| ${run.cli} | ${r.before.chars} | ${r.after.chars} |`)
      continue
    }
    const kr = keyedRows[i]?.after ?? r.after
    if (r.right.length) {
      totals.judged++
      for (const [name, x] of [
        ["before", r.before],
        ["after", r.after],
        ["keyed", kr],
      ]) {
        totals[name].top += x.top ? 1 : 0
        totals[name].found += x.found ? 1 : 0
      }
    }
    lines.push(
      `| ${run.cli} | ${r.query} | ${r.right.join(" or ") || "none exists"} | ${mark(r.before)} | ${mark(r.after)} | ${mark(kr)} | ${r.before.chars} | ${r.after.chars} |`,
    )
  }
}
process.stdout.write(`${lines.join("\n")}\n`)
process.stdout.write("\n")
process.stdout.write(
  `Judged queries: ${totals.judged}. First: before ${totals.before.top}, after ${totals.after.top}, with keywords ${totals.keyed.top}. Shown: before ${totals.before.found}, after ${totals.after.found}, with keywords ${totals.keyed.found}.\n`,
)
process.stdout.write("\n")
process.stdout.write(`${sizes.join("\n")}\n`)
