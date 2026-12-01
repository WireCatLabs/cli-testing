// Builds the code_* schema from the design's DDL (ddl-df585ecc.sql: CODE.md's table blocks) plus the stub tables it
// references. CODE_DDL points at another design's DDL file.
import { readFileSync } from "node:fs"
import { DatabaseSync } from "node:sqlite"
import { fileURLToPath } from "node:url"

const DDL = process.env.CODE_DDL ?? fileURLToPath(new URL("./ddl-df585ecc.sql", import.meta.url))

export const docStatements = () =>
  readFileSync(DDL, "utf8")
    .replace(/--[^\n]*/g, "")
    .split(";")
    .map((s) => s.trim())
    .filter(Boolean)

// Shapes from cli-core's docs/storage/schema.md (accounts, mentions): CODE.md references them without DDL.
export const STUBS = [
  `CREATE TABLE accounts (id INTEGER PRIMARY KEY, provider TEXT NOT NULL, external_id TEXT NOT NULL, name TEXT,
    created_at INTEGER NOT NULL, settings TEXT, status TEXT, updated_at INTEGER NOT NULL, scope TEXT NOT NULL,
    organization_id INTEGER, UNIQUE (provider, external_id))`,
  `CREATE TABLE mentions (id INTEGER PRIMARY KEY, kind TEXT NOT NULL, source_type TEXT NOT NULL, source_id INTEGER NOT NULL,
    source_field TEXT NOT NULL, start_offset INTEGER NOT NULL, end_offset INTEGER NOT NULL, value TEXT NOT NULL,
    domain TEXT, method TEXT NOT NULL, version INTEGER NOT NULL, confidence REAL NOT NULL, status TEXT NOT NULL,
    target_type TEXT, target_id INTEGER, author TEXT, created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL,
    UNIQUE (source_type, source_id, source_field, start_offset, kind))`,
  `CREATE INDEX mentions_kind_value ON mentions (kind, value)`,
  `CREATE INDEX mentions_target ON mentions (target_type, target_id) WHERE target_id IS NOT NULL`,
]

// CODE.md names these only in prose; shapes from scripts/schema/columns.mjs fts() and titleFts().
const WORDS = ["change", "review", "comment", "revision", "release", "repository"]
export const FTS = [
  ...WORDS.flatMap((w) => [
    `CREATE VIRTUAL TABLE code_${w}_words USING fts5(normalized_text, content = '', contentless_delete = 1, tokenize = 'unicode61 remove_diacritics 2', prefix = '3')`,
    `CREATE VIRTUAL TABLE code_${w}_words_vocab USING fts5vocab(code_${w}_words, 'col')`,
  ]),
  `CREATE VIRTUAL TABLE code_change_titles_fts USING fts5(title, content='code_changes', content_rowid='id', tokenize='trigram')`,
  `CREATE VIRTUAL TABLE code_repository_names_fts USING fts5(full_name, content='code_repositories', content_rowid='id', tokenize='trigram')`,
]

export const open = (path) => {
  const db = new DatabaseSync(path)
  db.exec("PRAGMA busy_timeout = 5000; PRAGMA journal_mode = WAL; PRAGMA foreign_keys = ON;")
  return db
}

// indexes=false skips CREATE INDEX so the bulk load runs first.
export const createSchema = (db, { indexes = true } = {}) => {
  const failed = []
  const all = [...STUBS, ...docStatements(), ...FTS]
  for (const s of all) {
    if (!indexes && /^CREATE INDEX/i.test(s) && !s.includes("mentions")) continue
    try {
      db.exec(s)
    } catch (e) {
      failed.push({ statement: s.slice(0, 120), error: e.message })
    }
  }
  return { count: all.length, failed }
}

export const docIndexes = () => docStatements().filter((s) => /^CREATE INDEX/i.test(s))

if (import.meta.url === `file://${process.argv[1]}`) {
  const db = open(":memory:")
  const r = createSchema(db)
  const v = db.prepare("select sqlite_version() v").get().v
  console.log(JSON.stringify({ sqlite: v, statements: r.count, docStatements: docStatements().length, failed: r.failed }, null, 2))
  const tables = db.prepare("select type, count(*) n from sqlite_master where name like 'code_%' group by type").all()
  console.log(tables)
}
