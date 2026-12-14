// Runs cli-core's compactStore on one file: node compact.mjs <cli-core checkout with a build> <store file>
import { join } from "node:path"
import { pathToFileURL } from "node:url"

const [core, store] = process.argv.slice(2)
const { compactPlan, compactStore } = await import(pathToFileURL(join(core, "dist/store/compact.js")).href)
const plan = await compactPlan(store)
const done = await compactStore(store, { tool: "bench" })
process.stdout.write(
  `${JSON.stringify({ plan: { freePercent: plan.freePercent, worth: plan.worth, why: plan.why }, done })}\n`,
)
