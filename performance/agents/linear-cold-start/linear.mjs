// The built linear-cli against an in-memory Linear with synthetic rows: no account, no keyring, no network.
import { appendFileSync, readFileSync } from "node:fs"

const LINEAR = process.env.LINEAR_CLI ?? "/path/to/linear-cli"
const ROOT = import.meta.dirname
const LOG = process.env.COLD_LOG ?? `${ROOT}/commands.log`
appendFileSync(LOG, `${JSON.stringify(process.argv.slice(2))}\n`)
const { run } = await import(`${LINEAR}/dist/program.js`)
const { memoryKeyring } = await import(`${LINEAR}/node_modules/@wirecat/cli-base/dist/index.js`)
const rows = JSON.parse(readFileSync(`${ROOT}/rows.json`, "utf8"))
const one = (name, id) => rows[name].find((row) => [row.id, row.identifier, row.slugId, row.key2].includes(id))
const fetch = async (_url, init) => {
  const { query, variables = {} } = JSON.parse(init.body)
  const field = query.slice(query.indexOf("{") + 1).match(/(\w+)/)[1]
  const data =
    field === "viewer"
      ? rows.users[0]
      : field === "project"
        ? one("projects", variables.id)
        : field === "issue"
          ? one("issues", variables.id)
          : field === "document"
            ? one("documents", variables.id)
            : rows[field]
              ? { nodes: pick(field, variables), pageInfo: { hasNextPage: false, endCursor: null } }
              : undefined
  const body = data
    ? { data: { [field]: data } }
    : { errors: [{ message: "Entity not found", extensions: { code: "INVALID_INPUT", type: "invalid input" } }] }
  return new Response(JSON.stringify(body), {
    status: data ? 200 : 400,
    headers: { "content-type": "application/json" },
  })
}
const pick = (field, variables) => {
  const project = variables.filter?.project?.id?.eq ?? variables.id
  return field === "documents" && project ? rows.documents.filter((row) => row.project?.id === project) : rows[field]
}
process.exitCode = await run(process.argv.slice(2), {
  fetch,
  keyring: memoryKeyring({ "linear-cli:token:work": "fake0api0token" }),
})
