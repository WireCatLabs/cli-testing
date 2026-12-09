import { mkdtempSync } from "node:fs"
import { tmpdir } from "node:os"
import { join } from "node:path"
import { expect, it } from "vitest"
import type { Messenger } from "../cli/messenger/context.js"
import type { SendGuard } from "../sends/guard.js"
import { openStore } from "../store/store.js"
import { conversationsService } from "./conversations.js"
import { storedDeps } from "./deps.js"
import { messagesWithoutVector } from "./message-vectors.js"

const N = Number(process.env.SCAN_N ?? 300_000)
const CHATS = 300
const MODEL = "bench-model"
const DIR = process.env.SCAN_DIR ?? tmpdir()

const time = async <T>(label: string, work: () => Promise<T>): Promise<T> => {
  const started = performance.now()
  const cpu = process.cpuUsage()
  const result = await work()
  const used = process.cpuUsage(cpu)
  process.stdout.write(
    `${label}: ${((performance.now() - started) / 1000).toFixed(2)} s wall, ${((used.user + used.system) / 1e6).toFixed(2)} s cpu\n`,
  )
  return result
}

it.runIf(process.env.SCAN_BENCH === "1")(
  "scan bench",
  async () => {
    const store = await openStore({ path: join(mkdtempSync(join(DIR, "scan-bench-")), "store.db") })
    const account = { provider: "max", account: "1" }
    await store.chats.saveChats(
      account,
      Array.from({ length: CHATS }, (_, at) => ({
        id: String(at + 1),
        title: `Chat ${at + 1}`,
        kind: "group" as const,
        unreadCount: 0,
        lastMessageAt: null,
        participantsCount: null,
      })),
    )
    const big = Math.floor(N / 3)
    const perChat = Math.floor((N - big) / (CHATS - 1))
    await time("seed", async () => {
      let id = 0
      for (let chat = 1; chat <= CHATS; chat++) {
        const count = chat === 1 ? big : perChat
        for (let at = 0; at < count; at += 5_000) {
          const size = Math.min(5_000, count - at)
          await store.messages.saveMessages(
            account,
            String(chat),
            Array.from({ length: size }, (_, k) => {
              id++
              return {
                id: String(id),
                chatId: String(chat),
                senderId: String(200 + (id % 40)),
                senderName: `person ${id % 40}`,
                timestamp: new Date(Date.UTC(2024, 0, 1) + id * 60_000).toISOString(),
                editedAt: null,
                text: `message ${id} about the harbour review and the ${k % 97} ledger lines`,
                outgoing: false,
                attachments: [],
                replyTo: null,
                forwardedFrom: null,
                reactions: null,
              }
            }),
            { via: "history" },
          )
        }
      }
    })
    const vector = new Float32Array([0.5, 0.5, 0.5, 0.5])
    const left = Number(process.env.SCAN_LEFT ?? 2_000)
    await time(`fake embed all but ${left}`, async () => {
      const all = await messagesWithoutVector(store, account, { model: MODEL, budget: Number.MAX_SAFE_INTEGER })
      for (let at = 0; at < all.items.length - left; at += 5_000)
        await store.vectors.saveMessageVectors(
          account,
          MODEL,
          4,
          all.items.slice(at, Math.min(at + 5_000, all.items.length - left)).map((one) => ({ ...one, vector })),
        )
    })
    await time("dropGoneMessages", () => store.vectors.dropGoneMessages(account))
    const day = 25 * 3_600_000
    for (const [round, now] of [
      ["full check (main's scan)", Date.now() + day],
      ["incremental", Date.now() + day + 1],
      ["incremental again", Date.now() + day + 2],
    ] as const) {
      const found = await time(`scan: ${round}, budget 2000`, () =>
        messagesWithoutVector(store, account, { model: MODEL, budget: 2_000, now }),
      )
      process.stdout.write(`  items ${found.items.length}, beyond ${found.beyond}\n`)
      expect(found.items.length + found.beyond).toBe(left)
    }
    await store.messages.saveMessages(
      account,
      "1",
      [
        {
          id: "new-1",
          chatId: "1",
          senderId: "201",
          senderName: "person 1",
          timestamp: new Date().toISOString(),
          editedAt: null,
          text: "one new message",
          outgoing: false,
          attachments: [],
          replyTo: null,
          forwardedFrom: null,
          reactions: null,
        },
      ],
      { via: "history" },
    )
    const found = await time("scan: incremental after one new message", () =>
      messagesWithoutVector(store, account, { model: MODEL, budget: 2_000, now: Date.now() + day + 3 }),
    )
    process.stdout.write(`  items ${found.items.length}, beyond ${found.beyond}\n`)
    await time("scan: full check again, a day later", () =>
      messagesWithoutVector(store, account, { model: MODEL, budget: 2_000, now: Date.now() + 2 * day }),
    )
    if (process.env.SCAN_BUILD === "1") {
      const service = conversationsService(
        storedDeps({ provider: "max", app: { command: "max" } } as Messenger, store, account, {} as SendGuard),
      )
      await time(`build chat 1 (${big} messages)`, () => service.build("1"))
      await time("build chat 1 again, unchanged", () => service.build("1"))
    }
    await time("readiness", () => store.vectors.readiness(account, { model: MODEL }))
    await time("unbuiltGroups", () => store.vectors.unbuiltGroups(account))
    await store.close()
  },
  3_600_000,
)
