// Preloaded into gthb: appends one line per GitHub request (the gthb command, method, path, status) to FETCH_LOG.
// No query, no headers. The command is gthb's own arguments after the profile, so two syncs can be told apart.
//   FETCH_LOG=<file> NODE_OPTIONS=--import=<this file> <a run of gthb>
import { appendFileSync } from "node:fs"

const log = process.env.FETCH_LOG
const original = globalThis.fetch
const run = `${process.pid} ${process.argv.slice(3, 5).join(" ")}`
if (log && original)
  globalThis.fetch = async (input, init) => {
    const request = new Request(input, init)
    const url = new URL(request.url)
    const response = await original(input, init)
    if (url.hostname === "api.github.com")
      appendFileSync(log, `${run}\t${request.method} ${url.pathname} ${response.status}\n`)
    return response
  }
