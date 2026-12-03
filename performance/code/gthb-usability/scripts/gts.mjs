// usage: node gts.mjs <question> <github-to-sqlite args...>
// Sets GITHUB_TOKEN from `gh auth token` in this process only; never printed or written.
import { execFileSync, spawnSync } from "node:child_process"
import { appendFileSync, existsSync, mkdirSync, writeFileSync } from "node:fs"

const UX = process.env.UX_WORK ?? process.cwd()
const OUT = `${UX}/out-github-to-sqlite`
const CSV = `${UX}/github-to-sqlite-log.csv`
mkdirSync(OUT, { recursive: true })
if (!existsSync(CSV)) appendFileSync(CSV, "question,tool,command,exit,seconds,bytes_out,result,notes\n")

const [question, ...args] = process.argv.slice(2)
const token = execFileSync("gh", ["auth", "token"]).toString().trim()
const env = { ...process.env, GITHUB_TOKEN: token }
const s = Date.now()
const r = spawnSync("uvx", ["github-to-sqlite", ...args], { env, cwd: UX, maxBuffer: 1 << 28 })
const sec = ((Date.now() - s) / 1000).toFixed(2)
const out = String(r.stdout).split(token).join("[redacted]")
const err = String(r.stderr).split(token).join("[redacted]")
const f = `${OUT}/q${question}-${Date.now()}.txt`
writeFileSync(f, out)
writeFileSync(`${f}.err`, err)
const cmd = `github-to-sqlite ${args.join(" ")}`
appendFileSync(
  CSV,
  `${question},github-to-sqlite,"${cmd.replace(/"/g, '""')}",${r.status},${sec},${Buffer.byteLength(out)},${r.status === 0 ? "ok" : "error"},"${(process.env.NOTE || "").replace(/"/g, '""')}"\n`,
)
process.stdout.write(`### exit=${r.status} sec=${sec} bytes=${Buffer.byteLength(out)} file=${f}\n`)
process.stdout.write(`${out.slice(0, 1500)}\n`)
if (err.trim()) process.stdout.write(`--- stderr:\n${err.slice(-1500)}\n`)
