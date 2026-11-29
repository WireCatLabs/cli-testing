// One search's worth of native ONNX Runtime, run by measure.mjs: opens the native binding, runs a one-node model
// (y = x * [1, 2, 3], from cli-core's packages/onnx/test/multiply.onnx), then stays alive so a delayed upload shows.
//   PROBE_HOW=raw       the binding as @wirecat/cli-core-onnx 1.2.0 opens it, nothing set
//   PROBE_HOW=js-off    the same, after process.env.ORT_DISABLE_TELEMETRY = "1" in JavaScript
//   PROBE_HOW=cli-core  through cli-core's own onnxRuntime() from the build at PROBE_CLI_CORE
import { join } from "node:path"
import { pathToFileURL } from "node:url"

const say = (line) => process.stdout.write(`${line}\n`)

const MODEL = Buffer.from(
  "CAg6WQoOCgF4CgF3EgF5IgNNdWwSBHRpbnkqFwgBCAMQASIMAACAPwAAAEAAAEBAQgF3WhMKAXgSDgoMCAESCAoCCAEKAggDYhMKAXkSDgoMCAESCAoCCAEKAggDQgQKABAN",
  "base64",
)
const how = process.env.PROBE_HOW
const wait = Number(process.env.PROBE_WAIT_S ?? 30)
const onnx = await import(pathToFileURL(join(process.env.PROBE_PACKAGE, "index.js")).href)

let ort
if (how === "raw" || how === "js-off") {
  if (how === "js-off") process.env.ORT_DISABLE_TELEMETRY = "1"
  ort = onnx.openNative(join(process.env.PROBE_RUNTIME, "onnxruntime_binding.node"))
} else if (how === "cli-core") {
  const { onnxRuntime } = await import(
    pathToFileURL(join(process.env.PROBE_CLI_CORE, "dist", "embeddings", "onnx-runtime.js")).href
  )
  const runtime = await onnxRuntime({ folders: { onnx: "probe" }, ort: onnx }, process.env)
  if (!runtime.native) throw new Error("cli-core did not open the native runtime")
  ort = runtime.ort
} else {
  throw new Error(`unknown PROBE_HOW ${how}`)
}

const session = await ort.InferenceSession.create(MODEL, { intraOpNumThreads: 1, interOpNumThreads: 1 })
const { y } = await session.run({ x: new ort.Tensor("float32", Float32Array.from([1, 1, 1]), [1, 3]) })
if (Array.from(y.data).join(",") !== "1,2,3") throw new Error(`expected 1,2,3, got ${Array.from(y.data)}`)
say(
  `probe ${how}: model ran natively, ${process.versions.bun ? `bun ${process.versions.bun}` : `node ${process.version}`}`,
)
await new Promise((resolve) => setTimeout(resolve, wait * 1000))
await session.release()
