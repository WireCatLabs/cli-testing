// Runs many `wcat …` calls in one process, so the embedding model and the modules load once.
// usage: node runner.mjs <wcat package dir> <calls.json: [[call, [args…]], …]> <out.jsonl>
// HOME, XDG_* and TZ come from the environment. Calls already in out.jsonl are skipped, so a cut run resumes.
import { appendFileSync, existsSync, readFileSync } from "node:fs"
import { createRequire } from "node:module"
import { join } from "node:path"
import { pathToFileURL } from "node:url"

const [dir, callsPath, outPath] = process.argv.slice(2)
const { createProgram } = await import(pathToFileURL(join(dir, "dist/program.js")).href)
const base = createRequire(join(dir, "package.json")).resolve("@wirecat/cli-base")
const { captureStreams } = await import(pathToFileURL(base).href)
const done = new Set(
  existsSync(outPath)
    ? readFileSync(outPath, "utf8")
        .trim()
        .split("\n")
        .filter(Boolean)
        .map((l) => JSON.parse(l).call)
    : [],
)
const calls = JSON.parse(readFileSync(callsPath, "utf8")).filter(([call]) => !done.has(call))
process.stdout.write(`${calls.length} calls to run, ${done.size} done; writing ${outPath}\n`)
let n = 0
let last = Date.now()
for (const [call, args] of calls) {
  const streams = captureStreams()
  const started = Date.now()
  let exit = 0
  try {
    process.exitCode = 0
    await createProgram({ streams, env: process.env }).exitOverride().parseAsync(args, { from: "user" })
    exit = process.exitCode ?? 0
  } catch (error) {
    exit = `error: ${String(error?.message ?? error).split("\n")[0]}`
  }
  appendFileSync(
    outPath,
    `${JSON.stringify({ call, out: streams.stdout.join(""), exit, seconds: (Date.now() - started) / 1000 })}\n`,
  )
  n++
  if (n % 10 === 0 || Date.now() - last > 10_000) {
    process.stdout.write(`${n}/${calls.length}\n`)
    last = Date.now()
  }
}
process.exitCode = 0
