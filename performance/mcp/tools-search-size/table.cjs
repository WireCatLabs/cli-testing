const out = (text = "") => process.stdout.write(`${text}\n`)
const list = process.argv.slice(2)
out(
  "| CLI | server | cmds | query | top match | as is | per-schema $defs | top-only + $defs | entity name only | no output |",
)
out("|---|---|---|---|---|---|---|---|---|---|")
for (const f of list) {
  const j = require(`./${f}.json`)
  j.reductions.forEach((r, i) => {
    const q = j.queries[i]
    out(
      `| ${f} | ${j.server} | ${j.commands} | ${r.query} | ${q.matches[0]} | ${r.asIs} | ${r.perSchema} | ${r.perSchemaTop} | ${r.entityName} | ${r.noOutput} |`,
    )
  })
}
out()
out(
  "| CLI | declared entity outputs (largest 3, chars, as `outputOf` would give) | commands with entity / all | list-all chars |",
)
out("|---|---|---|---|")
for (const f of list) {
  const j = require(`./${f}.json`)
  const d = j.all
    .filter((c) => c.declared_output_chars)
    .sort((a, b) => b.declared_output_chars - a.declared_output_chars)
    .slice(0, 3)
    .map((c) => `${c.command} (${c.entity}) ${c.declared_output_chars}`)
    .join("; ")
  out(`| ${f} | ${d} | ${j.with_entity}/${j.commands} | ${j.list_all_chars} |`)
}
