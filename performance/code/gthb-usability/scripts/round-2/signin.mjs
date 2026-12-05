// Signs gthb in inside the moved folder $UX_WORK/w. The token stays in this process and reaches gthb on stdin only.
//   node signin.mjs <profile> <owner> gh|keyring
// `keyring` reads the fine-grained test token (keyring `service github-cli-live account live`); `gh` is refused by
// gthb because `gh auth token` is a classic or OAuth token.
import { spawnSync } from "node:child_process"
import { mkdirSync } from "node:fs"

const L = process.env.UX_WORK ?? process.cwd()
const W = `${L}/w`
const CLI = process.env.GTHB_JS ?? "gthb.js"
const [profile, owner, source] = process.argv.slice(2)
if (!profile || !owner || !source) throw new Error("usage: node signin.mjs <profile> <owner> gh|keyring")

const lookup =
  source === "gh"
    ? spawnSync("gh", ["auth", "token"], { encoding: "utf8" })
    : spawnSync("secret-tool", ["lookup", "service", "github-cli-live", "account", "live"], { encoding: "utf8" })
if (lookup.status !== 0 || !lookup.stdout) throw new Error(`no token from ${source}`)
const token = lookup.stdout.trim()

mkdirSync(`${W}/home`, { recursive: true })
const env = {
  PATH: process.env.PATH,
  HOME: `${W}/home`,
  GTHB_CONFIG_DIR: `${W}/config`,
  GTHB_STATE_DIR: `${W}/state`,
  GTHB_CACHE_DIR: `${W}/cache`,
  GTHB_DATA_DIR: `${W}/data`,
  MESSAGING_STORE: `${W}/wirecat.db`,
  XDG_CONFIG_HOME: `${W}/home/.config`,
  XDG_DATA_HOME: `${W}/home/.local/share`,
  XDG_STATE_HOME: `${W}/home/.local/state`,
  XDG_CACHE_HOME: `${W}/home/.cache`,
  GTHB_NO_UPDATE_CHECK: "1",
  NO_COLOR: "1",
  DBUS_SESSION_BUS_ADDRESS: "disabled:",
}
const started = spawnSync(
  "node",
  [CLI, profile, "session", "start", "--owner", owner, "--credential-storage", "file", "--json"],
  { env, input: token, encoding: "utf8" },
)
const mask = (s) =>
  s
    .split(token)
    .join("[token]")
    .replace(/(gh[pousr]_|github_pat_)\w+/g, "[token]")
process.stdout.write(mask(started.stdout))
process.stderr.write(mask(started.stderr))
process.exit(started.status ?? 1)
