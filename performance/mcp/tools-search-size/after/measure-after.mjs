// Replays one CLI's tools_search offline: "before" is the 8-match answer with output schemas (cli-core <= 3.1),
// "after" is cli-core's own searchAnswer from the branch build. Usage:
// node measure-after.mjs <cli dir> <core dir> <queries.json> <out.json> [extra-keywords.json]
// queries.json maps a checkout's folder name to its program file, server kind and [query, right commands] pairs.
// extra-keywords.json maps "<folder>/<command>" to keywords to add, to simulate a CLI adding them.
import { readFileSync, realpathSync, writeFileSync } from "node:fs"
import { pathToFileURL } from "node:url"

const [cliDir, coreDir, specFile, outFile, extraFile] = process.argv.slice(2)
const name = cliDir.split("/").pop()
const spec = JSON.parse(readFileSync(specFile, "utf8"))[name]
const { program: programFile, server } = spec
const extra = extraFile ? JSON.parse(readFileSync(extraFile, "utf8")) : {}
const imp = (p) => import(pathToFileURL(p).href)
const nm = `${cliDir}/node_modules/@wirecat`
const { createProgram } = await imp(`${cliDir}/dist/${programFile}`)
const { describeProgram } = await imp(`${nm}/cli-base/dist/commands/index.js`)
const { toolsFromCommands } = await imp(`${nm}/cli-core/dist/mcp/agent.js`)
const old = await imp(`${nm}/cli-core/dist/mcp/surface.js`)
const { answerSchema, listOf } = await imp(`${nm}/cli-core/dist/cli/envelope.js`)
const { toJsonSchema } = await imp(`${realpathSync(`${nm}/cli-core`)}/../../@valibot/to-json-schema/dist/index.mjs`)
const branch = await imp(`${coreDir}/dist/mcp/surface.js`)

let program
try {
  program = createProgram()
} catch {
  program = createProgram({})
}
const tools = toolsFromCommands(describeProgram(program), {
  exclude: [["bot"], ["mcp"]],
  offline: true,
  levels: {},
  includeUnavailable: true,
})
const aliasesOf = (root, path) => {
  let at = root
  for (const name of path) at = at?.commands.find((c) => c.name() === name)
  const a = at?.aliases() ?? []
  return a.length ? { aliases: a } : {}
}
const commands = Object.fromEntries(
  tools.map((one) => [
    one.command,
    {
      title: one.title,
      description: one.description,
      writes: one.writes,
      input: one.input,
      availability: () => ({ available: true, level: "allow" }),
      ...(server !== "messenger" && (one.keywords || extra[`${name}/${one.command}`])
        ? { keywords: [...(one.keywords ?? []), ...(extra[`${name}/${one.command}`] ?? [])] }
        : {}),
      ...(server === "app" ? aliasesOf(program, one.path) : {}),
      ...(server === "messenger" && one.output ? { output: old.outputOf(one.output) } : {}),
      ...(one.output ? { answers: branch.answersOf(one.output) } : {}),
      run: async () => ({ content: [] }),
    },
  ]),
)
const meta = { run_id: "20261129T000000Z-process-000000", duration_ms: 3, complete: true }
const ANSWER = answerSchema()
const before = (query) => {
  const found = old.search(commands, query)
  const items = query
    ? found.slice(0, 8).map(([command, one]) => ({
        command,
        title: one.title,
        description: one.description,
        writes: one.writes,
        availability: { available: true },
        arguments: toJsonSchema(one.input),
        output: toJsonSchema(one.output ?? ANSWER),
      }))
    : found.map(([command, one]) => ({
        command,
        title: one.title,
        writes: one.writes,
        availability: { available: true },
      }))
  const { next: _n, ...list } = listOf("x_tools_search", { items, limit: Math.max(items.length, 8), has_more: false })
  return { chars: JSON.stringify({ ...list, meta }).length, matches: items.slice(0, 8).map((i) => i.command) }
}
const after = (query) => {
  const body = branch.searchAnswer(commands, "x", { query })
  return {
    chars: JSON.stringify({ ...body, meta }).length,
    matches: body.items.map((i) => i.command ?? `<${i.group}>`),
  }
}
const judged = (matches, right) =>
  right.length ? { top: right.includes(matches[0]), found: matches.some((m) => right.includes(m)) } : null
const rows = [["", []], ...spec.queries].map(([query, right]) => {
  const [b, a] = [before(query), after(query)]
  return {
    query: query || "(no words)",
    right,
    before: { ...b, ...judged(b.matches, right) },
    after: { ...a, ...judged(a.matches, right) },
  }
})
writeFileSync(outFile, JSON.stringify({ cli: name, server, commands: tools.length, rows }, null, 1))
const mark = (x) => (x.top === undefined ? "n/a" : `${x.top ? "top" : x.found ? "in" : "miss"}`)
for (const r of rows)
  process.stdout.write(
    `| ${name} | ${r.query} | ${r.before.chars} | ${r.after.chars} | ${mark(r.before)} | ${mark(r.after)} | ${r.after.matches.slice(0, 5).join(", ")} |\n`,
  )
process.exit(0)
