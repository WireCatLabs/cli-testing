// Run from a tg-cli checkout as src/bench-import.tmp.test.ts (it uses tg's run() and scripted adapter, no sign-in):
//   BENCH_WORK=/tmp/tg-bench BENCH_FILES=/path/whole.json,/path/whole.json pnpm exec vitest run src/bench-import.tmp.test.ts
import { mkdirSync } from "node:fs"
import { join } from "node:path"
import { captureStreams, memoryKeyring } from "@wirecat/cli-base"
import { expect, it } from "vitest"
import { run } from "./program.js"
import { scripted } from "./testing/scripted.js"

const work = process.env.BENCH_WORK ?? ""
const files = (process.env.BENCH_FILES ?? "").split(",").filter(Boolean)

it.runIf(files.length > 0)(
  "imports synthetic exports",
  async () => {
    mkdirSync(work, { recursive: true })
    const env = {
      ...process.env,
      MESSAGING_STORE: join(work, "messages.db"),
      TG_CONFIG_DIR: join(work, "config"),
      TG_STATE_DIR: join(work, "state"),
      TG_API_ID: "1",
      TG_API_HASH: "h",
    }
    const keyring = memoryKeyring()
    const tg = async (argv: string[]) => {
      const streams = captureStreams()
      const code = await run(argv, {
        streams,
        tty: false,
        keyring,
        env,
        adapter: () => scripted({ self: () => "1", history: async () => ({ items: [], hasMore: false }) }),
      })
      return { code, streams }
    }
    expect((await tg(["personal", "messages", "list", "-1001500000001", "--json"])).code).toBe(0)
    for (const file of files) {
      const started = Date.now()
      // --timeout only on builds where import is a long command; the old build ignores the deadline in practice.
      const { code, streams } = await tg(["personal", "import", file, "--yes", "--json", "--timeout", "60m"])
      process.stdout.write(
        `${JSON.stringify({
          file,
          code,
          seconds: (Date.now() - started) / 1000,
          maxRssMb: Math.round(process.resourceUsage().maxRSS / 1024),
          progressLines: streams.stderr.length,
        })}\n${streams.stdout.join("").trim()}\n`,
      )
    }
  },
  3_600_000,
)
