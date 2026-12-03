// Signs gthb in for the usability study with the test token (keyring `service github-cli-live account live`), the
// way bin/live does: the token stays in this process and reaches gthb on stdin only. Credentials go to a file inside
// WORK, so the owner's keyring and store are never touched.
//   node signin.mjs <owner>
import { spawnSync } from "node:child_process"
import { mkdirSync } from "node:fs"

const WORK = process.env.UX_WORK ?? `${process.cwd()}/gthb-home`
const CLI = process.env.GTHB_JS ?? "gthb.js"
const owner = process.argv[2]
if (!owner) throw new Error("usage: node signin.mjs <owner>")

const lookup = spawnSync("secret-tool", ["lookup", "service", "github-cli-live", "account", "live"], {
  encoding: "utf8",
})
if (lookup.status !== 0 || !lookup.stdout) throw new Error("no keyring entry service github-cli-live account live")

mkdirSync(`${WORK}/home`, { recursive: true })
const env = {
  PATH: process.env.PATH,
  HOME: `${WORK}/home`,
  GTHB_CONFIG_DIR: `${WORK}/config`,
  GTHB_STATE_DIR: `${WORK}/state`,
  GTHB_CACHE_DIR: `${WORK}/cache`,
  MESSAGING_STORE: `${WORK}/wirecat.db`,
  DBUS_SESSION_BUS_ADDRESS: "disabled:",
}
const started = spawnSync(
  "node",
  [CLI, "ux", "session", "start", "--owner", owner, "--credential-storage", "file", "--json"],
  { env, input: lookup.stdout.trim(), encoding: "utf8" },
)
process.stdout.write(started.stdout.replace(/github_pat_\w+/g, "[token]"))
process.stderr.write(started.stderr.replace(/github_pat_\w+/g, "[token]"))
process.exit(started.status ?? 1)
