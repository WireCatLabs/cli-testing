// Drives github-mcp-server (local docker, stdio, GITHUB_READ_ONLY=1, default toolsets). The token comes from
// `gh auth token` into this process and reaches the container as an env var; it is never printed.
//   node mcp.mjs <tag> <calls.json | -list>
// calls.json: [{"name": "...", "arguments": {...}}]; one row per call goes to $UX_WORK/mcp-log.csv.
import { execFileSync, spawn } from "node:child_process"
import { appendFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs"

const L = process.env.UX_WORK ?? process.cwd()
const OUT = `${L}/out-mcp`
const CSV = `${L}/mcp-log.csv`
mkdirSync(OUT, { recursive: true })
if (!existsSync(CSV)) appendFileSync(CSV, "tag,tool,seconds,bytes,is_error\n")

const [tag, spec] = process.argv.slice(2)
const calls = spec === "-list" ? [] : JSON.parse(readFileSync(spec, "utf8"))
const env = { ...process.env, GITHUB_PERSONAL_ACCESS_TOKEN: execFileSync("gh", ["auth", "token"]).toString().trim() }
const args = ["run", "-i", "--rm", "-e", "GITHUB_PERSONAL_ACCESS_TOKEN", "-e", "GITHUB_READ_ONLY=1"]
args.push("ghcr.io/github/github-mcp-server", "stdio")

const t0 = Date.now()
const child = spawn("docker", args, { env, stdio: ["pipe", "pipe", "pipe"] })
let buf = ""
const pending = new Map()
child.stdout.on("data", (d) => {
  buf += d
  for (let i = buf.indexOf("\n"); i >= 0; i = buf.indexOf("\n")) {
    const line = buf.slice(0, i)
    buf = buf.slice(i + 1)
    if (!line.trim()) continue
    const msg = JSON.parse(line)
    if (msg.id && pending.has(msg.id)) {
      pending.get(msg.id)(msg)
      pending.delete(msg.id)
    }
  }
})
child.stderr.on("data", () => {})
let nextId = 1
const rpc = (method, params) =>
  new Promise((resolve) => {
    const id = nextId++
    pending.set(id, resolve)
    child.stdin.write(`${JSON.stringify({ jsonrpc: "2.0", id, method, params })}\n`)
  })

await rpc("initialize", { protocolVersion: "2025-06-18", capabilities: {}, clientInfo: { name: "ux", version: "1" } })
child.stdin.write(`${JSON.stringify({ jsonrpc: "2.0", method: "notifications/initialized" })}\n`)
const tl = await rpc("tools/list", {})
const tlText = JSON.stringify(tl.result)
writeFileSync(`${OUT}/tools-list.json`, tlText)
process.stdout.write(
  `startup ${((Date.now() - t0) / 1000).toFixed(2)} s, tools ${tl.result.tools.length}, list ${tlText.length} B\n`,
)

for (const [i, c] of calls.entries()) {
  const t = Date.now()
  const r = await rpc("tools/call", { name: c.name, arguments: c.arguments })
  const secs = ((Date.now() - t) / 1000).toFixed(2)
  const text = (r.result?.content ?? []).map((x) => x.text ?? "").join("\n") || JSON.stringify(r.error ?? r)
  const file = `${OUT}/${tag}-${i}-${c.name}.txt`
  writeFileSync(file, text)
  appendFileSync(CSV, `${tag},${c.name},${secs},${text.length},${r.result?.isError ?? !!r.error}\n`)
  process.stdout.write(`### ${tag}#${i} ${c.name} ${secs}s ${text.length}B ${file}\n`)
  process.stdout.write(`${text.slice(0, Number(process.env.MAX ?? 600))}\n`)
}
child.stdin.end()
child.kill()
