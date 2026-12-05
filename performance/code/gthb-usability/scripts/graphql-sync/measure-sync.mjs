// Measures gthb's first sync of one public repository: wall time, GitHub requests (REST core and GraphQL points, from
// the token's rate_limit before and after) and how many runs until `complete: true`.
// The test token (keyring `service github-cli-live account live`) stays in this process and reaches gthb on stdin.
// Credentials go to a file inside WORK; the owner's keyring and store are never touched.
//   node measure-sync.mjs <label> <path to gthb.js> <owner/repo> <max runs>
import { spawnSync } from "node:child_process"
import { appendFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs"

const [label, cli, repo, maxRunsText] = process.argv.slice(2)
if (!label || !cli || !repo) throw new Error("usage: node measure-sync.mjs <label> <gthb.js> <owner/repo> <max runs>")
const maxRuns = Number(maxRunsText ?? "1")
const ROOT = process.env.MEASURE_ROOT ?? `${process.cwd()}/measure`
const WORK = `${ROOT}/${label}-${repo.replace("/", "_")}`
const CSV = `${ROOT}/runs.csv`
if (existsSync(WORK)) throw new Error(`${WORK} exists: a measurement starts from an empty store`)
mkdirSync(`${WORK}/home`, { recursive: true })
if (!existsSync(CSV))
  writeFileSync(
    CSV,
    "label,repo,run,seconds,exit,complete,changes_saved,core_used,graphql_used,rest_requests,graphql_requests,time\n",
  )
process.stdout.write(`csv: ${CSV}\n`)

const env = {
  PATH: process.env.PATH,
  HOME: `${WORK}/home`,
  GTHB_CONFIG_DIR: `${WORK}/config`,
  GTHB_STATE_DIR: `${WORK}/state`,
  GTHB_CACHE_DIR: `${WORK}/cache`,
  GTHB_DATA_DIR: `${WORK}/data`,
  MESSAGING_STORE: `${WORK}/wirecat.db`,
  XDG_CONFIG_HOME: `${WORK}/home/.config`,
  XDG_DATA_HOME: `${WORK}/home/.local/share`,
  XDG_STATE_HOME: `${WORK}/home/.local/state`,
  XDG_CACHE_HOME: `${WORK}/home/.cache`,
  GTHB_NO_UPDATE_CHECK: "1",
  NO_COLOR: "1",
  DBUS_SESSION_BUS_ADDRESS: "disabled:",
}
const PRELOAD = new URL("./count-fetch.mjs", import.meta.url).pathname
const gthb = (args, input, fetchLog) => {
  const runEnv = fetchLog ? { ...env, FETCH_LOG: fetchLog, NODE_OPTIONS: `--import=${PRELOAD}` } : env
  const ran = spawnSync("node", [cli, "ux", ...args], { env: runEnv, input, encoding: "utf8", maxBuffer: 1 << 28 })
  return { code: ran.status, out: ran.stdout, err: ran.stderr.replace(/github_pat_\w+/g, "[token]") }
}

const lookup = spawnSync("secret-tool", ["lookup", "service", "github-cli-live", "account", "live"], {
  encoding: "utf8",
})
if (lookup.status !== 0 || !lookup.stdout) throw new Error("no keyring entry service github-cli-live account live")
const owner = repo.split("/")[0]
const started = gthb(
  ["session", "start", "--owner", owner, "--credential-storage", "file", "--json"],
  lookup.stdout.trim(),
)
if (started.code !== 0) throw new Error(`session start: ${started.err.slice(0, 400)}`)
const added = gthb(["repos", "add", repo, "--json"])
if (added.code !== 0) throw new Error(`repos add: ${added.err.slice(0, 400)}`)

const used = () => {
  const ran = gthb(["api", "rate-limit-get", "--json"])
  const body = JSON.parse(ran.out)
  const resources = (body.item ?? body).resources
  return { core: resources.core.used, graphql: resources.graphql.used, coreLeft: resources.core.remaining }
}

for (let run = 1; run <= maxRuns; run++) {
  const before = used()
  if (before.coreLeft < 1500) throw new Error(`only ${before.coreLeft} core requests left: stopping`)
  const startedAt = Date.now()
  const fetchLog = `${WORK}/fetch-${run}.log`
  writeFileSync(fetchLog, "")
  const ran = gthb(["sync", "--json"], undefined, fetchLog)
  const seconds = ((Date.now() - startedAt) / 1000).toFixed(1)
  const lines = readFileSync(fetchLog, "utf8").split("\n").filter(Boolean)
  const graphqlRequests = lines.filter((line) => line.includes(" /graphql ")).length
  const restRequests = lines.length - graphqlRequests
  const after = used()
  writeFileSync(`${WORK}/sync-${run}.json`, ran.out)
  writeFileSync(`${WORK}/sync-${run}.err`, ran.err)
  let code = {}
  try {
    code = JSON.parse(ran.out).item?.documents?.code ?? {}
  } catch {}
  const saved = (code.synced ?? []).filter((one) => one.stream === "changes").reduce((sum, one) => sum + one.saved, 0)
  const row = [
    label,
    repo,
    run,
    seconds,
    ran.code,
    code.complete === true,
    saved,
    after.core - before.core,
    after.graphql - before.graphql,
    restRequests,
    graphqlRequests,
    new Date().toISOString(),
  ].join(",")
  appendFileSync(CSV, `${row}\n`)
  process.stdout.write(`${row}\n`)
  if (code.complete === true) break
}
