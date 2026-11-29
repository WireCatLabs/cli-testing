// What native ONNX Runtime 1.30.0 writes and where it tries to connect when a WireCat search opens it, with and
// without the telemetry switch. Linux x64 only. Each case runs probe.mjs twice in a fresh HOME under strace, with
// net-guard.so preloaded: the only connection allowed is to a local proxy that logs the host asked for and refuses.
//   node performance/search/onnx-telemetry/measure.mjs [--cli-core /path/to/built/cli-core] [--wait 30]
// Network is used once, before any probe: npm, for @wirecat/cli-core-onnx 1.2.0 and @wirecat/onnxruntime-linux-x64.
import { execFileSync, spawn } from "node:child_process"
import { createHash } from "node:crypto"
import {
  copyFileSync,
  existsSync,
  mkdirSync,
  mkdtempSync,
  readdirSync,
  readFileSync,
  statSync,
  writeFileSync,
} from "node:fs"
import { createServer } from "node:net"
import { tmpdir } from "node:os"
import { dirname, join, relative } from "node:path"
import { fileURLToPath } from "node:url"
import { parseArgs } from "node:util"

const say = (line) => process.stdout.write(`${line}\n`)

const HERE = dirname(fileURLToPath(import.meta.url))
const PROBE = join(HERE, "probe.mjs")
const GUARD_SOURCE = join(HERE, "net-guard.c")
const ONNX_PACKAGE = "@wirecat/cli-core-onnx@1.2.0"
const RUNTIME_TARBALL = {
  url: "https://registry.npmjs.org/@wirecat/onnxruntime-linux-x64/-/onnxruntime-linux-x64-1.30.0.tgz",
  sha256: "9c12e88ae495ae04e28802e52c2524a7a9c31aa715a67eeb636c85efcb08e5d9",
  library: "libonnxruntime.so.1",
  librarySha256: "245a6f8c38127551057a1cd1ffd59f0a186a227ade4f3492dea2494eb565542e",
}

const { values } = parseArgs({ options: { "cli-core": { type: "string" }, wait: { type: "string", default: "30" } } })
if (`${process.platform}-${process.arch}` !== "linux-x64") throw new Error("measure.mjs runs on Linux x64 only")
const WORK = mkdtempSync(join(process.env.TMPDIR ?? tmpdir(), "onnx-telemetry-"))
say(`work folder: ${WORK}`)

const sha256 = (path) => createHash("sha256").update(readFileSync(path)).digest("hex")
const run = (command, args, options = {}) =>
  execFileSync(command, args, { stdio: ["ignore", "pipe", "inherit"], ...options })

const pkg = join(WORK, "pkg")
mkdirSync(pkg)
run("npm", ["install", "--prefix", pkg, "--no-save", "--ignore-scripts", "--no-audit", "--no-fund", ONNX_PACKAGE])
const onnxPackage = join(pkg, "node_modules", "@wirecat", "cli-core-onnx")
const tarball = join(WORK, "runtime.tgz")
writeFileSync(tarball, Buffer.from(await (await fetch(RUNTIME_TARBALL.url)).arrayBuffer()))
if (sha256(tarball) !== RUNTIME_TARBALL.sha256) throw new Error("the runtime tarball is not the one cli-core pins")
run("tar", ["-xzf", tarball, "-C", WORK, `package/${RUNTIME_TARBALL.library}`])
const library = join(WORK, "package", RUNTIME_TARBALL.library)
if (sha256(library) !== RUNTIME_TARBALL.librarySha256) throw new Error("the library is not the one cli-core pins")
const guard = join(WORK, "net-guard.so")
run("gcc", ["-shared", "-fPIC", "-O2", "-o", guard, GUARD_SOURCE, "-ldl"])

const connects = []
const proxy = createServer((socket) => {
  socket.once("data", (data) => {
    connects.push(data.toString("latin1").split("\r\n")[0])
    socket.end("HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\n\r\n")
  })
  socket.on("error", () => {})
})
await new Promise((resolve) => proxy.listen(0, "127.0.0.1", resolve))
const port = proxy.address().port

const placeRuntime = (folder) => {
  mkdirSync(folder, { recursive: true })
  copyFileSync(library, join(folder, RUNTIME_TARBALL.library))
  copyFileSync(
    join(onnxPackage, "native", "linux-x64", "onnxruntime_binding.node"),
    join(folder, "onnxruntime_binding.node"),
  )
  return folder
}

const filesUnder = (root) => {
  if (!existsSync(root)) return []
  const out = []
  const walk = (dir) => {
    for (const entry of readdirSync(dir, { withFileTypes: true })) {
      const path = join(dir, entry.name)
      if (entry.isDirectory()) walk(path)
      else out.push(`${relative(root, path)} (${(statSync(path).mode & 0o777).toString(8)}, ${statSync(path).size} B)`)
    }
  }
  walk(root)
  return out
}

const CASES = [
  { name: "default", runtime: "node", how: "raw", env: {} },
  { name: "env-var", runtime: "node", how: "raw", env: { ORT_DISABLE_TELEMETRY: "1" } },
  { name: "js-off-node", runtime: "node", how: "js-off", env: {} },
  { name: "js-off-bun", runtime: "bun", how: "js-off", env: {} },
  ...(values["cli-core"]
    ? [
        { name: "cli-core-node", runtime: "node", how: "cli-core", env: {} },
        { name: "cli-core-bun", runtime: "bun", how: "cli-core", env: {} },
      ]
    : []),
]

const results = []
for (const probe of CASES) {
  const root = join(WORK, probe.name)
  const home = join(root, "home")
  const state = join(root, "state")
  mkdirSync(join(root, "tmp"), { recursive: true })
  mkdirSync(home)
  const runtimeFolder =
    probe.how === "cli-core"
      ? placeRuntime(join(state, "models", "runtime", "onnxruntime-1.30.0-linux-x64"))
      : placeRuntime(join(root, "runtime"))
  const proxyUrl = `http://127.0.0.1:${port}`
  const env = {
    PATH: process.env.PATH,
    LANG: "C.UTF-8",
    HOME: home,
    TMPDIR: join(root, "tmp"),
    WIRECAT_STATE_DIR: state,
    DBUS_SESSION_BUS_ADDRESS: "disabled:",
    https_proxy: proxyUrl,
    HTTPS_PROXY: proxyUrl,
    http_proxy: proxyUrl,
    HTTP_PROXY: proxyUrl,
    ALL_PROXY: proxyUrl,
    LD_PRELOAD: guard,
    NET_GUARD_LOG: join(root, "blocked.log"),
    NET_GUARD_PROXY_PORT: String(port),
    PROBE_HOW: probe.how,
    PROBE_WAIT_S: values.wait,
    PROBE_PACKAGE: onnxPackage,
    PROBE_RUNTIME: runtimeFolder,
    ...(values["cli-core"] ? { PROBE_CLI_CORE: values["cli-core"] } : {}),
    ...probe.env,
  }
  const before = connects.length
  const output = []
  for (const attempt of [1, 2]) {
    const trace = join(root, `strace-${attempt}.txt`)
    const runtime = probe.runtime === "bun" ? join(process.env.HOME, ".bun", "bin", "bun") : process.execPath
    const child = spawn(
      "strace",
      ["-f", "-qq", "-o", trace, "-e", "trace=openat,mkdir,mkdirat,execve,socket,connect", runtime, PROBE],
      { env, stdio: ["ignore", "pipe", "pipe"] },
    )
    child.stdout.on("data", (data) => output.push(data.toString().trim()))
    child.stderr.on("data", (data) => output.push(data.toString().trim()))
    const code = await new Promise((resolve) => child.on("close", resolve))
    if (code !== 0) throw new Error(`${probe.name} run ${attempt} exited ${code}: ${output.join("\n")}`)
    say(`${probe.name} run ${attempt}: done`)
  }
  const traces = [1, 2].map((attempt) => readFileSync(join(root, `strace-${attempt}.txt`), "utf8")).join("\n")
  const lines = traces.split("\n")
  results.push({
    case: probe.name,
    output: [...new Set(output.filter(Boolean))],
    filesInHome: filesUnder(home).filter((file) => !file.startsWith(".bun/")),
    bunCacheFiles: filesUnder(home).filter((file) => file.startsWith(".bun/")).length,
    programsStarted: [
      ...new Set(
        lines.filter((l) => /execve\(/.test(l) && !l.includes(PROBE)).map((l) => l.match(/execve\("([^"]+)"/)?.[1]),
      ),
    ].filter(Boolean),
    machineIdRead: lines.some((l) => l.includes('"/etc/machine-id"') && !l.includes("ENOENT")),
    inetSockets: lines.filter((l) => /socket\(AF_INET6?,/.test(l)).length,
    proxyRequests: connects.slice(before),
    blocked: existsSync(env.NET_GUARD_LOG)
      ? readFileSync(env.NET_GUARD_LOG, "utf8")
          .trim()
          .split("\n")
          .map((l) => l.replace(/ pid=\d+/, ""))
      : [],
  })
}
proxy.close()

writeFileSync(join(WORK, "results.json"), `${JSON.stringify(results, null, 2)}\n`)
for (const r of results) {
  say(`\n== ${r.case}`)
  say(`probe: ${r.output.join(" | ")}`)
  say(`files in HOME: ${r.filesInHome.length ? `\n  ${r.filesInHome.join("\n  ")}` : "none"}`)
  if (r.bunCacheFiles) say(`Bun's own transpiler cache: ${r.bunCacheFiles} files in ~/.bun/install/cache`)
  say(`programs started: ${r.programsStarted.join(", ") || "none"}`)
  say(`/etc/machine-id read: ${r.machineIdRead ? "yes" : "no"}`)
  say(`internet sockets opened: ${r.inetSockets}`)
  say(`asked the proxy for: ${[...new Set(r.proxyRequests)].join(", ") || "nothing"} (${r.proxyRequests.length})`)
  say(`blocked by the guard: ${[...new Set(r.blocked)].join(", ") || "nothing"}`)
}
say(`\nresults: ${join(WORK, "results.json")}`)
