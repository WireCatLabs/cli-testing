// Query plans and cold cost of the statements behind the slow lanes of `search all`.
//
//   node plans.ts --core /abs/cli-core-clone --dir /abs/work-dir/bench-<sha>
//
// Runs one read-only search per probe query and lane through cli-core's dist/ with every statement wrapped, keeps the
// statements that took 50 ms or more cold (the whole search's MB read is from /proc/self/io), and prints each one's EXPLAIN QUERY PLAN. Then it times the people lane's
// "chat" tie cold on a copy of the store, without and with a covering index on messages(sender_identity_id, outgoing,
// chat_id), and with the one-to-one chats marked "dialog", to size the fix. The copy and the index live in the work folder; the bench store is not changed.
import { execFileSync } from "node:child_process"
import { copyFileSync, existsSync, readFileSync, rmSync } from "node:fs"
import { join, resolve } from "node:path"
import { DatabaseSync } from "node:sqlite"
import { parseArgs } from "node:util"

const { values: args } = parseArgs({
  options: { core: { type: "string" }, dir: { type: "string" }, "no-wrap": { type: "boolean" } },
})
const core = resolve(args.core as string)
const dir = resolve(args.dir as string)
const store = join(dir, "drained.db")
const copy = join(dir, "plans-copy.db")
const LANES = ["messages", "mail", "people"]
const PROBE = ["ana", "mar", "val"]

const evict = (file: string) => {
  for (const path of [file, `${file}-wal`, `${file}-shm`])
    if (existsSync(path)) execFileSync("dd", [`if=${path}`, "iflag=nocache", "count=0", "status=none"])
}
const readBytes = () => Number(/read_bytes: (\d+)/.exec(readFileSync("/proc/self/io", "utf8"))?.[1] ?? 0)

const home = join(dir, "home")
const env = {
  PATH: process.env.PATH,
  HOME: home,
  XDG_CONFIG_HOME: join(home, ".config"),
  XDG_DATA_HOME: join(home, ".local/share"),
  XDG_STATE_HOME: join(home, ".local/state"),
  XDG_CACHE_HOME: join(home, ".cache"),
  WIRECAT_STATE_DIR: join(dir, "state"),
  MESSAGING_STORE: store,
  DBUS_SESSION_BUS_ADDRESS: "disabled:",
}
for (const key of Object.keys(process.env)) delete process.env[key]
Object.assign(process.env, env)

// Every statement cli-core prepares, timed by the call that runs it.
const seen: { sql: string; ms: number }[] = []
const wrap = !process.argv.includes("--no-wrap")
const prepare = DatabaseSync.prototype.prepare
if (wrap)
  DatabaseSync.prototype.prepare = function (this: DatabaseSync, sql: string) {
    const statement = prepare.call(this, sql)
    const methods = statement as unknown as Record<string, (...params: unknown[]) => unknown>
    for (const method of ["all", "get", "run", "iterate"] as const) {
      const original = methods[method] as (...params: unknown[]) => unknown
      methods[method] = (...params: unknown[]) => {
        const t0 = performance.now()
        const result = original.apply(statement, params)
        seen.push({ sql, ms: performance.now() - t0 })
        return result
      }
    }
    return statement
  } as typeof prepare

const dist = (path: string) => import(join(core, "dist", path))
const { openStore } = await dist("store/store.js")
const { searchAll } = await dist("services/search-all.js")
const { searchStore } = await dist("services/messages-archive-search.js")
const messenger = { app: { command: "tg" }, hintCommand: "wcat" }
const MEMO = { provider: "notes", account: "internal" }

const plans = new Map<string, { lane: string; ms: number[] }>()
for (const lane of LANES)
  for (const text of PROBE) {
    evict(store)
    seen.length = 0
    const opened = await openStore({ path: store, readOnly: true })
    const t0 = performance.now()
    const bytes = readBytes()
    let failed = ""
    try {
      await searchAll(
        opened,
        MEMO,
        { text, limit: 20, env: process.env, meetingScopes: ["personal", "work"], only: [lane] },
        messenger,
        (query: unknown) => searchStore(opened, MEMO, query, messenger),
      )
    } catch (error) {
      failed = `, failed: ${(error as Error).message.slice(0, 60)}`
    }
    const mb = (readBytes() - bytes) / 2 ** 20
    console.log(
      `${lane} ${text}: ${(performance.now() - t0).toFixed(0)} ms cold, ${mb.toFixed(1)} MB, ${seen.length} statement runs${failed}`,
    )
    await opened.close()
    for (const { sql, ms } of seen.filter(({ ms }) => ms >= 50)) {
      const held = plans.get(sql) ?? { lane, ms: [] }
      held.ms.push(ms)
      plans.set(sql, held)
    }
  }

const db = new DatabaseSync(store, { readOnly: true })
// The time limit is a function cli-core registers on its own connection; a plan only needs the name.
db.function("wc_time_limit", { varargs: true }, () => 1)
for (const [sql, { lane, ms }] of plans) {
  console.log(`\n### ${lane}: ${ms.map((n) => n.toFixed(0)).join(", ")} ms cold`)
  console.log(
    `\n\`\`\`sql\n${sql.replace(/\s+/g, " ").slice(0, 3000)}${sql.length > 3000 ? " …" : ""}\n\`\`\`\n\n\`\`\`text`,
  )
  try {
    for (const row of db.prepare(`EXPLAIN QUERY PLAN ${sql}`).all() as { id: number; parent: number; detail: string }[])
      console.log(`${row.id}/${row.parent} ${row.detail}`)
  } catch (error) {
    console.log(`no plan: ${(error as Error).message}`)
  }
  console.log("```")
}
db.close()

// The people lane's "chat" tie as cli-core 977a0e1d writes it (src/store/sqlite/person-ties.ts, `chatPeople` with
// `few`, scoped to the people a query matched).
const DIALOG =
  "c.kind = 'dialog' AND (EXISTS (SELECT 1 FROM messages o WHERE o.chat_id = c.id AND o.outgoing = 1) OR NOT EXISTS " +
  "(SELECT 1 FROM messages i WHERE i.chat_id = c.id AND i.outgoing IS NOT 1))"
const CHAT_TIE =
  "SELECT l.person_id FROM identity_links l WHERE (l.identity_id IN (SELECT m.identity_id FROM chats c JOIN chat_members m " +
  `ON m.chat_id = c.id WHERE ${DIALOG}) OR EXISTS (SELECT 1 FROM messages s JOIN chats c ON c.id = s.chat_id ` +
  `WHERE s.sender_identity_id = l.identity_id AND s.outgoing IS NOT 1 AND ${DIALOG})) ` +
  "AND l.person_id IN (SELECT value FROM json_each(?))"
const timeTie = (file: string, label: string) => {
  const one = new DatabaseSync(file, { readOnly: true })
  const people = JSON.stringify((one.prepare("SELECT id FROM persons").all() as { id: number }[]).map(({ id }) => id))
  one.close()
  evict(file)
  const cold = new DatabaseSync(file, { readOnly: true })
  const bytes = readBytes()
  const t0 = performance.now()
  const rows = cold.prepare(CHAT_TIE).all(people).length
  const ms = performance.now() - t0
  console.log(
    `\n${label}: ${ms.toFixed(0)} ms cold, ${((readBytes() - bytes) / 2 ** 20).toFixed(1)} MB read, ${rows} rows`,
  )
  console.log("```text")
  for (const row of cold.prepare(`EXPLAIN QUERY PLAN ${CHAT_TIE}`).all(people) as { detail: string }[])
    console.log(row.detail)
  console.log("```")
  cold.close()
}
timeTie(store, "chat tie, every person, as shipped")
rmSync(copy, { force: true })
copyFileSync(store, copy)
const writable = new DatabaseSync(copy)
writable.exec("CREATE INDEX messages_by_sender_chat ON messages (sender_identity_id, outgoing, chat_id)")
writable.close()
timeTie(copy, "chat tie, every person, with messages(sender_identity_id, outgoing, chat_id)")
rmSync(copy, { force: true })
// The bench generator writes one-to-one chats as kind "private"; cli-core's messengers write "dialog".
copyFileSync(store, copy)
const dialogs = new DatabaseSync(copy)
dialogs.exec("UPDATE chats SET kind = 'dialog' WHERE kind = 'private'")
dialogs.close()
timeTie(copy, "chat tie, every person, one-to-one chats as dialog, no new index")
rmSync(copy, { force: true })
