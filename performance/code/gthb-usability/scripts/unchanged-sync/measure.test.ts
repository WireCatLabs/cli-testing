// Counts the GitHub requests of each gthb `sync` on the strict fake of GitHub: a first sync of two repositories, three
// syncs an hour apart with nothing new, then one after a pull request changed. Copy it into github-cli's `src/` and run
//   pnpm vitest run src/measure.test.ts
import { memoryKeyring } from "@wirecat/cli-base"
import { expect, it } from "vitest"
import { APP, codeHost, DOCS } from "./testing/code-host.js"
import { FAKE_TOKEN } from "./testing/fake-github.js"
import { runCli } from "./testing/harness.js"

it("measures request counts per sync", async () => {
  const { github, later } = codeHost(Date.now() - 7 * 86_400_000)
  github.addIssue(APP, 20, { title: "An issue" })
  github.addComment(APP, 20, 7100, { body: "A comment" })
  github.setReadme(APP, { text: "# App" })
  const keyring = memoryKeyring()
  const answered: { operation: string; status: number }[] = []
  const service = {
    fetch: async (input: string | URL | Request, init?: RequestInit) => {
      const before = github.calls.length
      const response = await github.fetch(input, init)
      answered.push({ operation: github.calls[before]?.operation ?? "", status: response.status })
      return response
    },
  }
  await runCli(["m", "session", "start", "--owner", "octo-org", "--json"], { keyring, service, stdin: FAKE_TOKEN })
  for (const repo of [APP, DOCS]) await runCli(["m", "repos", "add", repo, "--json"], { keyring, service })
  const rows: string[] = []
  const sync = async (label: string) => {
    answered.splice(0)
    const ran = await runCli(["m", "sync", "--json"], { keyring, service })
    expect(ran.code, ran.err).toBe(0)
    const total = answered.length
    const free = answered.filter((one) => one.status === 304).length
    const graphql = answered.filter((one) => one.operation === "graphql").length
    const byOp: Record<string, number> = {}
    for (const one of answered)
      if (one.status !== 304 && one.operation !== "graphql") byOp[one.operation] = (byOp[one.operation] ?? 0) + 1
    rows.push(
      `${label}: total ${total}, 304 ${free}, graphql ${graphql}, counted REST ${total - free - graphql} ${JSON.stringify(byOp)}`,
    )
  }
  await sync("first")
  for (const n of [2, 3, 4]) {
    later(60)
    await sync(`run ${n} (+1 h, nothing changed)`)
  }
  github.touchPull(APP, 3)
  later(60)
  await sync("run 5 (+1 h, one PR changed)")
  process.stdout.write(`${rows.join("\n")}\n`)
})
