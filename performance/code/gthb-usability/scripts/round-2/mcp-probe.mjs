// usage: node mcp-probe.mjs <label> <command> [args...]
// Starts an MCP stdio server, times initialize and tools/list, and writes the tools/list result to $UX_WORK/perf/out.
import { spawn } from "node:child_process"
import { mkdirSync, writeFileSync } from "node:fs"

const OUT = `${process.env.UX_WORK ?? process.cwd()}/perf/out`
mkdirSync(OUT, { recursive: true })
const [label, cmd, ...args] = process.argv.slice(2)
const t0 = performance.now()
const child = spawn(cmd, args, { stdio: ["pipe", "pipe", "pipe"], env: process.env })
let buf = ""
let err = ""
const pending = new Map()
child.stderr.on("data", (d) => {
  err += d
})
child.stdout.on("data", (d) => {
  buf += d
  for (let i = buf.indexOf("\n"); i >= 0; i = buf.indexOf("\n")) {
    const line = buf.slice(0, i)
    buf = buf.slice(i + 1)
    if (!line.trim()) continue
    let msg
    try {
      msg = JSON.parse(line)
    } catch {
      continue
    }
    if (msg.id && pending.has(msg.id)) {
      pending.get(msg.id)(msg)
      pending.delete(msg.id)
    }
  }
})
let nextId = 1
const rpc = (method, params) =>
  new Promise((resolve, reject) => {
    const id = nextId++
    pending.set(id, resolve)
    child.stdin.write(`${JSON.stringify({ jsonrpc: "2.0", id, method, params })}\n`)
    setTimeout(() => reject(new Error(`timeout ${method}; stderr: ${err.slice(0, 500)}`)), 60000).unref()
  })

const init = await rpc("initialize", {
  protocolVersion: "2025-06-18",
  capabilities: {},
  clientInfo: { name: "perf-probe", version: "1" },
})
const tInit = performance.now() - t0
child.stdin.write(`${JSON.stringify({ jsonrpc: "2.0", method: "notifications/initialized" })}\n`)
const tl = await rpc("tools/list", {})
const tList = performance.now() - t0
const text = JSON.stringify(tl.result ?? tl.error)
const instructions = init.result?.instructions ?? ""
writeFileSync(`${OUT}/mcp-tools-${label}.json`, text)
process.stdout.write(
  `${JSON.stringify({
    label,
    init_ms: Math.round(tInit),
    tools_list_ms: Math.round(tList),
    tools: tl.result?.tools?.length ?? null,
    tools_list_bytes: Buffer.byteLength(text),
    instructions_bytes: Buffer.byteLength(instructions),
    error: tl.error ?? init.error ?? null,
  })}\n`,
)
child.kill()
