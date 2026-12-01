// Loads WireCat's native ONNX Runtime 1.30 the way @wirecat/cli-core-onnx does, runs e5-small int8 over the
// synthetic texts (token ids only; no tokenizer needed for the network question), and exits.
import { readFileSync } from "node:fs"
import { openNative, Tensor } from "/home/leemour/.cache/wcat-bench2/classifiers/node-probe/cli-core-onnx/index.js"

const MODEL =
  "/home/leemour/.cache/wcat-bench2/classifiers/hf/hub/models--Xenova--multilingual-e5-small/snapshots/761b726dd34fb83930e26aab4e9ac3899aa1fa78/onnx/model_quantized.onnx"
const BINDING = "/home/leemour/.cache/wcat-bench2/classifiers/node-probe/onnxruntime_binding.node"
const ort = openNative(BINDING)
const session = await ort.InferenceSession.create(MODEL, { intraOpNumThreads: 4 })
const rows = readFileSync("/home/leemour/.cache/wcat-bench2/classifiers/data/synthetic.jsonl", "utf8")
  .trim()
  .split("\n")
// Optional argument: keep running for this many seconds (the Python runtime's attempts came after ~45 s).
const until = Date.now() + 1000 * Number(process.argv[2] ?? 0)
let done = 0
do
  for (const line of rows.slice(0, 200)) {
    const n = Math.min(64, JSON.parse(line).text.length)
    const ids = BigInt64Array.from({ length: n }, (_, i) => BigInt(100 + (i % 50)))
    const ones = BigInt64Array.from({ length: n }, () => 1n)
    await session.run({
      input_ids: new Tensor("int64", ids, [1, n]),
      attention_mask: new Tensor("int64", ones, [1, n]),
      token_type_ids: new Tensor("int64", new BigInt64Array(n), [1, n]),
    })
    done++
  }
while (Date.now() < until)
process.stdout.write(`ran ${done}\n`)
