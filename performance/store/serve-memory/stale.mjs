// Clears every person's kind, as a release with new kind rules does on its first upkeep (`forgetKinds`).
// usage: node stale.mjs <cli-core dist> <store copy>
import { join, resolve } from "node:path"
import { pathToFileURL } from "node:url"

const [dist, path] = process.argv.slice(2)
const { openCache } = await import(pathToFileURL(join(resolve(dist), "store/open.js")).href)
const database = await openCache(resolve(path))
const { changes } = database.prepare("UPDATE persons SET kind = NULL").run()
database.close()
process.stdout.write(`${JSON.stringify({ path, stale: changes })}\n`)
