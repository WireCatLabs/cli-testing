// (1) generation rises under git-walk page order, topological propagation vs deferred pass;
// (2) ancestry rows visited by A's age from the monorepo head; (3) rebased-commit → change by first-parent walk.
// Usage: node extra.mjs <db>
import { readFileSync } from "node:fs"
import { open } from "./schema.mjs"

const DB = process.argv[2]
const db = open(DB)
const truth = JSON.parse(readFileSync(DB.replace(/\.db$/, ".truth.json"), "utf8"))
const NOW = Date.UTC(2026, 11, 1)
const DAY = 86_400_000

class Heap {
  constructor(less) { this.a = []; this.less = less }
  get size() { return this.a.length }
  push(x) {
    const a = this.a; a.push(x); let i = a.length - 1
    while (i > 0) { const p = (i - 1) >> 1; if (!this.less(a[i], a[p])) break; [a[i], a[p]] = [a[p], a[i]]; i = p }
  }
  pop() {
    const a = this.a; const top = a[0]; const last = a.pop()
    if (a.length) {
      a[0] = last; let i = 0
      for (;;) {
        const l = 2 * i + 1, r = l + 1; let m = i
        if (l < a.length && this.less(a[l], a[m])) m = l
        if (r < a.length && this.less(a[r], a[m])) m = r
        if (m === i) break
        ;[a[i], a[m]] = [a[m], a[i]]; i = m
      }
    }
    return top
  }
}

const load = (repo) => {
  const revs = db.prepare("SELECT id, committed_at t, generation g FROM code_revisions WHERE repository_id = ? ORDER BY id").all(repo)
  const byId = new Map(revs.map((r) => [r.id, r]))
  const parents = new Map(revs.map((r) => [r.id, []]))
  const children = new Map(revs.map((r) => [r.id, []]))
  for (const e of db.prepare("SELECT revision_id c, parent_id p FROM code_revision_parents WHERE repository_id = ? AND parent_id IS NOT NULL ORDER BY revision_id, position").iterate(repo)) {
    parents.get(e.c).push(e.p)
    children.get(e.p).push(e.c)
  }
  return { revs, byId, parents, children }
}

// git log order: heads first, then a date-priority queue; a parent is queued when its first child is listed
const gitOrder = ({ revs, byId, parents, children }) => {
  const q = new Heap((x, y) => byId.get(x).t > byId.get(y).t)
  const queued = new Set()
  for (const r of revs) if (children.get(r.id).length === 0) {
    q.push(r.id)
    queued.add(r.id)
  }
  const out = []
  while (q.size) {
    const x = q.pop()
    out.push(x)
    for (const p of parents.get(x)) if (!queued.has(p)) {
      queued.add(p)
      q.push(p)
    }
  }
  return out
}

const generations = (g) => {
  const order = gitOrder(g)
  const stored = new Set()
  const gen = new Map()
  let updates = 0
  const changed = new Set()
  const compute = (id) => {
    let v = g.byId.get(id).t
    for (const p of g.parents.get(id)) if (stored.has(p)) v = Math.max(v, gen.get(p) + 1)
    return v
  }
  for (let i = 0; i < order.length; i += 100) {
    const page = order.slice(i, i + 100)
    for (const id of page) stored.add(id)
    for (const id of [...page].sort((a, b) => a - b)) gen.set(id, compute(id))
    // rises pushed down in topological order (row id is topological in this store), each child once per pass
    const heap = new Heap((x, y) => x < y)
    const inHeap = new Set()
    for (const id of page) for (const c of g.children.get(id)) if (stored.has(c) && !inHeap.has(c) && !page.includes(c)) {
      heap.push(c)
      inHeap.add(c)
    }
    while (heap.size) {
      const c = heap.pop()
      inHeap.delete(c)
      const v = compute(c)
      if (v > gen.get(c)) {
        gen.set(c, v)
        updates++
        changed.add(c)
        for (const k of g.children.get(c)) if (!inHeap.has(k)) {
          heap.push(k)
          inHeap.add(k)
        }
      }
    }
  }
  let mismatch = 0
  for (const r of g.revs) if (gen.get(r.id) !== r.g) mismatch++
  return { revisions: g.revs.length, pages: Math.ceil(order.length / 100), riseUpdates: updates, distinctRisen: changed.size,
    deferredWrites: g.revs.length, mismatchVsFull: mismatch }
}

const out = { generations: {}, ageWalk: [], rebase: {} }
if (!process.env.SKIP_GEN) for (const repo of [1, 13]) out.generations[repo] = generations(load(repo))

// ancestry rows visited, B = monorepo head (newest non-future main revision), A on its first-parent line at an age
const visited = db.prepare(`WITH RECURSIVE walk(id) AS (SELECT :b UNION
  SELECT p.parent_id FROM code_revision_parents p JOIN walk w ON p.revision_id = w.id
  JOIN code_revisions r ON r.id = p.parent_id WHERE r.generation IS NULL OR r.generation >= :generation_of_a)
  SELECT count(*) n FROM walk`)
const b = db.prepare("SELECT id FROM code_revisions WHERE repository_id = 1 AND committed_at <= ? ORDER BY id DESC LIMIT 1").get(NOW).id
const firstParent = db.prepare("SELECT parent_id FROM code_revision_parents WHERE revision_id = ? AND position = 0")
const rev = db.prepare("SELECT committed_at t, generation g FROM code_revisions WHERE id = ?")
for (const [label, days] of [["1 week", 7], ["1 month", 30], ["3 months", 90], ["6 months", 182], ["1 year", 365]]) {
  // ages from B's own time; a backdated revision (older than its child by a day or more) does not end the walk
  const tB = rev.get(b).t
  let a = b
  let steps = 0
  for (;;) {
    const p = firstParent.get(a)?.parent_id
    if (!p) break
    const ok = rev.get(p).t <= tB - days * DAY && rev.get(p).t > rev.get(a).t - DAY
    a = p
    steps++
    if (ok) break
  }
  const s = process.hrtime.bigint()
  const n = visited.get({ b, generation_of_a: rev.get(a).g }).n
  out.ageWalk.push({ age: label, firstParentSteps: steps, genGapDays: +((rev.get(b).g - rev.get(a).g) / DAY).toFixed(1), visited: n, ms: +(Number(process.hrtime.bigint() - s) / 1e6).toFixed(1) })
}

// rebased commits: walk the first parent back from the merge revision revisions_count steps; keep title+author matches
const changes = db.prepare(`SELECT c.id, c.number, c.repository_id, c.revisions_count k, m.id merge_id FROM code_changes c
  JOIN code_revisions m ON m.repository_id = c.repository_id AND m.external_id = c.merge_revision_external_id
  WHERE c.state = 'merged' AND c.repository_id = 1`).all()
const own = db.prepare(`SELECT v.title, v.author_identity_id a FROM code_change_revisions cr JOIN code_revisions v ON v.id = cr.revision_id
  WHERE cr.change_id = ?`)
const info = db.prepare("SELECT external_id s, title, author_identity_id a FROM code_revisions WHERE id = ?")
const mapped = new Map() // sha -> change number
for (const c of changes) {
  const keys = new Set(own.all(c.id).map((r) => `${r.a}\u0000${r.title}`))
  let x = c.merge_id
  for (let i = 0; i < c.k && x; i++) {
    const r = info.get(x)
    if (keys.has(`${r.a}\u0000${r.title}`) && x !== c.merge_id) mapped.set(r.s, c.number)
    x = firstParent.get(x)?.parent_id
  }
}
const want = truth.rebasedMid.filter(([r]) => r === 1)
const wantSet = new Set(want.map(([, s, n]) => `${s}#${n}`))
let hit = 0
for (const [, s, n] of want) if (mapped.get(s) === n) hit++
let falseMatches = 0
for (const [s, n] of mapped) if (!wantSet.has(`${s}#${n}`)) falseMatches++
out.rebase = { repo: 1, rebasedNotLast: want.length, found: hit, recallPct: +((100 * hit) / want.length).toFixed(1), mapped: mapped.size, falseMatches,
  note: "match on title + author only; gen.mjs does not keep authored_at on replayed commits" }
console.log(JSON.stringify(out, null, 1))
