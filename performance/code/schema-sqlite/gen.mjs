// Synthetic code store: 3 accounts, 20 repositories, ~300k revisions with a DAG, ~2M revision files, 30k changes.
// Usage: node gen.mjs <db path> [scale=1]
import { rmSync, writeFileSync } from "node:fs"
import { createSchema, docIndexes, open } from "./schema.mjs"

const DB = process.argv[2]
const SCALE = Number(process.argv[3] ?? 1)
const TRUTH = DB.replace(/\.db$/, ".truth.json")
const NOW = Date.UTC(2026, 11, 1)
const DAY = 86_400_000

let seed = 42
const rnd = () => {
  seed |= 0
  seed = (seed + 0x6d2b79f5) | 0
  let t = Math.imul(seed ^ (seed >>> 15), 1 | seed)
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296
}
const int = (a, b) => a + Math.floor(rnd() * (b - a + 1))
const pick = (a) => a[Math.floor(rnd() * a.length)]
const zipf = (n, s = 1.1) => Math.max(0, Math.min(n - 1, Math.floor((n + 1) ** (rnd() ** s)) - 1))
const geom = (mean) => Math.max(1, Math.round(-Math.log(1 - rnd()) * mean))
const sha = () => {
  let s = ""
  for (let i = 0; i < 5; i++) s += Math.floor(rnd() * 2 ** 32).toString(16).padStart(8, "0")
  return s
}

const SYL = ["ka", "lo", "mi", "ra", "ten", "zu", "pre", "vo", "shi", "dar", "nel", "qu", "fo", "gri", "bel", "tor", "an", "ex", "op", "ul"]
const VOCAB = Array.from({ length: 6000 }, () => Array.from({ length: int(2, 4) }, () => pick(SYL)).join(""))
const TECH = ["auth", "session", "token", "cache", "billing", "invoice", "retry", "timeout", "parser", "schema", "index",
  "migration", "install", "setup", "readme", "docs", "ci", "deps", "refactor", "flaky", "test", "login", "oauth", "queue"]
const words = (n) => Array.from({ length: n }, () => (rnd() < 0.25 ? pick(TECH) : VOCAB[zipf(VOCAB.length)])).join(" ")

// Path tree per repository: deep folders, hot files on a Zipf curve, near-miss neighbours of src/auth.
const pathTree = (size) => {
  const tops = ["src", "lib", "test", "docs", "scripts", "packages/core/src", "packages/web/src", "apps/api/src"]
  const out = new Set(["README.md", "docs/install.md", "src/auth", "src/auth.ts", "src/auth-old/legacy.ts",
    "src/auth0/client.ts", "src/billing/invoice.ts", "package.json", "CHANGELOG.md"])
  for (let i = 0; i < 40; i++) out.add(`src/auth/${pick(VOCAB)}/${pick(VOCAB)}.ts`)
  for (let i = 0; i < 40; i++) out.add(`src/billing/${pick(VOCAB)}.ts`)
  while (out.size < size) {
    const depth = int(1, 7)
    const parts = [pick(tops)]
    for (let d = 0; d < depth; d++) parts.push(VOCAB[zipf(200)])
    out.add(`${parts.join("/")}/${pick(VOCAB)}.${pick(["ts", "js", "md", "json", "go", "rb"])}`)
  }
  const list = [...out]
  // hot files first: shuffle the tail only, so README/auth/billing stay among the hot
  for (let i = list.length - 1; i > 120; i--) {
    const j = int(120, i)
    ;[list[i], list[j]] = [list[j], list[i]]
  }
  return list
}

const db = (() => {
  rmSync(DB, { force: true })
  rmSync(`${DB}-wal`, { force: true })
  rmSync(`${DB}-shm`, { force: true })
  const d = open(DB)
  d.exec("PRAGMA foreign_keys = OFF; PRAGMA synchronous = OFF; PRAGMA cache_size = -1000000;")
  const r = createSchema(d, { indexes: false })
  if (r.failed.length) throw new Error(JSON.stringify(r.failed))
  return d
})()

const ins = (table, cols) => {
  const st = db.prepare(`INSERT INTO ${table} (${cols.join(",")}) VALUES (${cols.map(() => "?").join(",")})`)
  return (...v) => st.run(...v)
}
const I = {
  account: ins("accounts", ["id", "provider", "external_id", "created_at", "updated_at", "scope"]),
  repo: ins("code_repositories", ["id", "account_id", "provider", "external_id", "host", "full_name", "full_name_folded", "vcs",
    "default_ref", "description", "normalized_text", "seen_at", "created_at", "updated_at"]),
  ident: ins("code_identities", ["id", "account_id", "external_id", "kind", "login", "login_folded", "email", "seen_at", "created_at", "updated_at"]),
  rev: ins("code_revisions", ["id", "account_id", "repository_id", "external_id", "author_identity_id", "author_name", "author_email",
    "authored_at", "committer_identity_id", "committed_at", "title", "title_folded", "body", "normalized_text", "additions",
    "deletions", "files_count", "files_state", "files_source", "generation", "agent", "seen_at", "created_at", "updated_at"]),
  parent: ins("code_revision_parents", ["revision_id", "position", "repository_id", "parent_external_id", "parent_id"]),
  file: ins("code_revision_files", ["revision_id", "position", "repository_id", "path", "status", "additions", "deletions",
    "committed_at", "author_identity_id"]),
  change: ins("code_changes", ["id", "account_id", "repository_id", "external_id", "number", "title", "title_folded", "body",
    "normalized_text", "state", "author_identity_id", "source_ref", "source_revision_external_id", "target_ref",
    "merge_revision_external_id", "merged_by_identity_id", "external_created_at", "external_updated_at", "first_review_at",
    "approved_at", "merged_at", "closed_at", "files_count", "files_state", "revisions_count", "revisions_state", "agent",
    "seen_at", "created_at", "updated_at"]),
  cfile: ins("code_change_files", ["change_id", "position", "repository_id", "path", "status", "additions", "deletions"]),
  crev: ins("code_change_revisions", ["change_id", "position", "repository_id", "revision_external_id", "revision_id"]),
  review: ins("code_reviews", ["id", "account_id", "change_id", "external_id", "author_identity_id", "state", "body", "normalized_text",
    "submitted_at", "seen_at", "created_at", "updated_at"]),
  comment: ins("code_comments", ["id", "account_id", "repository_id", "external_id", "commentable_type", "commentable_external_id",
    "commentable_id", "review_id", "author_identity_id", "body", "normalized_text", "path", "line", "url", "external_created_at",
    "seen_at", "created_at", "updated_at"]),
  release: ins("code_releases", ["id", "account_id", "repository_id", "external_id", "tag_name", "name", "body", "normalized_text",
    "target_revision_external_id", "published_at", "revisions_state", "seen_at", "created_at", "updated_at"]),
  rel: ins("code_relations", ["account_id", "kind", "from_type", "from_id", "to_type", "target_external_ref", "to_id", "source",
    "evidence", "seen_at", "created_at", "updated_at"]),
  mention: ins("mentions", ["kind", "source_type", "source_id", "source_field", "start_offset", "end_offset", "value", "method",
    "version", "confidence", "status", "target_type", "target_id", "created_at", "updated_at"]),
  words: Object.fromEntries(["change", "review", "comment", "revision", "release", "repository"].map((w) => [w,
    db.prepare(`INSERT INTO code_${w}_words (rowid, normalized_text) VALUES (?, ?)`)])),
}
const word = (w, id, text) => I.words[w].run(id, text)

const ACCOUNTS = [1, 2, 3]
const REPO_SIZES = [150000, 20000, 15000, 12000, 12000, 10000, 9000, 8000, 7000, 7000, 6000, 6000, 5000, 5000, 4000, 4000,
  3500, 3000, 2500, 2000].map((n) => Math.round(n * SCALE))
const REPO_ACCOUNT = REPO_SIZES.map((_, i) => (i < 12 ? 1 : i < 17 ? 2 : 3))
const BOUNDARY_REPO = 3 // its oldest 20% are never stored: a --since-time backfill

const ids = { ident: 0, rev: 0, change: 0, review: 0, comment: 0, release: 0, mention: 0 }
const truth = { repos: [], squash: [], rebasedMid: [], mergeCommitBranch: [], releases: [], reverts: [], backdated: [], future: [] }
const identities = {} // account -> { users: [id], bots: [id], agents: {name:id} }

db.exec("BEGIN")
for (const a of ACCOUNTS) {
  I.account(a, "github", `acct-${a}`, NOW, NOW, a === 3 ? "personal" : "work")
  const users = []
  const bots = []
  for (let u = 0; u < 300; u++) {
    const id = ++ids.ident
    const login = `user${a}x${u}`
    I.ident(id, a, String(100000 + id), "user", login, login, `${login}@example.test`, NOW, NOW, NOW)
    users.push(id)
  }
  for (const b of ["copilot-swe-agent[bot]", "dependabot[bot]", "renovate[bot]", "devin-ai-integration[bot]", "github-actions[bot]"]) {
    const id = ++ids.ident
    I.ident(id, a, String(900000 + id), "bot", b, b.toLowerCase(), null, NOW, NOW, NOW)
    bots.push(id)
  }
  for (let s = 0; s < 100; s++) {
    const id = ++ids.ident
    I.ident(id, a, `email:sig${s}@example.test`, "signature", null, null, `sig${s}@example.test`, NOW, NOW, NOW)
    users.push(id)
  }
  identities[a] = { users, bots }
}
db.exec("COMMIT")

const AGENTS = ["claude-code", "codex", "copilot", "devin", "cursor"]

for (let r = 0; r < REPO_SIZES.length; r++) {
  const repoId = r + 1
  const acct = REPO_ACCOUNT[r]
  const N = REPO_SIZES[r]
  const name = r === 0 ? "org1/monorepo" : `org${acct}/repo${r}`
  const paths = pathTree(r === 0 ? 30000 : Math.max(500, Math.round(N / 3)))
  const { users, bots } = identities[acct]
  const span = (r === 0 ? 5 * 365 : int(1, 4) * 365) * DAY
  let clock = NOW - span
  const step = span / (N * 1.05)
  const tick = () => (clock += step * (0.5 + rnd()))

  const revs = [] // {sha, parents:[idx], t, author, title, body, files:[path], agent}
  const commit = (parents, opts = {}) => {
    tick()
    let t = Math.round(clock)
    if (rnd() < 0.01) {
      t -= int(1, 700) * DAY
      opts.backdated = true
    } else if (rnd() < 0.0003) {
      t += 5 * 365 * DAY
      opts.future = true
    }
    const agent = opts.agent ?? (rnd() < 0.15 ? pick(AGENTS) : null)
    const isFix = rnd() < 0.12
    const title = opts.title ?? `${isFix ? "fix" : pick(["feat", "chore", "refactor", "docs", "test"])}: ${words(int(3, 9))}`
    const files = opts.files ?? (() => {
      const n = Math.min(geom(6.2), 300)
      const s = new Set()
      for (let i = 0; i < n; i++) s.add(paths[zipf(paths.length, 1.25)])
      return [...s]
    })()
    const rev = { sha: sha(), parents, t, author: opts.author ?? pick(users.slice(0, 40).concat(users)), title,
      body: rnd() < 0.5 ? words(int(5, 60)) + (agent === "claude-code" ? "\n\nCo-Authored-By: Claude Opus <noreply@anthropic.com>" : "") : null,
      files, agent }
    revs.push(rev)
    if (opts.backdated) truth.backdated.push([repoId, rev.sha])
    if (opts.future) truth.future.push([repoId, rev.sha])
    return revs.length - 1
  }

  // DAG
  let head = commit([])
  const mainLine = [head]
  const changes = []
  let number = 0
  while (revs.length < N) {
    if (rnd() < 0.3) {
      head = commit([head])
      mainLine.push(head)
      continue
    }
    const long = rnd() < 0.05
    const base = rnd() < 0.1 ? mainLine[Math.max(0, mainLine.length - 1 - int(1, 400))] : head
    const k = long ? int(20, 80) : geom(2.5)
    const agent = rnd() < 0.2 ? pick(AGENTS) : null
    const author = agent === "copilot" ? bots[0] : agent === "devin" ? bots[3] : pick(users)
    let tip = base
    const branch = []
    for (let i = 0; i < k; i++) {
      // occasionally merge main back into a long branch
      tip = long && i > 2 && rnd() < 0.1 ? commit([tip, head], { author, agent, title: "Merge main into branch", files: [] })
        : commit([tip], { author, agent: agent ?? undefined })
      branch.push(tip)
    }
    const fate = rnd()
    const state = fate < 0.85 ? "merged" : fate < 0.95 ? "closed" : "open"
    const method = state !== "merged" ? null : pick(["merge", "squash", "rebase"])
    let mergeIdx = null
    const unionFiles = [...new Set(branch.flatMap((b) => revs[b].files))].slice(0, 3000)
    const changeTitle = `${agent ? "[agent] " : ""}${pick(["feat", "fix", "chore"])}: ${words(int(3, 8))}`
    if (method === "merge") {
      mergeIdx = commit([head, tip], { title: `Merge pull request #${number + 1}`, files: unionFiles.slice(0, 50) })
      truth.mergeCommitBranch.push(...branch.map((b) => [repoId, revs[b].sha, number + 1]))
      head = mergeIdx
      mainLine.push(head)
    } else if (method === "squash") {
      mergeIdx = commit([head], { title: `${changeTitle} (#${number + 1})`, files: unionFiles, author, agent: agent ?? undefined })
      truth.squash.push([repoId, revs[mergeIdx].sha, number + 1])
      head = mergeIdx
      mainLine.push(head)
    } else if (method === "rebase") {
      for (const b of branch) {
        if (revs[b].parents.length > 1) continue
        head = commit([head], { title: revs[b].title, files: revs[b].files, author, agent: agent ?? undefined })
        mainLine.push(head)
        if (b !== branch[branch.length - 1]) truth.rebasedMid.push([repoId, revs[head].sha, number + 1])
      }
      mergeIdx = head
    }
    number++
    changes.push({ number, branch, mergeIdx, state, method, agent, author, title: changeTitle, files: unionFiles })
  }
  // reverts: 2% of merged changes get a revert change later on main
  for (const c of changes) {
    if (c.state !== "merged" || rnd() > 0.02) continue
    head = commit([head], { title: `Revert "${c.title}"`, files: c.files.slice(0, 20) })
    revs[head].body = `This reverts commit ${revs[c.mergeIdx].sha}.`
    revs[head].reverts = c.mergeIdx
    mainLine.push(head)
    number++
    changes.push({ number, branch: [head], mergeIdx: head, state: "merged", method: "squash", agent: null, author: pick(users),
      title: `Revert "${c.title}"`, body: `Reverts #${c.number}`, files: c.files.slice(0, 20), revertsChange: c.number })
    truth.reverts.push([repoId, c.number, number])
  }

  // what is stored: the boundary repo drops its oldest 20%
  const firstStored = r === BOUNDARY_REPO ? Math.floor(revs.length * 0.2) : 0
  const rowId = new Map() // idx -> row id

  // generation: full recompute in topological (creation) order over stored edges
  const gen = new Array(revs.length)
  db.exec("BEGIN")
  I.repo(repoId, acct, "github", String(5000 + repoId), "github.com", name, name.toLowerCase(), "git", "refs/heads/main",
    words(8), `${name} ${words(8)}`, NOW, NOW, NOW)
  word("repository", repoId, `${name.replace("/", " ")} ${words(8)}`)
  for (let i = firstStored; i < revs.length; i++) {
    const v = revs[i]
    const id = ++ids.rev
    rowId.set(i, id)
    let g = v.t
    for (const p of v.parents) if (p >= firstStored) g = Math.max(g, gen[p] + 1)
    gen[i] = g
    const text = `${v.title} ${v.body ?? ""}`.toLowerCase()
    I.rev(id, acct, repoId, v.sha, v.author, "name", "x@example.test", v.t, v.author, v.t, v.title, v.title.toLowerCase(), v.body,
      text, int(0, 300), int(0, 200), v.files.length, "complete", "clone", g, v.agent, NOW, NOW, NOW)
    word("revision", id, text)
    v.parents.forEach((p, pos) => {
      I.parent(id, pos, repoId, revs[p].sha, p >= firstStored ? rowId.get(p) : null)
    })
    v.files.forEach((f, pos) => {
      I.file(id, pos, repoId, f, "modified", int(0, 50), int(0, 30), v.t, v.author)
    })
    if (i % 20000 === 0) {
      db.exec("COMMIT")
      db.exec("BEGIN")
    }
  }
  // changes
  for (const c of changes) {
    const id = ++ids.change
    c.id = id
    const first = revs[c.branch[0]]
    const created = first.t
    const firstReview = created + int(1, 72) * 3600_000
    const merged = c.mergeIdx != null ? revs[c.mergeIdx].t : null
    const body = c.body ?? `${words(int(10, 80))} closes ENG-${int(1, 3000)}`
    I.change(id, acct, repoId, String(7_000_000 + id), c.number, c.title, c.title.toLowerCase(), body, `${c.title} ${body}`.toLowerCase(),
      c.state, c.author, `feature/${c.number}`, revs[c.branch[c.branch.length - 1]].sha, "main", c.mergeIdx != null ? revs[c.mergeIdx].sha : null,
      merged ? pick(users) : null, created, merged ?? created + DAY, firstReview, rnd() < 0.7 ? firstReview + DAY : null, merged,
      c.state === "closed" ? created + 3 * DAY : merged, c.files.length, "complete", c.branch.length, "complete", c.agent, NOW, NOW, NOW)
    word("change", id, `${c.title} ${body}`.toLowerCase())
    c.files.forEach((f, pos) => {
      I.cfile(id, pos, repoId, f, "modified", int(0, 50), int(0, 30))
    })
    c.branch.forEach((b, pos) => {
      I.crev(id, pos, repoId, revs[b].sha, rowId.get(b) ?? null)
    })
    const m = body.match(/ENG-\d+/)
    if (m) I.mention("tracker-key", "code_change", id, "text", 0, 7, m[0], "rules", 1, 1, "linked", "tracker_item", 10000 + Number(m[0].slice(4)), NOW, NOW)
    if (m) I.rel(acct, "closes", "code_change", id, "tracker_item", `linear/1/issue/${m[0]}`, 10000 + Number(m[0].slice(4)), "provider", null, NOW, NOW, NOW)
    if (c.state === "open") {
      for (let q = 0; q < int(1, 3); q++) {
        const who = q === 0 && rnd() < 0.3 ? users[0] : pick(users)
        try {
          I.rel(acct, "review-requested", "code_change", id, "code_identity", String(who), who, "provider", null, NOW, NOW, NOW)
        } catch {}
      }
    }
    // reviews and comments
    const nReviews = int(0, 3)
    let reviewId = null
    for (let q = 0; q < nReviews; q++) {
      reviewId = ++ids.review
      const b = rnd() < 0.5 ? words(int(3, 40)) : null
      I.review(reviewId, acct, id, String(reviewId), pick(users), pick(["approved", "commented", "changes-requested"]), b,
        (b ?? "").toLowerCase(), firstReview + q * 3600_000, NOW, NOW, NOW)
      if (b) word("review", reviewId, b)
    }
    for (let q = 0; q < int(0, 9); q++) {
      const cid = ++ids.comment
      const line = c.files.length && rnd() < 0.6
      const b = words(int(2, 40))
      I.comment(cid, acct, repoId, String(cid), "code_change", String(7_000_000 + id), id, line ? reviewId : null, pick(users), b, b,
        line ? pick(c.files) : null, line ? int(1, 400) : null, `https://github.com/${name}/pull/${c.number}#discussion_r${cid}`,
        created + q * 3600_000, NOW, NOW, NOW)
      word("comment", cid, b)
    }
    if (c.revertsChange) {
      const target = changes.find((x) => x.number === c.revertsChange)
      I.rel(acct, "reverts", "code_change", id, "code_change", `${5000 + repoId}/${7_000_000 + target.id}`, target.id, "rule",
        `Revert "${target.title}"`, NOW, NOW, NOW)
    }
  }
  // revert relations revision -> revision
  for (let i = firstStored; i < revs.length; i++) {
    const v = revs[i]
    if (v.reverts == null) continue
    I.rel(acct, "reverts", "code_revision", rowId.get(i), "code_revision", `${5000 + repoId}/${revs[v.reverts].sha}`,
      rowId.get(v.reverts) ?? null, "rule", v.body, NOW, NOW, NOW)
  }
  // releases every ~300 main-line commits; contains = reachable from the tag, not from the previous tag (git compare)
  const seen = new Uint8Array(revs.length)
  let tagN = 0
  for (let m = 299; m < mainLine.length; m += 300) {
    const tip = mainLine[m]
    const stack = [tip]
    const members = []
    while (stack.length) {
      const x = stack.pop()
      if (seen[x]) continue
      seen[x] = 1
      members.push(x)
      for (const p of revs[x].parents) if (!seen[p]) stack.push(p)
    }
    const relId = ++ids.release
    const tag = `v${Math.floor(tagN / 10) + 1}.${tagN % 10}`
    tagN++
    const notes = words(int(10, 80))
    I.release(relId, acct, repoId, String(relId), tag, tag, notes, notes, revs[tip].sha, revs[tip].t, "complete", NOW, NOW, NOW)
    word("release", relId, notes)
    for (const x of members) {
      if (x < firstStored) continue
      I.rel(acct, "contains", "code_release", relId, "code_revision", `${5000 + repoId}/${revs[x].sha}`, rowId.get(x), "provider",
        null, NOW, NOW, NOW)
    }
    if (repoId === 1 && truth.releases.length < 5 && m > 3000) {
      const memberSet = new Set(members)
      const expected = changes.filter((c) => c.state === "merged" && memberSet.has(c.mergeIdx)).map((c) => c.number)
      truth.releases.push({ repoId, tag, releaseId: relId, changes: expected })
    }
  }
  db.exec("COMMIT")
  truth.repos.push({ repoId, account: acct, name, revisions: revs.length - firstStored, changes: changes.length, firstStored })
  console.log(`repo ${repoId} ${name}: ${revs.length - firstStored} revisions, ${changes.length} changes, ${tagN} releases`)
}

console.log("creating indexes")
const t0 = Date.now()
for (const s of docIndexes()) db.exec(s)
console.log(`indexes ${Date.now() - t0} ms`)
db.exec("PRAGMA foreign_keys = ON")
const fk = db.prepare("PRAGMA foreign_key_check").all().length
console.log({ fkViolations: fk, ...ids })
db.exec("PRAGMA wal_checkpoint(TRUNCATE)")
writeFileSync(TRUTH, JSON.stringify(truth))
db.close()
