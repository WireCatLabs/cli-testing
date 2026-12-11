// Cuts mail threads the old way (mailCore against every earlier raw body) and with mailCores, and checks both give the
// same pieces. Synthetic reply chains always; the store's longest threads only when a store path is given, read-only,
// totals only.
//
//   node mail-cut.ts <old mail-text.ts> <new mail-text.ts> [store.db] [threads]
//
// The two modules are cli-core's src/conversations/mail-text.ts before and after the change; the file imports nothing,
// so Node runs it with type stripping.
import { DatabaseSync } from "node:sqlite"

const [oldPath, newPath, store, threadCount = "200"] = process.argv.slice(2)
if (!oldPath || !newPath) throw new Error("usage: node mail-cut.ts <old mail-text.ts> <new mail-text.ts> [store] [n]")
const { mailCore } = (await import(oldPath)) as { mailCore: (body: string, earlier: string[]) => string }
const { mailCores } = (await import(newPath)) as { mailCores: (bodies: readonly string[]) => string[] }

const print = (row: object) => process.stdout.write(`${JSON.stringify(row)}\n`)

const old = (bodies: string[]) => {
  const earlier: string[] = []
  return bodies.map((body) => {
    const core = mailCore(body, earlier)
    earlier.push(body)
    return core
  })
}

const median = (run: () => unknown, rounds: number) => {
  const took: number[] = []
  for (let r = 0; r < rounds; r++) {
    const started = performance.now()
    run()
    took.push(performance.now() - started)
  }
  return Number((took.sort((a, b) => a - b)[Math.floor(rounds / 2)] ?? 0).toFixed(1))
}

const paragraph = (i: number) =>
  Array.from({ length: 6 }, (_, j) => `Line ${j} of reply ${i}: order ${1000 + i} moves to week ${j + 2}.`).join("\n")

const chain = (size: number): string[] => {
  const bodies: string[] = []
  for (let i = 0; i < size; i++) {
    const before = bodies[i - 1]
    const quoted =
      before === undefined
        ? ""
        : `\n\nOn Mon, Sample Person ${i - 1} <p${i - 1}@example.com> wrote:\n${before
            .split("\n")
            .map((line) => `> ${line}`)
            .join("\n")}`
    bodies.push(`Hi team,\n\n${paragraph(i)}\n\nBest regards,\nSample Person ${i}${quoted}`)
  }
  return bodies
}

for (const size of [5, 20, 50, 100]) {
  const bodies = chain(size)
  const rounds = size >= 50 ? 5 : 20
  print({
    synthetic: true,
    emails: size,
    chars: bodies.reduce((sum, body) => sum + body.length, 0),
    samePieces: JSON.stringify(old(bodies)) === JSON.stringify(mailCores(bodies)),
    oldMs: median(() => old(bodies), rounds),
    newMs: median(() => mailCores(bodies), rounds),
  })
}

if (store) {
  const db = new DatabaseSync(store, { readOnly: true })
  const threads = db
    .prepare(
      `SELECT email_thread_id AS id, count(*) AS n FROM emails WHERE deleted_at IS NULL AND email_thread_id IS NOT NULL
        GROUP BY email_thread_id ORDER BY n DESC LIMIT ?`,
    )
    .all(Number(threadCount)) as { id: number; n: number }[]
  const bodiesOf = db.prepare(
    `SELECT coalesce(body_text, '') AS body FROM emails WHERE email_thread_id = ? AND deleted_at IS NULL
      ORDER BY coalesce(sent_at, received_at), id`,
  )
  const all = threads.map(({ id }) => (bodiesOf.all(id) as { body: string }[]).map(({ body }) => body))
  let oldMs = 0
  let newMs = 0
  let differ = 0
  let slowest = { emails: 0, oldMs: 0, newMs: 0 }
  for (const bodies of all) {
    let started = performance.now()
    const before = old(bodies)
    const tookOld = performance.now() - started
    started = performance.now()
    const after = mailCores(bodies)
    const tookNew = performance.now() - started
    oldMs += tookOld
    newMs += tookNew
    if (JSON.stringify(before) !== JSON.stringify(after)) differ++
    if (tookOld > slowest.oldMs) slowest = { emails: bodies.length, oldMs: tookOld, newMs: tookNew }
  }
  print({
    synthetic: false,
    threads: all.length,
    emails: all.reduce((sum, bodies) => sum + bodies.length, 0),
    threadsWhosePiecesDiffer: differ,
    oldMs: Math.round(oldMs),
    newMs: Math.round(newMs),
    slowestThread: { emails: slowest.emails, oldMs: Math.round(slowest.oldMs), newMs: Math.round(slowest.newMs) },
  })
}
