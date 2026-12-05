// Preloaded into gthb: appends one line per GitHub request (method, path, status) to FETCH_LOG. No query, no headers.
import { appendFileSync } from "node:fs"

const log = process.env.FETCH_LOG
const original = globalThis.fetch
if (log && original)
  globalThis.fetch = async (input, init) => {
    const request = new Request(input, init)
    const url = new URL(request.url)
    const response = await original(input, init)
    if (url.hostname === "api.github.com") appendFileSync(log, `${request.method} ${url.pathname} ${response.status}\n`)
    return response
  }
