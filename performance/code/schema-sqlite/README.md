# The code domain in SQLite: query plans, times and correctness on a synthetic store

Measured 2026-12-01 on the design of cli-core's `code_*` tables in
[cli-core PR #3539](https://github.com/WireCatLabs/cli-core/pull/3539), `docs/dev/CODE.md` at commit `df585ecc1`.

## Why it was run

gthb, the WireCat CLI for GitHub, keeps pull requests, commits, reviews and releases in a new provider-neutral
`code_*` domain in cli-core's SQLite store. The gthb plan lists 19 questions (Q1–Q19) that the store must answer
offline, with zero GitHub calls: "who changed `src/auth/` in the last 3 months, and why?", "which sha came from which
PR?", "what went into release v2.4?", and so on.

The design doc mapped each question to an index and argued its plan on paper. The design review needed real plans,
real times and real answers before the schema PR, because a schema mistake found after release costs a migration.
The questions:

1. Does the doc's DDL run as written?
2. Does every Q1–Q19 query use an index, and how long does it take on a store of a large organisation's size?
3. Are the answers right: path folders, short shas, sha → PR, release → PRs, ancestry with generations?
4. What do writes cost, and how big is the store?

It fed the review of PR #3539 and the revised design (second section below).

## Setup

- **Runtime**: Node 24.19.0, `node:sqlite`, SQLite 3.53.3 ([00-env.txt](results/00-env.txt), [01-ddl.txt](results/01-ddl.txt)). The store's own pragmas: WAL, `foreign_keys = ON`,
  `busy_timeout = 5000`, the default cache for queries. No `ANALYZE`, because cli-core does not run it.
- **Machine**: AMD Ryzen AI 9 HX 370 (24 threads), 59 GB RAM, Linux 7.0. Other sessions' builds shared the machine:
  `free -g` during the runs showed 15–17 GB used and 10–11 GB of swap in use
  ([02-gen.txt](results/02-gen.txt), [08-write.txt](results/08-write.txt)). Read single milliseconds as rough: the
  same OR query took 21.8 ms in one run and 37.3 ms in another. The plans and the row counts are exact.
- **Times**: warm, the median of 5 runs after one unmeasured run, except the age walk (one run each) and the write
  test (one run each).
- **Schema**: [ddl-df585ecc.sql](ddl-df585ecc.sql) holds the doc's four table blocks, copied verbatim. All 49
  statements run ([01-ddl.txt](results/01-ddl.txt)). [schema.mjs](schema.mjs) adds what the doc references but
  does not define: `accounts` and `mentions` in cli-core's shape (`docs/storage/schema.md`), and the six word
  indexes in the shape of cli-core's `scripts/schema/columns.mjs` (the doc names them only in prose).

### Data

Synthetic, from [gen.mjs](gen.mjs) with a fixed seed (42). Nothing comes from GitHub or from anyone's account.

- 3 accounts, 20 repositories: one monorepo of 150,378 commits and 19 repositories of 2,000 to 20,000. 300 users, 5
  bots and 100 email-only identities per account.
- **A commit graph with all three merge methods.** At each step the generator makes a direct main-line commit
  (30%) or a branch (70%): short branches average 2.5 commits, 5% are long (20–80 commits, with main merged back
  in). 85% of PRs merge, 10% close, 5%
  stay open. Merges are split evenly between merge commits, squash and rebase.
- **Hard cases on purpose**: 1% of commits are backdated (1–700 days), 0.03% are dated 5 years in the future, one
  repository stores only its newest 80% (a backfill boundary), 2% of merged PRs are reverted later.
- **Paths**: a tree of 30,000 paths in the monorepo, deep folders, hot files on a Zipf curve, about 6 files per
  commit. Near-miss neighbours of `src/auth/` exist on purpose: `src/auth` (a file), `src/auth.ts`,
  `src/auth-old/`, `src/auth0/`.
- 20% of branches are by coding agents (every commit on them), and 15% of the other commits. PR bodies name a ticket (`ENG-n`).
- Releases every 300 main-line commits. `contains` holds what the tag reaches and the previous tag does not, as
  `git` compares them.

| Rows ([13-counts.json](results/13-counts.json)) | Count |
| --- | ---: |
| Revisions (commits) | 289,718 |
| Revision files | 1,874,544 |
| Changes (PRs) | 40,020 |
| Reviews (30,048 with a body) | 60,094 |
| Comments (64,223 on a line) | 106,687 |
| Releases | 309 |
| `contains` relations | 144,861 |

The store is 910 MiB. A second store at scale 0.02 (6,034 commits, [10-small-totals.json](results/10-small-totals.json)) gives the same plan for every query
([10-plan-diff.txt](results/10-plan-diff.txt) differs only in a `free` line), so a small seed checks plans
faithfully, but not cost.

### The command

```sh
node performance/code/schema-sqlite/run.mjs <work folder>
```

[run.mjs](run.mjs) runs every step below in order and writes `out/` in the work folder. It needs about 5 GB free
there at scale 1 (the store, a WITHOUT ROWID copy and two copies the write test changes). A second argument scales
the data: `0.1` makes a store of about 29,000 commits. The small store for the plan comparison is always scale 0.02.
Its file names differ a little from results/ below: run.mjs splits the write and OR/UNION outputs per store,
writes the variant's sizes into `13-counts-variant.json`, and leaves the plan diff to `diff`.

| Script | What it does |
| --- | --- |
| [schema.mjs](schema.mjs) | Builds the schema; on its own it prints which statements fail |
| [gen.mjs](gen.mjs) | Writes the store and a `.truth.json` beside it: the seeded answers |
| [queries.mjs](queries.mjs) | Q1–Q19 and variants: `EXPLAIN QUERY PLAN`, rows, time |
| [checks.mjs](checks.mjs) | Path ranges and short shas against brute force; sha → PR and release → PRs against the truth |
| [ancestry.mjs](ancestry.mjs) | The doc's ancestry SQL against brute-force reachability; generations paged newest first against a full recompute |
| [extra.mjs](extra.mjs) | Generation updates in `git log` page order; ancestry cost by age; the first-parent walk for rebased commits |
| [variant.mjs](variant.mjs) | A copy with the four child lists WITHOUT ROWID and a UNIQUE release tag |
| [write.mjs](write.mjs) | 50 pages of 100 new commits, one transaction per page, all indexes and foreign keys on |
| [noslash.mjs](noslash.mjs) | `path:src/auth` (file or folder) as OR and as UNION |
| [counts.mjs](counts.mjs) | Row counts, sizes from `dbstat`, the vector arithmetic, Q17 with CROSS JOIN |

The run on this page was made step by step by hand, with these scripts. Its outputs are in [results/](results/),
under the names that run used. Notes on them:

- `queries.mjs` was last edited after [03-queries.txt](results/03-queries.txt) and
  [06-variant-queries.txt](results/06-variant-queries.txt) were written.
  [10-small-queries.txt](results/10-small-queries.txt) came from the final version: it runs the same 27 queries,
  and every plan line equals 03-queries.txt.

- The age walk in [11-extra.json](results/11-extra.json) came from an earlier `extra.mjs` that stopped the walk
  at the wrong commit (1 to 134 rows visited). [12-agewalk.json](results/12-agewalk.json) is the corrected script,
  rerun with `SKIP_GEN=1`. The other parts of 11-extra.json are unchanged by the fix.
- [13-counts.json](results/13-counts.json) and [13-counts-variant.json](results/13-counts-variant.json) were made
  for this page from the same stores, read-only. They replace the `sqlite3` shell's `dbstat` query that made
  [05-size-baseline.txt](results/05-size-baseline.txt); the totals agree.

## Results

### Q1–Q19: plans and times

The full plans are in [03-queries.txt](results/03-queries.txt) (the store) and
[06-variant-queries.txt](results/06-variant-queries.txt) (child lists WITHOUT ROWID, UNIQUE release tag). "No
repo" runs the query over the 12 repositories of one account.

| Q | What | Plan | ms | ms, variant | Rows |
| --- | --- | --- | ---: | ---: | ---: |
| Q1 | `src/auth/`, 3 months, → commits → PR → ticket | path range, not covering: reads 166,795 index entries for 378 commits | 16.6 | 6.6 | 100 |
| Q1, no repo | same over 12 repositories | one range per repository | 43.2 | 13.0 | 100 |
| Q1, time first | same, `by_time` first, then files by key | | 0.6 | 0.5 | 378 |
| Q1, `path:src/auth` | file or folder, OR | MULTI-INDEX OR; on the variant it falls back to `repository_id=?` | 21.8 | 88.1 | 4,428 |
| Q2 | PRs on the issue's paths, 90 days before it, reverts | path index, then relations by target | 4.5 | 4.3 | 20 |
| Q3 | agents' PRs this week by state | partial index on `agent` | 0.2 | 0.2 | 1 |
| Q4 | words over 5 word indexes, 2,000 candidates each | full-text | 33.1 | 33.4 | 7,398 |
| Q5 | one PR's context (7 reads) | keys only | <0.1 | <0.1 | 5 |
| Q6 | open PRs that mention a ticket | `mentions (kind, value)` | <0.1 | <0.1 | 1 |
| Q7 | who knows `src/billing/` | covering path range, temp sort | 15.7 | 15.8 | 10 |
| Q7, no repo | same over 12 repositories | | 29.5 | 30.6 | 10 |
| Q8/Q9 | short sha → commit → PR | range on the unique key | <0.1 | <0.1 | 2 |
| Q10 | agent PRs reverted within 7 days | `code_changes_by_merged`, not the agent index | 12.8 | 11.8 | 32 |
| Q11 | latency, agents against people | `by_merged` | <0.1 | <0.1 | 2 |
| Q12 | open PRs waiting for my review | relations by target | 0.7 | 0.7 | 526 |
| Q13, doc's route | release → `contains` → PR revisions | driven by `from_type=?`: every release's rows | 11.3 | 0.1 | 37 |
| Q13, with merge commit | same plus the PR's merge commit | | 11.5 | 0.3 | 111 |
| Q14 | hot files, 6 months | `by_time`, files by key, temp GROUP BY | 20.9 | 18.9 | 20 |
| Q14, comments | line comments per path | every line comment of the repository | 1.0 | 1.0 | 20 |
| Q14, `fix:` | `fix:` commits per path | | 4.4 | 3.9 | 20 |
| Q15 | repository by name, latest release | | <0.1 | <0.1 | 2 |
| Q16 | the PR that closed a ticket | relations by target | <0.1 | <0.1 | 15 |
| Q17 | a phrase in review comments → PR | driven by `commentable_type=?`: the whole table | 15.2 | 13.5 | 20 |
| Q17, two columns, JOIN | same, reading only comment id and PR number | as Q17 | 15.5 | 14.9 | 20 |
| Q17, two columns, CROSS JOIN | word hits first | | 2.4 | 2.5 | 20 |
| Q18 | a PR by its external id | | <0.1 | <0.1 | 1 |
| Q19 | commits that changed `README.md` | path index | <0.1 | <0.1 | 20 |

The two-column Q17 pair is from [13-counts.json](results/13-counts.json). The `path:src/auth` forms are compared
in one run in [09-noslash.txt](results/09-noslash.txt): OR 37.3 ms and UNION 32.4 ms on the store, OR 87.2 ms and
UNION 11.5 ms on the variant.

### Correctness against brute force and the seeded truth

From [04-checks.json](results/04-checks.json) and [11-extra.json](results/11-extra.json):

| Check | Result |
| --- | --- |
| Folder ranges (`path >= 'f/' AND path < 'f0'`) on 7 folders | all 7 equal a brute-force prefix test |
| `path:src/auth` without a slash | equals brute force; excludes the 56,695 near-miss rows |
| 7-character short sha, 500 random commits | 500 of 500 right, none ambiguous |
| The same shas typed in upper case | 479 of 500 missed (stored shas are lower case) |
| sha → PR, squash commits | 11,148 of 11,148 |
| sha → PR, branch commits of merge-commit PRs | 54,626 of 54,626 |
| sha → PR, rebased commits other than the last | **44 of 43,777 (0.1%)** |
| The same, with a first-parent walk (monorepo only) | **22,092 of 22,119 (99.9%)**, 0 false matches |
| Release → PRs, the doc's route, 5 releases | **171 of 485 (35%)**: 33/98, 44/110, 37/111, 35/97, 22/69 |
| Release → PRs, plus the merge commit | 485 of 485, no extras (true by construction of the data) |

The first-parent walk goes back from the PR's merge commit as many steps as the PR has commits and keeps commits
whose title and author match the PR's own. The generator does not keep `authored_at` on replayed commits, so the
walk could not match on it.

### Ancestry and generations

The doc's ancestry SQL (a recursive walk over parents, pruned at A's generation) against brute-force reachability,
from [07-ancestry.json](results/07-ancestry.json):

| Repository | Commits | Pairs | Wrong |
| --- | ---: | ---: | ---: |
| 1 (monorepo) | 150,378 | 503 | 0 |
| 4 (backfill boundary) | 9,616 | 258 | 0 |
| 13 | 5,049 | 248 | 0 |
| **All** | | **1,009** | **0** |

The pairs are true ancestors, near-misses with a close generation, backdated and future-dated commits, A = B and,
in repository 4, commits at the stored boundary. Generations filled page by page (newest first) equal a full
recompute in all three repositories, and every parent's generation is below its child's.

Cost by A's age, B = the monorepo's newest commit, A on its first-parent line, from
[12-agewalk.json](results/12-agewalk.json) (about 30,000 commits a year):

| A's age | Rows visited | ms |
| --- | ---: | ---: |
| 1 week | 543 | 1.1 |
| 1 month | 1,599 | 3.3 |
| 3 months | 4,096 | 10.1 |
| 6 months | 8,303 | 21.9 |
| 1 year | 16,426 | 43.9 |

`EXISTS` does not stop the walk early: 62.3 ms against 64.7 ms for counting every row the same walk visits
(`early` in 07-ancestry.json).

**Generation updates during a sync** ([11-extra.json](results/11-extra.json)): with commits arriving in `git log`
order (newest first, pages of 100) and each rise pushed down to the children in topological order, the monorepo
took 560,868 updates, and 134,866 of 150,378 commits (90%) were rewritten at least once. Repository 13: 7,282
updates, 4,240 of 5,049 commits. Leaving generations empty until the round ends and filling them in one oldest-first
pass writes each commit once by definition (150,378 writes; not timed). A plain stack without the topological
order, in ancestry.mjs, pushed 101,822,379 rises on the monorepo.

### Writes and size

| | Store | Variant |
| --- | ---: | ---: |
| 50 pages × 100 commits, 31,443 file rows ([08-write.txt](results/08-write.txt)) | 1,159 ms | 809 ms |
| per commit | 232 µs | 162 µs |
| per file row | 36.9 µs | 25.7 µs |
| Store size ([13-counts.json](results/13-counts.json), [13-counts-variant.json](results/13-counts-variant.json)) | 910.3 MiB | 854.4 MiB |
| `code_revision_files` with its indexes (3 on the store, 2 on the variant, whose key is the table) | 284.3 MiB | 256.8 MiB |
| the same per 1M rows | 152 MiB | 137 MiB |
| All 6 word indexes | 67.5 MiB | 67.5 MiB |

Caveat: `variant.mjs` ends with `VACUUM` and the store was not vacuumed, so part of the variant's gain in writes
and size may come from `VACUUM`, not from WITHOUT ROWID.

**Vectors, by arithmetic, not measured.** One chunk per text row (the doc's open question 6): 289,718 commits +
40,020 PRs + 30,048 reviews with a body + 106,687 comments + 309 releases = 466,782 texts. At 384 dimensions × 4
bytes that is 717 MB (684 MiB), of which commits are 445 MB (62%). At 768 dimensions, 1,434 MB. The vectors alone
would take about three quarters of the store's 910 MiB again.

## What it showed

1. **The DDL runs as written**, and every query plan is a SEARCH on an index, with no full SCAN of a large table
   (but see 5: some of those searches read nearly a whole table). At this size no query in the list takes more than
   45 ms warm on the store; the OR form of `path:src/auth` took 88 ms on the variant.
2. **A rebased commit cannot be traced to its PR** with the doc's two routes: 0.1% recall over all 20 repositories. For a rebase merge,
   GitHub's docs describe the merge commit sha as the commit the base branch was updated to
   ([pulls API](https://docs.github.com/en/rest/pulls/pulls?apiVersion=2022-11-28#get-a-pull-request)). A first-parent walk from it, matching title
   and author, finds 99.9% in the monorepo (the only repository it was run on), with no false matches.
3. **The doc's release route finds about a third of a release's PRs** (35%): it misses squash and rebase merges.
   Adding the PR's merge commit finds all of them in this data.
4. **Generations rewrite 90% of a large repository's commits** when filled newest first with propagation. One
   future-dated commit must raise all its stored descendants (inferred from the rule, not measured apart). Filling them once at the end of the round fixes it.
5. **A plan test that checks only "no SCAN" passes three bad plans**: Q13 (`from_type=?`), Q17
   (`commentable_type=?`) and the OR form on the variant (`repository_id=?`). Each is a SEARCH that reads nearly a
   whole table. The test needs the key columns each plan must use.
6. **WITHOUT ROWID on the four child lists** makes the path index covering (Q1: 16.6 → 6.6 ms), and cuts writes
   (232 → 162 µs per commit) and size (152 → 137 MB per 1M file rows), with the `VACUUM` caveat above. It turned the
   OR form of `path:src/auth` into a whole-repository read; a UNION fixes that.
7. Smaller: a UNIQUE release tag fixes Q13's plan (11.3 → 0.1 ms); CROSS JOIN fixes Q17 (15.5 → 2.4 ms on the two-column form); a narrow
   date window is faster time first (0.6 ms against 16.6 ms on a hot folder); short shas need folding to lower case.
8. An ancestry depth cap of 10,000 rows visited covers about 7 months of the monorepo (8,303 rows at 6 months,
   16,426 at 1 year); a cap of 10,000 first-parent steps covers about a year (10,031 steps).

## What was not measured

- **Refs**: `code_refs` and `code_ref_heads` were not filled or queried.
- **Search quality**: the word indexes were timed, not judged. Ranking across the six indexes is not measured.
- **Real GitHub data**: the graph shapes, the merge-method split and the dates are the generator's settings. The
  structural findings (rebased commits, the release route, generation rewrites) hold for any mix; the percentages
  do not.
- Cold cache, `ANALYZE`, several writers at once, the mention queue, the sync itself, and vectors (only arithmetic).

## The revised design

A re-run against the revised design (PR #3539 at `87b6feeb4`) was started on 2026-12-01 in another session, with
its own copies of the scripts (the revised DDL renames `state` to `status`, adds comment kinds, a merge method and
graph-based releases). When this page was written, that run had finished generation (the same 289,718 commits and
40,020 PRs, in 13.1 s), queries, Q17, checks and generations, and was still running. Its query, check and ancestry results will be added here as a second section when that run
finishes.
