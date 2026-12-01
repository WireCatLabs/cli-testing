// Generations (corrected commit date) under newest-first paged ingest vs full recompute; the doc's ancestry SQL vs
// brute-force reachability; rows visited. Usage: node ancestry.mjs <db>
import { readFileSync } from "node:fs"
import { open } from "./schema.mjs"

const DB = process.argv[2]
const db = open(DB)
const truth = JSON.parse(readFileSync(DB.replace(/\.db$/, ".truth.json"), "utf8"))
let seed = 7
const rnd = () => {
  seed = (seed * 16807) % 2147483647
  return (seed - 1) / 2147483646
}
const pick = (a) => a[Math.floor(rnd() * a.length)]

const ANCESTRY = `WITH RECURSIVE walk(id) AS (
  SELECT :b
  UNION
  SELECT p.parent_id FROM code_revision_parents p
  JOIN walk w ON p.revision_id = w.id
  JOIN code_revisions r ON r.id = p.parent_id
  WHERE r.generation IS NULL OR r.generation >= :generation_of_a
)`
const exists = db.prepare(`${ANCESTRY} SELECT EXISTS (SELECT 1 FROM walk WHERE id = :a) AS yes`)
const visited = db.prepare(`${ANCESTRY} SELECT count(*) AS n FROM walk`)
const plan = db.prepare(`EXPLAIN QUERY PLAN ${ANCESTRY} SELECT EXISTS (SELECT 1 FROM walk WHERE id = :a)`).all().map((r) => r.detail)

const load = (repo) => {
  const revs = db.prepare("SELECT id, committed_at t, generation g FROM code_revisions WHERE repository_id = ? ORDER BY id").all(repo)
  const parents = new Map(revs.map((r) => [r.id, []]))
  const children = new Map(revs.map((r) => [r.id, []]))
  for (const e of db.prepare("SELECT revision_id c, parent_id p FROM code_revision_parents WHERE repository_id = ? AND parent_id IS NOT NULL").iterate(repo)) {
    parents.get(e.c).push(e.p)
    children.get(e.p).push(e.c)
  }
  return { revs, parents, children, byId: new Map(revs.map((r) => [r.id, r])) }
}

// 1. newest-first pages of 100, generations filled from stored parents, rises pushed down to children (doc's rule)
const pagedGenerations = ({ revs, parents, children }) => {
  const gen = new Map()
  const stored = new Set()
  let pushes = 0
  const order = [...revs].sort((a, b) => b.t - a.t || b.id - a.id) // GitHub lists commits newest first
  for (let i = 0; i < order.length; i += 100) {
    const page = order.slice(i, i + 100)
    for (const r of page) stored.add(r.id)
    // within a page, parents before children: ascending id is topological here
    for (const r of [...page].sort((a, b) => a.id - b.id)) {
      let g = r.t
      for (const p of parents.get(r.id)) if (stored.has(p)) g = Math.max(g, gen.get(p) + 1)
      gen.set(r.id, g)
    }
    const queue = page.map((r) => r.id)
    while (queue.length) {
      const p = queue.pop()
      for (const c of children.get(p)) {
        if (!stored.has(c)) continue
        let g = revsById.get(c).t
        for (const q of parents.get(c)) if (stored.has(q)) g = Math.max(g, gen.get(q) + 1)
        if (g > gen.get(c)) {
          gen.set(c, g)
          queue.push(c)
          pushes++
        }
      }
    }
  }
  return { gen, pushes }
}
let revsById

const reachable = ({ parents }, b) => {
  const seen = new Set([b])
  const stack = [b]
  while (stack.length) for (const p of parents.get(stack.pop())) if (!seen.has(p)) {
    seen.add(p)
    stack.push(p)
  }
  return seen
}

const median = (a) => [...a].sort((x, y) => x - y)[Math.floor(a.length / 2)]
const time = (fn) => {
  fn()
  const t = []
  for (let i = 0; i < 5; i++) {
    const s = process.hrtime.bigint()
    fn()
    t.push(Number(process.hrtime.bigint() - s) / 1e6)
  }
  return median(t)
}

const report = { plan, repos: [] }
for (const repo of [1, 4, 13]) {
  const g = load(repo)
  revsById = g.byId
  console.error("repo", repo, "loaded", new Date().toISOString())
  const { gen, pushes } = pagedGenerations(g)
  console.error("generations done", new Date().toISOString())
  let mismatch = 0
  let invariantBroken = 0
  for (const r of g.revs) if (gen.get(r.id) !== r.g) mismatch++
  for (const [c, ps] of g.parents) for (const p of ps) if (!(g.byId.get(c).g > g.byId.get(p).g)) invariantBroken++
  const boundary = db.prepare("SELECT DISTINCT revision_id id FROM code_revision_parents WHERE repository_id = ? AND parent_id IS NULL").all(repo).map((r) => r.id)
    .filter((id) => g.parents.get(id).length === 0 && db.prepare("SELECT count(*) n FROM code_revision_parents WHERE revision_id = ?").get(id).n > 0)

  const ids = g.revs.map((r) => r.id)
  const recent = ids.slice(Math.floor(ids.length * 0.7))
  const shaIds = new Map(db.prepare("SELECT external_id s, id FROM code_revisions WHERE repository_id = ?").all(repo).map((r) => [r.s, r.id]))
  const backdated = truth.backdated.filter(([r]) => r === repo).map(([, s]) => shaIds.get(s)).filter(Boolean)
  const future = truth.future.filter(([r]) => r === repo).map(([, s]) => shaIds.get(s)).filter(Boolean)
  const byGen = [...g.revs].sort((a, b) => a.g - b.g)
  const genRank = new Map(byGen.map((r, i) => [r.id, i]))

  const pairs = []
  const N = repo === 1 ? 120 : 60
  for (let i = 0; i < N; i++) {
    const b = pick(recent)
    const anc = reachable(g, b)
    const ancList = [...anc]
    const depthPick = ancList[Math.min(ancList.length - 1, Math.floor(ancList.length * rnd() ** 3))] // mostly near
    pairs.push({ kind: "ancestor", a: depthPick, b, truth: true })
    // near-miss: a non-ancestor with a close generation
    const k = genRank.get(b)
    for (let d = 1; d < 400; d++) {
      const cand = byGen[k - d]
      if (cand && !anc.has(cand.id)) {
        pairs.push({ kind: "near-miss", a: cand.id, b, truth: false })
        break
      }
    }
    if (backdated.length) {
      const a = pick(backdated)
      pairs.push({ kind: "backdated-A", a, b, truth: anc.has(a) })
      // B a child-side descendant of a backdated commit
      const kid = g.children.get(a)?.[0]
      if (kid) {
        const ancKid = reachable(g, kid)
        const a2 = ancList[Math.floor(rnd() * ancList.length)]
        pairs.push({ kind: "backdated-B", a: a2, b: kid, truth: ancKid.has(a2) })
      }
    }
    if (i % 10 === 0) pairs.push({ kind: "A=B", a: b, b, truth: true })
    if (boundary.length && i % 4 === 0) {
      const a = pick(boundary)
      pairs.push({ kind: "boundary-A", a, b, truth: anc.has(a) })
    }
    if (future.length && i % 6 === 0) {
      const a = pick(future)
      pairs.push({ kind: "future-A", a, b, truth: anc.has(a) })
    }
  }
  const byKind = {}
  let wrong = 0
  for (const p of pairs) {
    const ga = g.byId.get(p.a).g
    const got = exists.get({ a: p.a, b: p.b, generation_of_a: ga }).yes === 1
    const n = visited.get({ b: p.b, generation_of_a: ga }).n
    byKind[p.kind] ??= { pairs: 0, wrong: 0, trueCount: 0, visited: [], ms: [] }
    const k = byKind[p.kind]
    k.pairs++
    if (p.truth) k.trueCount++
    if (got !== p.truth) {
      k.wrong++
      wrong++
    }
    k.visited.push(n)
    if (k.ms.length < 15) k.ms.push(time(() => exists.get({ a: p.a, b: p.b, generation_of_a: ga })))
  }
  for (const k of Object.values(byKind)) {
    const v = k.visited.sort((x, y) => x - y)
    k.visited = { median: median(v), p90: v[Math.floor(v.length * 0.9)], max: v.at(-1) }
    k.ms = { median: +median(k.ms).toFixed(2), max: +Math.max(...k.ms).toFixed(2) }
  }
  // does EXISTS stop the walk early? a deep positive: time EXISTS vs the full count for the same pair
  const b = recent.at(-1)
  const anc = [...reachable(g, b)]
  const deep = anc[Math.floor(anc.length * 0.5)]
  const gd = g.byId.get(deep).g
  const early = {
    visitedFull: visited.get({ b, generation_of_a: gd }).n,
    existsMs: +time(() => exists.get({ a: deep, b, generation_of_a: gd })).toFixed(2),
    countMs: +time(() => visited.get({ b, generation_of_a: gd })).toFixed(2),
  }
  report.repos.push({ repo, revisions: g.revs.length, generation: { pagedVsFull: mismatch, invariantBroken, risesPushed: pushes,
    boundaryRevisions: boundary.length, backdated: backdated.length, future: future.length }, pairs: pairs.length, wrong, byKind, early })
}
console.log(JSON.stringify(report, null, 1))
