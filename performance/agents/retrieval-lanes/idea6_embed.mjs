// Runs inside the idea6.py jail: each question's meaning text, made as `search all` makes it (plainQuery, then
// messages-meaning's meaningText), embedded by the store's own local model through the build's code.
// Writes <out>/<qid>.json: the text embedded, the model and its vector key, the question's terms and stems, and the
// query vector.
//
//   node /opt/idea6/idea6_embed.mjs /out/<build>-embed
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs"

const CORE = "/opt/wcat/node_modules/@wirecat/cli-core/dist"
const PNPM = "/opt/wcat/node_modules/.pnpm"
const BASE_DIR = readdirSync(PNPM).find((name) => name.startsWith("@wirecat+cli-base@"))
const BASE = `${PNPM}/${BASE_DIR}/node_modules/@wirecat/cli-base`
const { CliError } = await import(`${BASE}/dist/bundle/index.js`).catch(() => ({ CliError: Error }))
const { parseLucene } = await import(`${BASE}/dist/bundle/query.js`)
const { plainQuery } = await import(`${CORE}/search/lucene/plain.js`)
const { meaningWords } = await import(`${CORE}/search/lucene/meaning-parts.js`)
const { validateFields } = await import(`${CORE}/search/lucene/registry.js`)
const { SEARCH_QUERY } = await import(`${CORE}/search/lucene/types.js`)
const { questionLookup, questionText, planQuestion } = await import(`${CORE}/search/question-plan.js`)
const { createStemmer, DEFAULT_STEMMERS } = await import(`${CORE}/search/stem.js`)
const { plainWords } = await import(`${CORE}/services/pictures.js`)
const { chosenTextModel } = await import(`${CORE}/embeddings/models.js`)
const { embeddingTarget } = await import(`${CORE}/services/embeddings-maintenance.js`)

// A copy of messages-meaning.js's own meaningText, which the module does not export.
const meaningText = (question) => {
  try {
    const text = questionLookup(question) === undefined ? question : questionText(question)
    const root = validateFields(parseLucene(text, { ...SEARCH_QUERY, defaultField: "text" })).root
    return meaningWords(root) || plainWords(question)
  } catch (error) {
    if (error instanceof CliError || error?.name === "CliError") return plainWords(question)
    throw error
  }
}

const out = process.argv[2]
mkdirSync(out, { recursive: true })
const questions = JSON.parse(readFileSync("/out/questions.json", "utf8"))
const stemmer = createStemmer(DEFAULT_STEMMERS)
const chosen = chosenTextModel(process.env)
const target = embeddingTarget({ env: process.env, messenger: { app: { command: "wcat" } } }, chosen.id)
process.stdout.write(`${JSON.stringify({ chosen, id: target.id, key: target.key, installed: target.installed })}\n`)
const embedder = await target.open()
try {
  for (const { qid, query } of questions) {
    const file = `${out}/${qid}.json`
    if (existsSync(file)) continue
    const text = meaningText(plainQuery(query))
    const [vector] = await embedder.embed([text], "query")
    // For the raw sqlite word and stem ranks: the question's content words as wcat's question plan takes them.
    const terms = planQuestion(questionText(plainQuery(query))).terms
    const stems = terms.map((term) => stemmer.phrases(term)).filter(Boolean)
    writeFileSync(
      file,
      JSON.stringify({ qid, text, terms, stems, model: target.id, key: target.key, vector: Array.from(vector) }),
    )
  }
} finally {
  await embedder.close()
}
process.stdout.write(`embedded ${questions.length}\n`)
