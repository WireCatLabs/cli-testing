import { execFileSync, spawn } from "node:child_process"
import { createInterface } from "node:readline"

const say = (line) => process.stdout.write(`${line}\n`)
const [bin, ...queries] = process.argv.slice(2)
const child = spawn(process.execPath, [bin, "commands", "--serve"], { stdio: ["pipe", "pipe", "inherit"] })
const pending = new Map()
let ready
const started = new Promise((resolve) => {
  ready = resolve
})
createInterface({ input: child.stdout }).on("line", (line) => {
  const message = JSON.parse(line)
  if (message.ready) return ready()
  pending.get(message.id)?.(message)
  pending.delete(message.id)
})
await started
let next = 1
const ask = (argv) =>
  new Promise((resolve) => {
    const id = next++
    pending.set(id, resolve)
    child.stdin.write(`${JSON.stringify({ id, argv })}\n`)
  })
for (const query of queries) {
  const at = performance.now()
  const answer = await ask(["search", "all", query, "--limit", "3"])
  say(
    `${Math.round(performance.now() - at)} ms  ${query}  code=${answer.code}  meaning=${JSON.stringify(answer).includes('\\"meaning\\"')}`,
  )
}
let kids = []
try {
  kids = execFileSync("ps", ["--ppid", String(child.pid), "-o", "pid=,args="], { encoding: "utf8" })
    .split("\n")
    .filter((line) => line.includes("child.js"))
    .map((line) => line.trim().split(" ")[0])
} catch {}
say(`model child processes of the server: ${JSON.stringify(kids)}`)
const ending = performance.now()
child.stdin.end()
await new Promise((resolve) => child.once("exit", resolve))
say(`server exited ${Math.round(performance.now() - ending)} ms after stdin ended`)
