// Calls GitHub with the test token and prints status and GitHub's own message only. The token never leaves the process.
//   node probe.mjs <path> [<path> ...]
import { spawnSync } from "node:child_process"

const lookup = spawnSync("secret-tool", ["lookup", "service", "github-cli-live", "account", "live"], {
  encoding: "utf8",
})
if (lookup.status !== 0 || !lookup.stdout) throw new Error("no keyring entry")
const token = lookup.stdout.trim()

for (const path of process.argv.slice(2)) {
  const res = await fetch(`https://api.github.com${path}`, {
    headers: { authorization: `Bearer ${token}`, accept: "application/vnd.github+json", "user-agent": "probe" },
  })
  const body = await res.text()
  let msg = ""
  try {
    const j = JSON.parse(body)
    msg = Array.isArray(j) ? `array(${j.length})` : (j.message ?? `keys:${Object.keys(j).slice(0, 6).join(",")}`)
    if (j.errors) msg += ` errors:${JSON.stringify(j.errors).slice(0, 300)}`
  } catch {
    msg = body.slice(0, 120)
  }
  process.stdout.write(`${res.status} ${path} :: ${msg}\n`)
}
