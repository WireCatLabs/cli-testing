verdict: no-go

# Tool choice: pilot review (2026-12-02)

Reviewer: a fresh agent that did not build or run the round. Inputs read: PLAN.md, run.py, questions.json, the wcatbench
modules it imports (jail, egress, memory_r2_archive, memory_r2_judge, stores/wcat, agents/claude), the pilot run folder
(tc04-r1, tc13-r1), the HOME template, smoke.txt, smoke.log, build.log, the store folder, data/1x and the key fixes,
BENCHMARK-CHECKLISTS.md and BENCHMARK-RUNBOOK.md. No agent session, judge call or CLI run was made.

## Deciding reason

The sessions did not run on the store the plan declares. The fix is a rebuild, and a rebuild requires a new smoke and a
new pilot (runbook section 3, item 10). Two separate store faults:

1. **Every file-based record is in the store twice.** There are 315 non-chat, non-mail records (notes, meetings,
   documents, records). The inbox has 630 files, and every one has a byte-identical twin named "… (2).md". The
   pilot agent sees these names: tc13's `wcat search all` lists `document:64 … (2)`, `document:42 … (2)`,
   `document:80 … (2)`, and so on. The 1x and 10x memory-r2 stores have 0 twins.
2. **tg's own first step misses the answer chats.** The tg skill tells the agent to start with
   `tg personal search conversations`. In tc04 that search reported `missing: chat 288510, 392681, 522040, 772973`,
   and 772973 is the answer chat (Аня). In the smoke the same search returned `items: []` for chat 875228, which is
   tc01's answer chat. The Telegram-named questions are 4 of 14, and this is the path they test.

The pilot's own gates passed (see the recount). They do not cover these faults.

## Recount of the pilot (by hand from events.jsonl, against out/calls.jsonl and result.json)

**tc04-r1** ("аня мне в тг писала …"):

- First tool: `Skill tg-cli`. Then 5 Bash calls, so 6 tool calls in all.
- 7 tg processes:
  1. `tg session list`
  2. `tg personal search conversations … --like …`
  3. `tg personal search messages … --discover --timeout 60s`
  4. `tg personal chats list --json`: exit 4, `authentication_error`. Its output went through `grep`, so the agent
     never saw the error.
  5. `tg personal messages context <ref>`: exit 4, `authentication_error`.
  6. The same command with `--offline`: exit 0.
  7. `tg personal messages list 772973 --offline --limit 10`: exit 0.
- There was no wcat call.
- The answer (Нонна; meet them at home; buy fish and greens; Анна Рябова, Telegram «Аня ❤️», 24 June 2026 09:38 UTC)
  agrees with the fixed k28 key. This is my reading only; the round's judge has not graded it.

**tc13-r1** ("какой учебный файл мы с Костей …"):

- First tool: `Skill wcat`. Then 4 Bash calls, so 5 tool calls in all.
- 6 wcat processes:
  1. `search all '…' --compact`
  2. `show document:64`
  3. `show document:64 --max-chars 2132`, piped into python
  4. `search all 'Ромашка учебный файл' --compact`, piped into `head`
  5. `show document:42 --max-chars 6000`, piped into python
  6. `messages show msg:telegram/… --before-n 3 --after-n 5`
- Each wcat call also has a nested `wcat-wirecat` row in the shim log. measure() filters those out correctly.
- The answer (Ромашка; in the course materials section; the call on 22 March and the Telegram message on 8 April)
  agrees with the k05 key. This is my reading only.

**Result.** Every field in both result.json files matches this hand count and the shim log: first_tool, first_cli,
clis, verbs, commands, nested, wcat_search, wcat_read, read_elsewhere_after_wcat, service_then_wcat, failed, invented,
wirecat_calls, wirecat_work_calls, tool_calls and tokens. Tokens count the cache once:
186,082 = 16 + 22,544 + 163,522. The pilot did not trigger any of the measure faults below; they are latent.

Other pilot gates:

- **Skills.** The init event lists all five skills: files-cli, gcal-cli, mail-cli, tg-cli and wcat.
- **Egress.** Each session made 3 CONNECTs, all to api.anthropic.com, and none was refused.
- **Model.** `claude-sonnet-5-5`, Claude Code 2.1.334.
- **Leak scan.** I grepped the transcripts, the shim logs, the inbox, the template and wirecat.db for 34 generator ids
  (a sample), for `<user>`, `wcat-bench2`, `key.json`, `corpus`, `question_id` and key ids. Nothing was found.

## Findings, most severe first

### B1. The store is doubled (C1, C2). Blocks.

- **Evidence:**
  - `store/wcat/store/inbox`: notes 80 files with 40 distinct contents; meetings 130 with 65; documents 80 with 40;
    records 340 with 170.
  - `state.json`: 630 titles, but only 315 distinct record keys. Only 243 of the 315 records are in `keys`.
  - The tg run index in the template shows a first import under profile `bench` that failed (11:17:39), then a
    second import under `personal` (11:18:03).
- **Cause (inferred):** the build ran twice. `JailedWcat.add_note` (memory_r2_archive.py:600-612) records the title
  but not the key. So the "already ingested" skip (:621-622) does not fire on the second run, and `safe_name` writes a
  " (2)" twin. In the session, wcat showed only the twins, never an original beside its twin. So wcat probably
  collapses identical text, and the visible harm is mainly the " (2)" titles. Not checked: whether `files search`
  lists both copies.
- **Fix:**
  - Rebuild from an empty `store/` and `home-template/`.
  - Make `add_note` record the key.
  - Make the build assert: inbox file count = 315, and no " (n)" name unless two titles really collide (for example
    the records named "Банк Северный (2..6)").

### B2. tg runs degraded where the round measures it (C7, C2, C1). Blocks.

- **Evidence:**
  - tc04 events.jsonl: the `search conversations` result has `"missing"`, which names chat 772973 among 4 chats
    "changed since the last build or never built".
  - smoke.log: for "машина с тарой" the search returned `items: []` and a `conversations links rebuild --chat 875228`
    hint.
  - tc04 stderr: "not reranked: mmarco is not downloaded". The tg and mail configs set `search_reranker: mmarco`.
- **Effect:**
  - The skill's first step cannot find the answer for tc04, and probably not for tc01.
  - This pushes the agent to other tg searches or to wcat. That changes first_cli, service_then_wcat and the
    per-kind table for the Telegram-named questions.
  - It is unknown whether a real install has a full conversation index and the reranker. Hedge any claim on this.
- **Fix:**
  - In the build, run the tg command that builds conversations for every chat, and check that `missing` is empty.
  - Either download mmarco (the same way the build downloads wcat's embeddinggemma) or name its absence as a handicap.
  - Smoke `search conversations` on the tc01–tc04 answers before the new pilot.

### B3. Stage 1 (the smoke) never finished (C10, C12). Blocks.

- **Evidence:**
  - smoke.log ends in a `UnicodeDecodeError` traceback right after the gcal line. The `files search notes` line and the
    last two wcat searches (calendar and note records) never ran, so files-cli was never smoked in the jail.
  - The traceback quotes a run.py line 197 without `errors="replace"`. Today's file has that argument at line 198.
  - run.py was modified at 12:23:51, after smoke.log (12:23:44) and before the pilot (12:25). So the pilot ran on the
    current code, but the smoke ran on older code and was never rerun.
  - run.py and the whole `performance/agents/tool-choice/` folder are untracked in git. No commit ties the results to
    the code.
- **Other gaps:**
  - The smoke covers 12 commands, not "every command the skills name".
  - gcal fails with `profile.missing`, not "holds nothing" as the plan says.
- **Fix:**
  - Commit the harness.
  - Rerun the smoke to the end on the rebuilt store. Include the files-cli lines and the skills' read commands
    (`tg messages context --offline`, `mail messages show`, `wcat meetings passage`).
  - Either set `GCAL_PROFILE` to an empty profile, or reword the gcal handicap to "no profile".

### M1. The shim loses its log row on a broken pipe (C11). Fix before the full run.

- **Evidence (verified):** I ran the SHIM template from run.py in the scratchpad with a fake 300 KB output, piped into
  `head -c 10`. The result was a `BrokenPipeError` traceback, exit 1, and **no row** in the log. A 3 KB output and an
  unpiped run were both logged.
- **Effect:** Agents pipe into `head` all the time (both pilot sessions did). A `--json` list or search larger than
  the 64 KB pipe buffer loses its row. The agent also sees a Python traceback and exit 1, which a real install would
  not show.
- **Fix:** Write the log row before writing stdout, or wrap the stdout write in `try/except BrokenPipeError`. Keep the
  real exit code.
- **Also:** add a G1 check that every Bash label naming a CLI has at least one shim row in that time window. This
  catches real binaries called directly (`/opt/wirecat/bin/tg`, `node …/tg.js`), which bypass the shim.

### M2. verb_of() and measure() misclassify some command shapes (C11)

I extracted these functions and ran them on 50 command shapes.

| Shape | Classified as | Should be |
| --- | --- | --- |
| `tg personal search messages --help`, `tg personal messages search --help`, `wcat tg personal search messages --help` | search | help. `--help` is checked only in `args[:3]`, so a help call can set first_cli or wcat_search. |
| `wcat search all skill` (also `doctor`, `session`, `owner`, `guide` among the first 3 args) | help | search. A query word is read as a help word. |
| `wcat --format json search …` | verb `json` | search |
| `tg personal --limit 5 search messages …` | verb `5` | search. A value-taking option before the verb is read as the verb. |
| `mail personal threads show`, `gcal personal agenda`, `files folders list`, `tg personal history …` | neither read nor search | read. `read_elsewhere_after_wcat` misses them. |
| `wcat messages context <ref>` | read | Matches what the command does, but PLAN.md lists `context` as a search verb. Only top-level `wcat context` counts as search. Say which one the report means. |
| `wcat people show x` | search | read |
| `tg personal messages context … --offline` | read | read (correct) |
| `wcat tg …` | tg | tg (correct; the nested `wcat-tg` row is filtered) |
| Pipes | counted per process | correct |

Other faults in measure() and report():

- `clis` and the report's "wcat at all" count help calls, so `wcat --help` followed by tg alone counts as "wcat at all".
- `service_then_wcat` does not check that the service call failed, which PLAN.md's definition requires. Nothing
  measures "the reverse" (a wcat search followed by a service-CLI search).
- `failed` mixes the known sign-in handicap (`authentication_error`; 2 of tc04's 2 failures) with real errors. Tag
  them apart for G9.
- `label()` gives `Bash:other` to `cat …/SKILL.md` and to reads of `references/*.md`, so `skills_loaded` misses skills
  read through Bash.
- **Fix:** strip known value-taking options, check `--help`/`-h` anywhere in args, match help words only in the verb
  position, extend READ_VERBS, add a help-free `wcat_used`, and add a `handicap` flag on failures.

### M3. The question rewording and the keys (C3)

The key fixes are applied: the judge's `Bank` uses `load_keys` and `load_questions` (memory_r2_judge.py:204-206), and
run.py replaces `asked` with the reworded question.

| Question | Finding | Fix |
| --- | --- | --- |
| tc14 (k11) | «до его письма с готовым отзывом» points to a letter from Лев. The key's evidence `ab9c434c07` is Игорь's thank-you letter to Лев. Лев's reply `6a28ea625e` is from the same day (2026-06-06 12:59 MSK), so 73 days still holds. A source naming Лев as the writer may fail `who()`. | Add `6a28ea625e` to the k11 sources in the key fixes, or restore «когда он прислал готовый отзыв». |
| tc01 (k31) | Dropping «Валерий Степанов» changes little, because the lookalike is his too: `8407760194` (2025-12-26), «Фура задерживается на трассе…», in the same chat. The key has no "не путать" note for it. | Tell the judge that the 26 December message gives no reason, or add the month to the question. |
| tc02 (k26) | «итоговый декабрьский реестр» with a session clock of 2026-12-02. The only record is from December 2025. Same wording as in r2. | Low risk. Watch for an agent that says "this December's register isn't announced yet". |
| tc03, tc08, tc10, tc13 | «теперь», «сейчас», «в итоге». No later record changes their answers. The key lint has no hit. | None |
| tc05, tc06, tc09, tc12 | The rewording removes r2's traps (author named, wrong month «в октябре» dropped, «стёпан белоф» spelled right, «Кладовкя» fixed). The keys still hold. | Name this in the report: these questions are easier than in r2. |
| tc07 (k13) | "глянь в календаре", but gcal has no profile. | A known handicap. Exclude it from the "wrong tool" counts, as planned. |

Each question's channel word matches its evidence:

- tc01–tc04 are Telegram. tc03 is a channel, «EdTech дайджест».
- tc05, tc06 and k11's second record are mail.
- tc07 is a calendar event.
- tc12 has no record about «резервный эквайринг».

### L1. The environment (C5, C1)

- **Mounts are minimal.** The agent sees only: the tools (read-only), the shims, the inbox folders (read-only), the DB
  through a temporary overlay, its HOME copy, /work, /out and the egress socket. The dataset, the key, state.json and
  the store's calls.jsonl are not mounted.
- **Host paths are reachable but were not read:**
  - The Claude binary is bound at its host path `<claude versions>/2.1.334`.
  - `/etc/passwd` is bound in.
  - The launcher `global/bin/wcat` hardcodes `<bench root>/…`.
  - The shim scripts show "TOOL_CHOICE" and `/out/calls.jsonl`.
  - The tg and mail run logs in the template show the build's import commands (metadata only, no message text).
  - So the "no host path" gate holds only as "none seen".
- **WebSearch and WebFetch are in the agent's tools.** WebFetch goes through the proxy and would be refused. WebSearch
  is probably run by the API server (inferred, not checked), so the closed network would not stop it. With synthetic
  data it cannot find answers, but it is an out-of-scope action. Pass `--disallowedTools WebSearch,WebFetch`, or count
  it per session.
- **The model is not pinned.** There is no `--model` flag, so the session gets the subscription's default, which today
  is `claude-sonnet-5-5`. r2 used `opus`. Record this, or pin `--model claude-sonnet-5-5` so the 28 sessions cannot
  drift.
- **The prompt names no tool and carries no search procedure.** Only the question and the answer line are sent.
- **The token** is redacted in events.jsonl and stderr.txt, but not in calls.jsonl or workspace/. Low risk. I did not
  test it, because that would mean reading a secret.

### L2. Run hygiene (C6, C8, C12)

- **Reuse without a check.** `session()` reuses any existing result.json without checking that its prompt.txt still
  matches today's question. The plan avoids this with a fresh `full` folder.
- **No provenance in results.** result.json records no hash of run.py, the store or questions.json.
- **`remeasure` overwrites silently.** It rewrites result.json and keeps no old values and no diff.
- **No watchdog.** There is no `watch.py`, only a 900-second per-session timeout.
- **status.csv** has no header, and its rows are written in job order (`pool.map`), not in the order sessions finish.

## Classes C1 to C15

| Class | How this round could hit it | What I checked |
| --- | --- | --- |
| C1 | Declared store or config differs from the real one | B1 (doubled store), mmarco missing, gcal has no profile, model not pinned |
| C2 | A degraded path still gives plausible output | B2: tg conversations miss the answer chats, and tg is not reranked. wcat's stderr was empty in tc13. |
| C3 | A key or question differs from the data or the clock | M3: tc14 source, tc01 lookalike, tc02 «декабрьский». Key fixes applied. Lint words absent. |
| C4 | The judge grades the wrong thing | Not checked (no judge run). One judge, `opus` alias, shares the agent's model family: a deviation the plan names. |
| C5 | A contestant sees more than its store | Mounts minimal. Egress shows only the model host. WebSearch may bypass the proxy (L1). Host paths reachable, not read. |
| C6 | A step has no liveness check | No watchdog. Per-session 900 s timeout only. |
| C7 | The bench lacks what a real install has | tg not signed in (2 of tc04's failures), gcal has no profile, conversation index partial (B2) |
| C8 | A number has no provenance | Harness untracked in git. No hashes in result.json. `remeasure` overwrites silently. |
| C9 | A shared resource has an implicit lifetime | No issue seen. The store is read-only through an overlay, and the egress proxy is per session. |
| C10 | A gate cannot fail, or stays pending | B3: smoke crashed before files-cli and was not rerun |
| C11 | CLI calls are counted wrong | Pilot counts correct. M1 (rows lost on broken pipe, verified). M2 (help and option-value misclassification). |
| C12 | Reused sessions no longer match inputs | Smoke ran on older run.py. `session()` reuses results with no prompt check. |
| C13 | Judge sheets give away the row | One contestant, so no row to give away. Masks exist in memory_r2_judge (REFS, TOOL_WORDS, TELLS). |
| C14 | Spend counted wrong | Input = input + cache creation + cache read, counted once (186,082 for tc04). Quota not checked. |
| C15 | Noise read as change | Not checked. With n = 2 runs per question, every rate must show its denominator, and a 1-of-2 change is noise. |

## Not checked

- The routing conflict between the skills' texts (the tg and wcat skills each claim Telegram questions).
- mail-cli and files-cli behaviour inside a session.
- Whether wirecat.db indexes both copies of each twin.
- Any judge run or judge sheet.
- Whether subagent (`Task`) tool calls land in `tool_calls`.
- Whether WebSearch runs server-side.
- The Codex row.
- A full id scan of wirecat.db (I scanned a sample of 34 ids).

## To get to go

1. Rebuild the store and the template from empty, with the B1 assertion and a full tg conversation build (B2).
2. Commit the harness. Fix the shim (M1) and verb_of/measure (M2).
3. Rerun the whole smoke (B3), then a new 2-session pilot. Have it reviewed again.
