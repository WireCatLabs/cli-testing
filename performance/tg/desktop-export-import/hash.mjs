// Hashes what an import leaves in a store, without volatile columns or row ids: node hash.mjs <messages.db>
import { createHash } from "node:crypto"
import { DatabaseSync } from "node:sqlite"

const db = new DatabaseSync(process.argv[2], { readOnly: true })
const queries = {
  chats: `SELECT external_id, kind, title, last_message_at, membership_state, searchable, scope, metadata
          FROM chats ORDER BY external_id`,
  messages: `SELECT c.external_id AS chat, m.external_id, i.external_id AS sender, m.sender_chat_external_id,
                m.sender_name, m.sent_at, m.edited_at, m.deleted_at, m.text, m.reply_to_external_id, m.reply_to,
                m.forward, m.outgoing, m.reactions, m.metadata, m.source, m.mentions, m.thread_external_id
              FROM messages m JOIN chats c ON c.id = m.chat_id LEFT JOIN identities i ON i.id = m.sender_identity_id
              ORDER BY c.external_id, m.external_id`,
  attachments: `SELECT c.external_id AS chat, m.external_id AS message, a.attachable_type, a.position, a.kind, a.mime,
                  a.name, a.title, a.url, a.size, a.width, a.height, a.duration, a.provider_ref, a.local_path, a.text
                FROM attachments a JOIN messages m ON m.id = a.attachable_id AND a.attachable_type = 'message'
                JOIN chats c ON c.id = m.chat_id ORDER BY c.external_id, m.external_id, a.position`,
  identities: `SELECT provider, external_id, username, name, bot, metadata FROM identities
               ORDER BY provider, external_id`,
  chat_revisions: `SELECT c.external_id AS chat, r.field, r.old_value, r.new_value, r.source FROM chat_revisions r
                   JOIN chats c ON c.id = r.chat_id ORDER BY c.external_id, r.id`,
}
const result = {}
for (const [name, sql] of Object.entries(queries)) {
  const hash = createHash("sha256")
  let rows = 0
  for (const row of db.prepare(sql).iterate()) {
    hash.update(JSON.stringify(row))
    hash.update("\n")
    rows++
  }
  result[name] = { rows, sha256: hash.digest("hex").slice(0, 16) }
}
const tables = db.prepare("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name").all()
result.counts = Object.fromEntries(
  tables
    .filter(({ name }) => !name.startsWith("sqlite_") && !/_(data|idx|content|docsize|config)$/.test(name))
    .map(({ name }) => [name, db.prepare(`SELECT count(*) AS n FROM "${name}"`).get().n])
    .filter(([, n]) => n > 0),
)
process.stdout.write(`${JSON.stringify(result, null, 1)}\n`)
