// Whether `search all` reads each query as a question (any word, `discover`), as searchAll decides it.
// node discover.mjs <queries.json>... > discover.json
import { readFileSync } from "node:fs"

const CORE = "/home/leemour/Projects/AI/cli-core-wt-merge-sources/dist"
const { questionLookup } = await import(`${CORE}/search/question-plan.js`)
const { plainQuery } = await import(`${CORE}/search/lucene/plain.js`)

const out = {}
for (const file of process.argv.slice(2))
  for (const { query } of JSON.parse(readFileSync(file, "utf8"))) {
    const text = plainQuery(query)
    out[query] = questionLookup(text) !== undefined
  }
process.stdout.write(JSON.stringify(out))
