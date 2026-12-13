// Offline, step 1 of the synonym check: each question's content terms (idea8_translit.py's rule: not a stop flag, 2+
// letters) with their synonyms and stems from a cli-core build that holds the synonym dictionary (a local branch, never
// pushed). Reads the private embed files, writes one private JSON.
//
//   node idea9_terms.mjs <OUT folder> <embed folder> <cli-core dist folder>
import { chmodSync, readFileSync, writeFileSync } from "node:fs"

const [OUT, EMBEDS, CORE] = process.argv.slice(2)
const RESULT = `${OUT}/idea9-terms.json`
const { createStemmer } = await import(`${CORE}/search/stem.js`)
const { synonymsOf } = await import(`${CORE}/search/synonyms.js`)
const stemmer = createStemmer()
const questions = JSON.parse(readFileSync(`${OUT}/questions.json`, "utf8"))
const stop = JSON.parse(readFileSync(`${OUT}/stopflags.json`, "utf8"))
const rows = {}
for (const { qid } of questions) {
  const embed = JSON.parse(readFileSync(`${EMBEDS}/${qid}.json`, "utf8"))
  const terms = [...new Set(embed.terms)].filter((t) => !stop[t] && t.length >= 2)
  rows[qid] = terms.map((term) => {
    const synonyms = synonymsOf(term, stemmer)
    return { term, stem: stemmer.stemToken(term), synonyms, stems: synonyms.map((s) => stemmer.stemToken(s)) }
  })
}
writeFileSync(RESULT, JSON.stringify(rows, null, 1))
chmodSync(RESULT, 0o600)
process.stdout.write(`${Object.keys(rows).length} questions\n`)
