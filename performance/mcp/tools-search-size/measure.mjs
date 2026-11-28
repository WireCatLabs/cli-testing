import { writeFileSync } from "node:fs"
import { pathToFileURL } from "node:url"

const [cliDir, programFile, mode, outFile, ...queries] = process.argv.slice(2)
const server = mode.replace("-entity", "")
const withEntity = mode === "messenger" || mode.endsWith("-entity")
const nm = `${cliDir}/node_modules/@wirecat`
const imp = (p) => import(pathToFileURL(p).href)
const { createProgram } = await imp(`${cliDir}/dist/${programFile}`)
const { describeProgram } = await imp(`${nm}/cli-base/dist/commands/index.js`)
const { toolsFromCommands } = await imp(`${nm}/cli-core/dist/mcp/agent.js`)
const { search, outputOf } = await imp(`${nm}/cli-core/dist/mcp/surface.js`)
const { answerSchema, listOf } = await imp(`${nm}/cli-core/dist/cli/envelope.js`)

import { realpathSync } from "node:fs"

const out = (text = "") => process.stdout.write(`${text}\n`)
const coreReal = realpathSync(`${nm}/cli-core`)
const { toJsonSchema } = await imp(`${coreReal}/../../@valibot/to-json-schema/dist/index.mjs`)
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
const ANSWER = answerSchema()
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
      ...(server !== "messenger" && one.keywords ? { keywords: one.keywords } : {}),
      ...(server === "app" ? aliasesOf(program, one.path) : {}),
      ...(withEntity && one.output ? { output: outputOf(one.output) } : {}),
      declared: one.output,
    },
  ]),
)
const len = (x) => JSON.stringify(x).length
const countKey = (node, key) => {
  let n = 0
  const walk = (x) => {
    if (Array.isArray(x)) x.forEach(walk)
    else if (x && typeof x === "object") {
      for (const [k, v] of Object.entries(x)) {
        if (k === key) n++
        walk(v)
      }
    }
  }
  walk(node)
  return n
}
const dupes = (node) => {
  const seen = new Map()
  const walk = (x) => {
    if (x && typeof x === "object") {
      const s = JSON.stringify(x)
      if (s.length > 400) seen.set(s, (seen.get(s) ?? 0) + 1)
      ;(Array.isArray(x) ? x : Object.values(x)).forEach((c) => {
        walk(c)
      })
    }
  }
  walk(node)
  let wasted = 0
  for (const [s, n] of seen) if (n > 1) wasted += s.length * (n - 1)
  return wasted
}
const answer = (query) => {
  const found = search(commands, query)
  const items = found.slice(0, 8).map(([command, one]) => ({
    command,
    title: one.title,
    description: one.description,
    writes: one.writes,
    availability: { available: true },
    arguments: toJsonSchema(one.input),
    output: toJsonSchema(one.output ?? ANSWER),
  }))
  const { next: _n, ...list } = listOf("x_tools_search", { items, limit: 8, has_more: found.length > items.length })
  const body = { ...list, meta: { run_id: "00000000-0000-0000-0000-000000000000", duration_ms: 3, complete: true } }
  const s = JSON.stringify(body)
  return {
    query,
    chars: s.length,
    matches: items.map((i) => i.command),
    args_chars: items.reduce((a, i) => a + len(i.arguments), 0),
    output_chars: items.reduce((a, i) => a + len(i.output), 0),
    desc_chars: items.reduce((a, i) => a + i.description.length, 0),
    top_output_chars: items[0] ? len(items[0].output) : 0,
  }
}
const dedupe = (root, min = 200) => {
  const defs = {}
  let doc = structuredClone(root)
  let i = 0
  for (;;) {
    const counts = new Map()
    const walk = (x, top) => {
      if (x && typeof x === "object") {
        if (!top) {
          const s = JSON.stringify(x)
          if (s.length >= min) counts.set(s, (counts.get(s) ?? 0) + 1)
        }
        ;(Array.isArray(x) ? x : Object.values(x)).forEach((c) => {
          walk(c, false)
        })
      }
    }
    walk(doc, true)
    let best = null
    for (const [s, n] of counts)
      if (n > 1 && (!best || s.length * (n - 1) > best[0].length * (best[1] - 1))) best = [s, n]
    if (!best) break
    const name = `d${i++}`
    defs[name] = JSON.parse(best[0])
    const ref = JSON.stringify({ $ref: `#/$defs/${name}` })
    doc = JSON.parse(JSON.stringify(doc).split(best[0]).join(ref))
    for (const k of Object.keys(defs))
      if (k !== name) defs[k] = JSON.parse(JSON.stringify(defs[k]).split(best[0]).join(ref))
  }
  return { ...doc, $defs: defs }
}
const variants = (query) => {
  const found = search(commands, query).slice(0, 8)
  const base = (withOut) =>
    found.map(([command, one], i) => ({
      command,
      title: one.title,
      description: one.description,
      writes: one.writes,
      availability: { available: true },
      arguments: toJsonSchema(one.input),
      ...(withOut(i, one) ? { output: toJsonSchema(one.output ?? ANSWER) } : {}),
    }))
  const wrap = (items, extra = {}) =>
    JSON.stringify({
      items,
      page: { mode: "page", limit: 8, has_more: true },
      ...extra,
      meta: { run_id: "00000000-0000-0000-0000-000000000000", duration_ms: 3, complete: true },
    }).length
  const all = base(() => true)
  const asIs = wrap(all)
  const deduped = wrap(dedupe({ items: all }).items, { $defs: dedupe({ items: all }).$defs })
  const topOnly = base((i) => i === 0)
  const topOnlyLen = wrap(topOnly)
  const topDedup = dedupe({ items: topOnly })
  const topDedupLen = wrap(topDedup.items, { $defs: topDedup.$defs })
  const none = wrap(base(() => false))
  const perSchema = wrap(all.map((it) => ({ ...it, output: dedupe(it.output) })))
  const perSchemaTop = wrap(topOnly.map((it) => (it.output ? { ...it, output: dedupe(it.output) } : it)))
  const item0 = all[0]
    ? {
        item: len(all[0]),
        output: len(all[0].output),
        args: len(all[0].arguments),
        outStd: len(toJsonSchema(found[0][1].output ?? ANSWER)),
      }
    : null
  const entityOnly = wrap(
    found.map(([command, one]) => ({
      command,
      title: one.title,
      description: one.description,
      writes: one.writes,
      availability: { available: true },
      arguments: toJsonSchema(one.input),
      ...(one.declared ? { answers: one.declared.entity + (one.declared.view ? `.${one.declared.view}` : "") } : {}),
    })),
  )
  return {
    query,
    asIs,
    perSchema,
    perSchemaTop,
    item0,
    deduped,
    topOnly: topOnlyLen,
    topDedup: topDedupLen,
    entityName: entityOnly,
    noOutput: none,
  }
}
const perCommand = Object.entries(commands)
  .map(([command, one]) => {
    const out = toJsonSchema(one.output ?? ANSWER)
    const args = toJsonSchema(one.input)
    const declaredOut = one.declared ? len(toJsonSchema(outputOf(one.declared), { errorMode: "ignore" })) : null
    return {
      declared_output_chars: declaredOut,
      command,
      writes: one.writes,
      entity: one.declared ? `${one.declared.entity}${one.declared.view ? `.${one.declared.view}` : ""}` : null,
      output_chars: len(out),
      args_chars: len(args),
      out_descriptions: countKey(out, "description"),
      out_dupe_chars: dupes(out),
      desc_chars: one.description.length,
    }
  })
  .sort((a, b) => b.output_chars - a.output_chars)
const listAll = JSON.stringify({
  items: Object.entries(commands).map(([command, one]) => ({
    command,
    title: one.title,
    writes: one.writes,
    availability: { available: true },
  })),
}).length
const red = queries.map(variants)
const result = {
  reductions: red,
  cli: cliDir,
  server,
  commands: perCommand.length,
  with_entity: perCommand.filter((c) => c.entity).length,
  list_all_chars: listAll,
  queries: queries.map(answer),
  largest: perCommand.slice(0, 8),
  all: perCommand,
}
writeFileSync(outFile, JSON.stringify(result, null, 1))
out(JSON.stringify(red))
out(
  JSON.stringify({
    cli: cliDir.split("/").pop(),
    server,
    commands: result.commands,
    with_entity: result.with_entity,
    list_all_chars: listAll,
    queries: result.queries.map((q) => ({
      q: q.query,
      chars: q.chars,
      out: q.output_chars,
      args: q.args_chars,
      top: q.matches[0],
      topOut: q.top_output_chars,
    })),
    largest: result.largest
      .slice(0, 4)
      .map((c) => [c.command, c.output_chars, c.entity, c.out_descriptions, c.out_dupe_chars]),
  }),
)
process.exit(0)
