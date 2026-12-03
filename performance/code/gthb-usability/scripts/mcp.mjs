// usage: node mcp.mjs <question> <calls.json | -list> [toolsets]
// calls.json: [{"name": "...", "arguments": {...}, "note": "..."}]
// The token is read from `gh auth token` into this process's memory and passed to docker as an env var. Never printed.
import { execFileSync, spawn } from "node:child_process"
import { appendFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs"

const UX = process.env.UX_WORK ?? process.cwd()
const OUT = `${UX}/out-github-mcp`
const CSV = `${UX}/github-mcp-log.csv`
mkdirSync(OUT, { recursive: true })
if (!existsSync(CSV)) appendFileSync(CSV, "question,tool,command,exit,seconds,bytes_out,result,notes\n")

const [question, spec, toolsets] = process.argv.slice(2)
const calls = spec === "-list" ? [] : JSON.parse(readFileSync(spec, "utf8"))
const name = `ghmcp-${process.pid}`

const env = { ...process.env, GITHUB_PERSONAL_ACCESS_TOKEN: execFileSync("gh", ["auth", "token"]).toString().trim() }
const args = ["run", "-i", "--rm", "--name", name, "-e", "GITHUB_PERSONAL_ACCESS_TOKEN", "-e", "GITHUB_READ_ONLY=1"]
if (toolsets) args.push("-e", `GITHUB_TOOLSETS=${toolsets}`)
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

const csvq = (s) => `"${String(s).replace(/\n/g, " ").replace(/"/g, '""')}"`

await rpc("initialize", {
  protocolVersion: "2025-06-18",
  capabilities: {},
  clientInfo: { name: "ux-test", version: "1" },
})
child.stdin.write(`${JSON.stringify({ jsonrpc: "2.0", method: "notifications/initialized" })}\n`)
const _startup = ((Date.now() - t0) / 1000).toFixed(2)
const tl = await rpc("tools/list", {})
const tlText = JSON.stringify(tl.result)
writeFileSync(`${OUT}/tools-list-${toolsets || "default"}.json`, tlText)
if (spec === "-list")
  for (const c of calls) {
    const s = Date.now()
    const r = await rpc("tools/call", { name: c.name, arguments: c.arguments })
    const sec = ((Date.now() - s) / 1000).toFixed(2)
    const text = r.error ? JSON.stringify(r.error) : (r.result.content || []).map((x) => x.text || "").join("\n")
    const isErr = !!(r.error || r.result.isError)
    const f = `${OUT}/q${question}-${Date.now()}-${c.name}.txt`
    writeFileSync(f, text)
    const bytes = Buffer.byteLength(text)
    const cmd = `${c.name} ${JSON.stringify(c.arguments)}`
    appendFileSync(
      CSV,
      `${question},github-mcp,${csvq(cmd)},${isErr ? 1 : 0},${sec},${bytes},${c.result || (isErr ? "error" : "ok")},${csvq(c.note || "")}\n`,
    )
  }
child.stdin.end()
setTimeout(() => {
  try {
    execFileSync("docker", ["stop", name], { stdio: "ignore" })
  } catch {}
  process.exit(0)
}, 1500)
