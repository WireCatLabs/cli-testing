// Synthetic Telegram Desktop JSON export: invented names and texts only, deterministic for a given seed.
// node gen-export.mjs <split|whole> <outDir>
import { closeSync, mkdirSync, openSync, writeSync } from "node:fs"
import { join } from "node:path"

const [mode, outDir] = process.argv.slice(2)
const OWNER = 1

let seed = 42
const rand = () => {
  seed = (seed * 1103515245 + 12345) % 2147483648
  return seed / 2147483648
}
const pick = (list) => list[Math.floor(rand() * list.length)]

const FIRST = ["Ana", "Bruno", "Carla", "Dario", "Elena", "Fyodor", "Galina", "Hugo", "Irina", "Jaime", "Ксения", "Лев"]
const LAST = ["Quilez", "Mestre", "Ferrer", "Orlov", "Petrova", "Sanz", "Volkova", "Тихонов", "Белова", "Roig"]
const people = Array.from({ length: 300 }, (_, i) => ({ id: 1000 + i, name: `${pick(FIRST)} ${pick(LAST)} ${i}` }))
const WORDS = (
  "lorem ipsum dolor sit amet synthetic plan meeting tomorrow привет как дела встреча завтра отчёт " +
  "café niño 🙂 🚀 👍🏽 文字 test export batch release coffee train ticket договор счёт"
).split(" ")
const sentence = (n) => Array.from({ length: n }, () => pick(WORDS)).join(" ")

let unixtime = 1_600_000_000
const message = (chat, id, opts = {}) => {
  unixtime += 1 + Math.floor(rand() * 30)
  const from = opts.from ?? (rand() < 0.15 ? { id: OWNER, name: "Owner Synthetic" } : pick(chat.members))
  const r = rand()
  const base = {
    id,
    type: "message",
    date: new Date(unixtime * 1000).toISOString().slice(0, 19),
    date_unixtime: String(unixtime),
    from: from.name,
    from_id: opts.fromId ?? `user${from.id}`,
  }
  if (r < 0.03)
    return {
      id,
      type: "service",
      date: base.date,
      date_unixtime: base.date_unixtime,
      actor: from.name,
      actor_id: `user${from.id}`,
      action: "invite_members",
      members: [pick(people).name],
      text: "",
      text_entities: [],
    }
  const text = sentence(3 + Math.floor(rand() * 40))
  const out = { ...base }
  if (rand() < 0.1) {
    out.edited = base.date
    out.edited_unixtime = String(unixtime + 60)
  }
  if (id > 5 && rand() < 0.2) out.reply_to_message_id = id - 1 - Math.floor(rand() * 5)
  if (rand() < 0.05) {
    const who = pick(people)
    out.forwarded_from = who.name
    out.forwarded_from_id = `user${who.id}`
  }
  if (r < 0.1) {
    out.photo = "(File not included. Change data exporting settings to download.)"
    out.width = 1280
    out.height = 720
  } else if (r < 0.14) {
    out.file = "(File not included. Change data exporting settings to download.)"
    out.file_name = `doc_${id}.pdf`
    out.file_size = 1000 + id
    out.mime_type = "application/pdf"
  } else if (r < 0.15) {
    out.file = `stickers/sticker_${id}.webp`
    out.media_type = "sticker"
    out.width = 512
    out.height = 512
  } else if (r < 0.155) {
    out.poll = {
      question: "¿Cuándo?",
      total_voters: 3,
      answers: [
        { text: "hoy", voters: 2 },
        { text: "mañana", voters: 1 },
      ],
    }
  } else if (r < 0.158) {
    out.contact_information = { first_name: "Синтетик", last_name: "Contacto", phone_number: "+00 111 2222" }
  }
  if (rand() < 0.2) {
    const who = pick(people)
    out.text = [text, " ", { type: "mention_name", text: who.name, user_id: who.id }, " ", { type: "bold", text: "ok" }]
    out.text_entities = [
      { type: "plain", text },
      { type: "plain", text: " " },
      { type: "mention_name", text: who.name, user_id: who.id },
      { type: "plain", text: " " },
      { type: "bold", text: "ok" },
    ]
  } else {
    out.text = text
    out.text_entities = [{ type: "plain", text }]
  }
  return out
}

const members = (n) => Array.from({ length: n }, () => pick(people))
const chats = [
  {
    section: "chats",
    name: "Synthetic Huge Supergroup",
    type: "public_supergroup",
    id: 1_500_000_001,
    count: 290_000,
    members: members(120),
    part: 1,
  },
  {
    section: "chats",
    name: null,
    type: "saved_messages",
    id: OWNER,
    count: 15_000,
    members: [{ id: OWNER, name: "Owner Synthetic" }],
    part: 2,
  },
  {
    section: "chats",
    name: "Ana Quilez 0",
    type: "personal_chat",
    id: 1000,
    count: 60_000,
    members: [people[0]],
    part: 2,
  },
  {
    section: "chats",
    name: "Synthetic Channel DM",
    type: "personal_chat",
    id: 1_600_000_002,
    count: 5_000,
    members: [{ id: OWNER, name: "Owner Synthetic" }],
    channelLast: true,
    part: 2,
  },
  {
    section: "chats",
    name: "Old basic group",
    type: "private_group",
    id: 555_000,
    count: 80_000,
    members: members(20),
    part: 2,
  },
  { section: "chats", name: "Synthetic Bot", type: "bot_chat", id: 1001, count: 3_000, members: [people[1]], part: 3 },
  {
    section: "chats",
    name: "Mid supergroup",
    type: "private_supergroup",
    id: 1_500_000_003,
    count: 170_000,
    members: members(60),
    part: 3,
  },
  { section: "chats", name: "Empty chat", type: "personal_chat", id: 1002, count: 0, members: [people[2]], part: 3 },
  { section: "chats", name: "Unknown kind", type: "something_new", id: 1003, count: 50, members: [people[3]], part: 3 },
  {
    section: "chats",
    name: "News channel",
    type: "public_channel",
    id: 1_500_000_004,
    count: 150_000,
    channel: true,
    members: [],
    part: 4,
  },
  {
    section: "chats",
    name: "Team chat",
    type: "private_supergroup",
    id: 1_500_000_005,
    count: 80_000,
    members: members(30),
    part: 4,
  },
  {
    section: "left_chats",
    name: "Left announcements",
    type: "private_channel",
    id: 1_500_000_006,
    count: 40_000,
    channel: true,
    members: [],
    part: 4,
  },
  {
    section: "left_chats",
    name: "Left group",
    type: "private_supergroup",
    id: 1_500_000_007,
    count: 30_000,
    members: members(25),
    part: 4,
  },
]

const indent = (json, depth) => json.replaceAll("\n", `\n${" ".repeat(depth)}`)

const writeExport = (path, selected) => {
  const fd = openSync(path, "w")
  let buffer = ""
  const out = (text) => {
    buffer += text
    if (buffer.length > 1 << 20) {
      writeSync(fd, buffer)
      buffer = ""
    }
  }
  out('{\n "about": "Here is the data you requested.",\n')
  out(
    ` "personal_information": ${indent(JSON.stringify({ user_id: OWNER, first_name: "Owner", last_name: "Synthetic", phone_number: "+00 000 0000" }, null, 1), 1)},\n`,
  )
  out(
    ` "contacts": ${indent(JSON.stringify({ about: "contacts", list: people.slice(0, 50).map((p) => ({ user_id: p.id, first_name: p.name, last_name: "", phone_number: "+00", date: "2020-01-01T00:00:00", date_unixtime: "1577836800" })) }, null, 1), 1)},\n`,
  )
  for (const section of ["chats", "left_chats"]) {
    out(` "${section}": {\n  "about": "list",\n  "list": [`)
    const list = selected.filter((chat) => chat.section === section)
    list.forEach((chat, index) => {
      seed = chat.id % 2147483647
      unixtime = 1_600_000_000
      out(
        `${index ? "," : ""}\n   {\n    "name": ${JSON.stringify(chat.name)},\n    "type": "${chat.type}",\n    "id": ${chat.id},\n    "messages": [`,
      )
      for (let i = 0; i < chat.count; i++) {
        const id = chat.type === "private_supergroup" && i < 100 ? -999_000 + i : i + 1
        const opts = chat.channel
          ? { from: { id: chat.id, name: chat.name }, fromId: `channel${chat.id}` }
          : chat.channelLast && i === chat.count - 1
            ? { from: { id: chat.id, name: chat.name }, fromId: `channel${chat.id}` }
            : {}
        out(`${i ? "," : ""}\n     ${indent(JSON.stringify(message(chat, id, opts), null, 1), 5)}`)
      }
      out(`${chat.count ? "\n    " : ""}]\n   }`)
    })
    out(`${list.length ? "\n  " : ""}]\n },\n`)
  }
  out(' "other_data": {}\n}\n')
  writeSync(fd, buffer)
  closeSync(fd)
}

mkdirSync(outDir, { recursive: true })
if (mode === "whole") writeExport(join(outDir, "whole.json"), chats)
else
  for (const part of [1, 2, 3, 4])
    writeExport(
      join(outDir, `part${part}.json`),
      chats.filter((chat) => chat.part === part),
    )
