import { spawn } from "node:child_process"
import { createInterface } from "node:readline"

const say = (line) => process.stdout.write(`${line}\n`)
const [bin, ...queries] = process.argv.slice(2)
const child = spawn(process.execPath, [bin, "mcp", "serve"], { stdio: ["pipe", "pipe", "inherit"] })
const pending = new Map()
let next = 1
createInterface({ input: child.stdout }).on("line", (line) => {
  const message = JSON.parse(line)
  pending.get(message.id)?.(message)
  pending.delete(message.id)
})
const ask = (method, params) =>
  new Promise((resolve) => {
    const id = next++
    pending.set(id, resolve)
    child.stdin.write(`${JSON.stringify({ jsonrpc: "2.0", id, method, params })}\n`)
  })

await ask("initialize", {
  protocolVersion: "2025-06-18",
  capabilities: {},
  clientInfo: { name: "bench", version: "0" },
})
child.stdin.write(`${JSON.stringify({ jsonrpc: "2.0", method: "notifications/initialized" })}\n`)
if (process.env.LIST) {
  const tools = await ask("tools/list", {})
  say(
    JSON.stringify(
      tools.result.tools.map((one) => [one.name, one.inputSchema]),
      null,
      1,
    ).slice(0, 4000),
  )
}
for (const query of queries) {
  const started = performance.now()
  const answer = await ask("tools/call", {
    name: "wcat_read",
    arguments: { command: "search all", arguments: { query, limit: 3 } },
  })
  const ms = Math.round(performance.now() - started)
  const text = JSON.stringify(answer.result ?? answer.error)
  say(`${ms} ms  ${query}  meaning=${text.includes("meaning")}  ${process.env.SHOW ? text.slice(0, 600) : ""}`)
}
const { execFileSync } = await import("node:child_process")
const kids = () => {
  try {
    return execFileSync("ps", ["--ppid", String(child.pid), "-o", "pid=,args="], { encoding: "utf8" })
      .split("\n")
      .filter((line) => line.includes("child.js"))
      .map((line) => line.trim().split(" ")[0])
  } catch {
    return []
  }
}
say(`model child processes of the server: ${JSON.stringify(kids())}`)
const ending = performance.now()
child.stdin.end()
await new Promise((resolve) => child.once("exit", resolve))
say(`server exited ${Math.round(performance.now() - ending)} ms after stdin ended`)
