// Bytes per message of `messages list` in a pipe: the default JSON, `--brief`, and `--json=<three fields>`.
//
//   node brief-list.ts <cli-core dir with dist/ and node_modules/>
//
// Fifty invented messages of a big public job group, shaped as tg 0.147 maps a Telegram message (views, forwards,
// link and reply graph in provider_metadata, reactions, edits, quoted replies, photos and files). They go through
// cli-core's own `messages list` (the shared command every messenger CLI mounts) on its fake adapter, piped, so the
// bytes are what an agent reads. Nothing here reads a real account or store.
import { mkdtempSync } from "node:fs"
import { tmpdir } from "node:os"
import { join } from "node:path"

const [root] = process.argv.slice(2)
if (!root) throw new Error("usage: node brief-list.ts <cli-core dir>")
const load = (path: string) => import(join(root, path))
const { captureStreams } = await import(join(root, "node_modules/@wirecat/cli-base/dist/index.js"))
const { fakeAdapter } = await load("dist/kit/fake.js")
const { contractSeed } = await load("dist/kit/seed.js")
const { run } = await load("dist/cli/program.js")
const { settingsFor } = await load("dist/cli/settings.js")
const { messagesCommand } = await load("dist/cli/messenger/messages-command.js")

const COUNT = 50
const POSTS = [
  "Ищу дизайнера для лендинга, бюджет обсуждаем, пишите в личку с портфолио",
  "Нужен UX/UI дизайнер на проект мобильного приложения, удалённо, 2-3 месяца",
  "Looking for a motion designer for a 30s product video, paid, DM me",
]
const ADS = [
  "Делаю сайты на Tilda под ключ от 15 000 ₽, сроки от 3 дней, портфолио по ссылке в профиле, пишите!",
  "Таргетолог с опытом 5 лет. Настрою рекламу ВК и Telegram Ads, первые лиды через 3 дня. Кейсы в канале.",
  "Курс по Figma со скидкой 50% только до пятницы, переходите по ссылке и забирайте бонусы",
]
const at = (minute: number) => new Date(Date.UTC(2026, 11, 10, 9, minute)).toISOString()

const seed = contractSeed()
const chat = seed.chats[0]
chat.title = "Фриланс: дизайн и маркетинг"
chat.participantsCount = 48_000
seed.messages = Array.from({ length: COUNT }, (_, index) => {
  const id = String(90_000 + index)
  const post = index % 5 === 0
  const text = post ? (POSTS[index % 3] as string) : `${ADS[index % 3]} @seller_${index}`
  const sender = String(700_000_000 + index)
  return {
    id,
    chatId: chat.id,
    senderId: sender,
    senderName: `Участник ${index}`,
    senderUsername: `member_${index}`,
    timestamp: at(index),
    editedAt: index % 5 === 1 ? at(index + 1) : null,
    text,
    outgoing: false,
    attachments:
      index % 10 === 3
        ? [{ kind: "photo", width: 1280, height: 720, size: 183_204, mime: "image/jpeg" }]
        : index % 10 === 7
          ? [{ kind: "file", name: "price.pdf", size: 402_113, mime: "application/pdf" }]
          : [],
    replyTo:
      index % 4 === 2
        ? {
            id: String(90_000 + index - 1),
            senderId: String(700_000_000 + index - 1),
            senderName: `Участник ${index - 1}`,
            timestamp: at(index - 1),
            text: POSTS[index % 3],
            attachments: [],
            outgoing: false,
          }
        : null,
    ...(index % 4 === 2 ? { replyToId: String(90_000 + index - 1) } : {}),
    forwardedFrom: null,
    reactions:
      index % 3 === 0
        ? [
            { emoji: "👍", count: 4 },
            { emoji: "🔥", count: 1 },
          ]
        : null,
    providerMetadata: {
      views: 1200 + index,
      forwards: index % 7,
      link: `https://t.me/example_freelance/${id}`,
      graph: { version: 1, reply: index % 4 === 2 ? { chatId: chat.id, messageId: String(90_000 + index - 1) } : null },
    },
  }
})

const app = { command: "tg", appName: "tg-cli", envPrefix: "TGX", description: "fixture", version: "0" }
const list = async (...flags: string[]): Promise<{ bytes: number; items: number }> => {
  const home = mkdtempSync(join(tmpdir(), "brief-list-"))
  const streams = captureStreams()
  const code = await run(
    ["messages", "list", chat.id, "--limit", String(COUNT), ...flags],
    {
      app,
      commands: () => [
        messagesCommand({
          app,
          provider: "telegram",
          resolveSettings: settingsFor(app).resolveSettings,
          chatArgument: "a chat",
          connect: async () => fakeAdapter(seed),
        }),
      ],
    },
    {
      streams,
      tty: false,
      // The shared WireCat store is found by its own WIRECAT_* folders, not the tool's: without them the fixture's
      // messages landed in the owner's real store (2026-12-11).
      env: {
        TGX_PROFILE: "bench",
        TGX_STATE_DIR: join(home, "state"),
        TGX_CONFIG_DIR: join(home, "config"),
        WIRECAT_STATE_DIR: join(home, "wirecat-state"),
        WIRECAT_CONFIG_DIR: join(home, "wirecat-config"),
        HOME: home,
        XDG_DATA_HOME: join(home, ".local/share"),
        XDG_STATE_HOME: join(home, ".local/state"),
        XDG_CONFIG_HOME: join(home, ".config"),
      },
    },
  )
  if (code !== 0) throw new Error(`exit ${code}: ${streams.stderr.join("")}`)
  const out = streams.stdout.join("")
  return { bytes: Buffer.byteLength(out), items: JSON.parse(out).items.length }
}

const rows = [
  ["piped, default", await list()],
  ["--brief", await list("--brief")],
  ["--json=items.ref,items.timestamp,items.text", await list("--json=items.ref,items.timestamp,items.text")],
] as const
const base = rows[0][1].bytes
process.stdout.write(
  "| Output | bytes | messages | bytes per message | vs default |\n| --- | ---: | ---: | ---: | ---: |\n",
)
for (const [name, { bytes, items }] of rows)
  process.stdout.write(
    `| ${name} | ${bytes.toLocaleString("en")} | ${items} | ${Math.round(bytes / items)} | ` +
      `${bytes === base ? "-" : `${Math.round((100 * (bytes - base)) / base)}%`} |\n`,
  )
