// Builds a synthetic store shaped like a multi-account archive: messages over chats in several messenger accounts,
// from many distinct senders (each one a person), mail from many addresses, and notes. Words are Russian and English
// pseudo-words: a Zipf core plus a long tail of rare words, so the vocabulary grows with the archive as a real one does.
// usage: node generate.mjs <cli-core dist> <store path> <messages> [--chats 200] [--accounts 1] [--senders 300]
//          [--mail 0] [--notes 0] [--unindexed]
import { join, resolve } from "node:path"
import { pathToFileURL } from "node:url"
import { parseArgs } from "node:util"

const { positionals, values } = parseArgs({
  allowPositionals: true,
  options: {
    chats: { type: "string", default: "200" },
    accounts: { type: "string", default: "1" },
    senders: { type: "string", default: "300" },
    mail: { type: "string", default: "0" },
    notes: { type: "string", default: "0" },
    unindexed: { type: "boolean", default: false },
  },
})
const [dist, path, totalArg] = positionals
const { openStore } = await import(pathToFileURL(join(resolve(dist), "store/store.js")).href)
const total = Number(totalArg)
const chats = Number(values.chats)
const accounts = Number(values.accounts)
const senders = Number(values.senders)
const mails = Number(values.mail)
const notes = Number(values.notes)

let seed = 42
const random = () => {
  seed = (seed * 1103515245 + 12345) % 2 ** 31
  return seed / 2 ** 31
}
const LATIN = ["ka", "ro", "mi", "te", "lo", "an", "ver", "st", "pl", "or", "en", "us", "ti", "na", "be", "do"]
const CYRILLIC = ["ка", "ро", "ми", "те", "ло", "ан", "вер", "ст", "пл", "ор", "ен", "ус", "ти", "на", "бе", "до"]
const word = () => {
  const set = random() < 0.6 ? CYRILLIC : LATIN
  let w = ""
  const n = 2 + Math.floor(random() * 3)
  for (let i = 0; i < n; i++) w += set[Math.floor(random() * set.length)]
  return w
}
const CORE = Array.from({ length: 20_000 }, word)
const token = () =>
  random() < 0.08
    ? word() + Math.floor(random() * 1000).toString(36)
    : CORE[Math.min(CORE.length - 1, Math.floor(CORE.length ** random()) - 1)]
const text = (min = 3, spread = 25) => Array.from({ length: min + Math.floor(random() * spread) }, token).join(" ")

const store = await openStore({ path })
const start = Date.parse("2020-01-01T00:00:00Z")
const span = Date.parse("2026-12-01T00:00:00Z") - start
const perAccount = Math.ceil(total / accounts)
const chatsPerAccount = Math.ceil(chats / accounts)
let made = 0
for (let a = 0; a < accounts; a++) {
  const account = { provider: "chat", account: String(500 + a) }
  await store.chats.saveChats(
    account,
    Array.from({ length: chatsPerAccount }, (_, i) => ({
      id: String(1000 + i),
      title: `Chat ${a}-${i}`,
      kind: i % 3 === 0 ? "private" : "group",
      unreadCount: 0,
      lastMessageAt: null,
      participantsCount: 10,
    })),
  )
  const perChat = Math.ceil(perAccount / chatsPerAccount)
  for (let c = 0; c < chatsPerAccount && made < total; c++) {
    const chatId = String(1000 + c)
    for (let offset = 0; offset < perChat && made < total; offset += 1000) {
      const n = Math.min(1000, perChat - offset, total - made)
      const batch = Array.from({ length: n }, (_, i) => {
        const sender = 2000 + Math.floor(random() * senders)
        return {
          id: String(offset + i + 1),
          chatId,
          chatTitle: `Chat ${a}-${c}`,
          senderId: String(sender),
          senderName: `Person ${sender}`,
          timestamp: new Date(start + Math.floor(((offset + i) / perChat) * span)).toISOString(),
          editedAt: null,
          text: text(),
          outgoing: random() < 0.3,
          attachments: [],
          replyTo: null,
          forwardedFrom: null,
          reactions: null,
        }
      })
      await store.messages.saveMessages(account, chatId, batch, { via: "synthetic" })
      made += n
    }
  }
}
if (mails > 0) {
  const accountId = await store.accounts.saveAccount(
    { provider: "email", account: "owner@home.example.com" },
    { name: null },
  )
  for (let offset = 0; offset < mails; offset += 500) {
    const threads = Array.from({ length: Math.min(500, mails - offset) }, (_, i) => {
      const n = offset + i
      const from = `sender${Math.floor(random() * senders)}@domain${Math.floor(random() * 2000)}.io`
      const at = start + Math.floor((n / mails) * span)
      return {
        accountId,
        externalId: `t-${n}`,
        now: at,
        emails: [
          {
            externalId: `<m${n}@synthetic.example>`,
            subject: text(2, 6),
            from: { address: from, name: from.split("@")[0] },
            to: [{ address: "owner@home.example.com", name: null }],
            sentAt: at,
            receivedAt: at,
            bodyText: text(20, 200),
          },
        ],
      }
    })
    await store.mail.saveThreads(threads)
  }
}
for (let n = 0; n < notes; n++) await store.notes.addNote({ text: text(10, 150) })
if (!values.unindexed)
  for (;;) {
    const built = await store.searchIndex.upkeep({})
    if (built.done) break
  }
await store.close()
process.stdout.write(`${JSON.stringify({ path, messages: made, chats, accounts, senders, mails, notes })}\n`)
