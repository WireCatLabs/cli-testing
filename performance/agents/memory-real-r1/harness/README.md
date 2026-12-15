# Harness of the real-data memory round

The scripts that ran [memory-real-r1](../README.md) and the reruns of its wcat row that followed:
[search-page-shape](../../search-page-shape/README.md), the hint-adoption check, the `later:` gate timing and the
reranker A/B (2026-12-07 to 2026-12-13). They wrap [wcatbench](https://github.com/WireCatLabs/wcatbench) at `266408a`
(round 3's runner) with the owner's data paths.

**Public tools, private results.** Every path, the owner's name and the owner's project names come from environment
variables. No script holds a question, a key, a name, a chat or per-question numbers. The run folder with the export,
stores, sessions and transcripts stays on the owner's machine. The keys, notes, per-question verdicts and logs are in
the private `cli-private` repository, `reports/wcat-real-r1/`.

## Environment

| Variable | What it points at | Used by |
|---|---|---|
| `WCAT_REAL_R1_DIR` | The private run folder: `keys.json`, `keys-v2.json`, `unans.json`, `src/`, `data/`, `stores/`, `runs/`, `reviews/`, `tools/`, a `wcatbench/` checkout with its `.venv` | almost every script |
| `WCAT_REAL_R1_SCRATCH` | A private folder with `r2-inputs.json` (full-r2's input per question) and the packed cli-core of the fold work | `rr_run.py`, `p1_leg1.py`, `fold_gate.py`, `fairness.py`, `find1_measure.py`, `scratch/chk.py` |
| `WCAT_R10_INPUTS` | A private JSON of fold-r10's input per question | `adopt_run.py` |
| `WCAT_EXPERIMENT_B_DIR` | Experiment B's folder, where the original keys were written | `judge.py` |
| `WCAT_REPOS_DIR` | The folder that holds the cli-core, wirecat and tg-cli worktrees a build came from | `fold_gate.py`, `build_syn_prefix.py`, `rr_run.py`, `rr/build_prefix.py` |
| `WCAT_NODE`, `WCAT_NPM`, `WCAT_PNPM` | The Node.js tools a build or a jail uses | `find1_measure.py`, `ro_check.py`, `build_fold_prefix.py`, `build_syn_prefix.py` |
| `WCAT_CLAUDE_BIN` | The Claude Code binary of the bare-Claude fallback | `fallback.py`, `go_full.py` |
| `WCAT_HEAVY` | The machine's queue wrapper for heavy jobs | `build_loop.py` |
| `WCAT_MODELS_DIR` | wcat's model folder, reused from round 3 | `build_wcat.py` |
| `WCAT_AUDIT_STORE` | A store that holds the mMARCO reranker and its engines | `rr_run.py`, `rr/ab.py`, `rr/pages.py` |
| `WCAT_RR_OUT` | The reranker check's private output folder | `rr/ab.py`, `rr/bench.py`, `rr/make_pairs.py` |
| `WCAT_TRANSCRIPTS_DIR`, `WCAT_MINE_PROJECTS` | Claude Code's transcript folder and the projects to mine questions from | `questions-mined/` |
| `RETRIEVAL_*` | What [retrieval-lanes/idea6.py](../../retrieval-lanes/idea6.py) needs (its README lists them) | every script that imports `idea6` |

Run switches, unchanged from the runs: `WCAT_REAL_PREFIX` (the wcat build a session uses), `WCAT_REAL_HOME`,
`WCAT_REAL_EXTRA_ENV`, `WCAT_REAL_EXTRA_OVERLAYS`, `WCAT_REAL_CODEX_ONLY`, `WCAT_REAL_SKILL_DIR` (`pilot.py`), `WCAT_FOLD_REPOS`
(`fold_gate.py`), `JUDGE_KEYS` and `JUDGE_DIR` (`judge.py`: `keys-v2.json` and `judging-newkeys` for the extended
keys), `ADOPT_PREFIXES` and `ADOPT_REPOS` (`adopt_run.py`).

Scripts that import a sibling find it next to themselves. Scripts that import `idea6` load it from
[retrieval-lanes](../../retrieval-lanes/README.md).

## Order of a round

1. **Data.** `export.py` makes one export of the store copy for every row; `split_export.py` cuts it to tg's import
   size; `models.py` sets every rival at its best on Russian chats.
2. **Stores.** `build_wcat.py` / `build_wcat_gpu.py` (wcat as it ships), `resume_wcat_gpu.py` and `build_loop.py` to
   finish a stopped build, `build_rivals.py` (qmd, Basic Memory, MemPalace), `relocate.py` to the jail's paths.
3. **Gates before any model call.** `check_store.py`, `parity.py` (each store holds the export's messages),
   `canary.py` (the call counter, one probe per way to call a tool), `ro_check.py` (read-only store),
   `test_fallback.py` (the Codex to bare-Claude switch with stub agents). `chain_pilot2.py` and `chain_stage2.py` run
   the gates one after another.
4. **Sessions.** `pilot.py <stage> <run> [questions] [rows]` runs agent sessions with round 3's runner, one fresh
   home and one read-only store per session; `fallback.py` switches every row to bare Claude on a 429;
   `go_full.py` drives the full run wave by wave; `wave_check.py` checks each wave.
5. **Judging.** `judge.py` (blind sheets, two judges, the text in [judge.md](judge.md)); `key_audit.py` and
   `fairness.py` (the blind audit of cited messages for questions no row got right); the key edits themselves are
   private.
6. **Counting.** `scores.py`, `stats.py` (exact McNemar), `tables.py` (writes `tables.json` with hashes of every
   input), `call_times.py`. The published numbers are recounted by [count.py](../count.py).

Later reruns of the wcat row on local builds:

- Fold and page shape: `build_fold_prefix.py`, `build_syn_prefix.py`, `fold_gate.py` (a prefix runs only if its
  manifest names the checked-out commits), `fold_prepare.py`, `fold_wrappers.py`, `fold_find1.py`, `find1_measure.py`
  with `find1/`, `fold_table.py`, `fold_calls.py`, `fold_read.py`, `fold_s2_rows.py`, `full_r2_table.py`,
  `flips_onesheet_table.py`, `grep_session.py`.
- Hint adoption: `adopt_run.py`, `adopt_follow.py`, `adopt_count.py`, `adopt_moves.py`, `adopt_dump.py`,
  `adopt_table.py`, `fold_reach.py`.
- P-changes: `p_pages.py`, `p_cmd.py`, `p1_leg1.py`, `on_local_core.py`.
- Skill and hint variants (2026-12-13): `sv_build_prefix.py` (one prefix for every arm, plus npm's 3.14.1 as the
  control's proof), `sv_compare.py` (two page passes, page by page), `sv_pick.py` (the question rule and the cost
  cut), `sv_run.py` (`folders`, `homes`, `estimate`, `run`; arms in [sv-arms.json](sv-arms.json): output switch
  `WIRECAT_EXPERIMENT_HINTS` and a local wirecat skill branch per arm), `sv_homes.py` (one arm's home and its skill
  sha256), `sv_check.py` (which skill and page form each session saw, by the marker sentences in
  [sv-markers.json](sv-markers.json)), `sv_table.py` (judging, the per-arm table, the best-2 ranking). Results:
  [skill-variants](../../skill-variants/README.md). `adopt_count.py` also counts `period:`
  lines and the moves an agent makes with or without a hint. Builds and skill texts stay on local branches.
- The `later:` gate: `lgc_pages.py`, `lgc_paired.py`, `lgc_table.py`.
- Replies under a hit (fix A, 2026-12-15): `w4_pages.py` (the page pass; `W4_PREFIX` picks another prefix),
  `replies_check.py` (65-question totals of two page passes, and whether the messages the read-on misses skipped are
  on the page), `page_tokens.mjs` (tokens per page, o200k_base, with a local gpt-tokenizer).
- Question audit and keys-v3 (2026-12-15): `audit_input.py` (one evidence file per question: text, key, search page),
  `audit_compact.py` (a short view of the same), `audit_sample.py` (`mine`, `sample <dir>` for the second opinion,
  `tally`), `keys_v3.py` (writes keys-v3 once; the widened lines come from a private file), `audit_list.py` (the
  owner's private list), `rescore.py` (every judged run and page pass under keys-v3, no model calls),
  `need86_pick.py` (the question pick for the next agent round). Results:
  [skill-variants](../../skill-variants/README.md#question-audit-and-the-keys-v3-re-score-2026-12-15).
- Reranker: `rr_run.py`, `rr_table.py`, and the free checks in `rr/` (pages, timing, mMARCO scores in the jail).
- Synonyms: `yarn_synsets.py` turns the public YARN synsets into cli-core's synonym file.
- Machine: `measure_embed.py`, `measure_runs.py`, `gpu_watch.py`, `disk_watch.py`, `wait_disk.py`, `wait_log.py`,
  `embed_runs.py`.
- `scratch/`: one-off checks from the sessions (`topn.py`, `perq.py`, `rd.py`, `chk.py`).
- `questions-mined/`: how question candidates were mined from the owner's own agent sessions.

Run every script with `python3 -I`; the ones that call wcatbench need its venv
(`$WCAT_REAL_R1_DIR/wcatbench/.venv/bin/python -I`). Each prints totals, or writes per-question files inside the
private run folder.

## What is not here, and how to rebuild it

- **Stores** (`stores/`): rebuild with step 2 from the export. The full wcat store took about 40 hours on the round's
  laptop.
- **wcat prefixes** (`tools/wcat-*`): `build_fold_prefix.py` or `rr/build_prefix.py` from a clean worktree commit;
  `fold_gate.py` refuses a prefix whose manifest does not match.
- **Call-guard shims** (`tools/shim/`): written by wcatbench's round 3 runner on the first session.
- **Rival installs** (`tools/r3-more/`, `tools/mp-hf/`): `build_rivals.py` and `models.py`.
- **Packed builds** (`build/packs/`): [build/pack.sh](build/pack.sh) per checkout.
