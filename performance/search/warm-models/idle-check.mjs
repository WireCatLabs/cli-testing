import { execFileSync } from "node:child_process"
import { setTimeout as wait } from "node:timers/promises"

const say = (line) => process.stdout.write(`${line}\n`)
// A built cli-core's dist folder: the module paths below are not in its public exports.
const core = process.argv[2]
const { keepModelsWarm, openEmbedder, textModelsDirectory } = await import(`${core}/embeddings/embed.js`)
const { textModel } = await import(`${core}/embeddings/models.js`)

const kids = () => {
  try {
    return execFileSync("ps", ["--ppid", String(process.pid), "-o", "pid=,args="], { encoding: "utf8" })
      .split("\n")
      .filter((line) => line.includes("child.js"))
      .map((line) => line.trim().split(" ")[0])
  } catch {
    return []
  }
}
const models = keepModelsWarm({ idleMs: 2_000 })
const model = textModel("embeddinggemma", process.env)
const search = async (text) => {
  const embedder = await openEmbedder(model, textModelsDirectory(process.env), { threads: 4 })
  const at = performance.now()
  await embedder.embed([text], "query")
  await embedder.close()
  return Math.round(performance.now() - at)
}
say(`call 1: ${await search("crane repair")} ms, children ${JSON.stringify(kids())}`)
say(`call 2: ${await search("budget")} ms, children ${JSON.stringify(kids())}`)
await wait(3_000)
say(`3 s idle (timer 2 s): children ${JSON.stringify(kids())}`)
say(`call 3: ${await search("holiday")} ms, children ${JSON.stringify(kids())}`)
await models.close()
say(`after close: children ${JSON.stringify(kids())}`)
