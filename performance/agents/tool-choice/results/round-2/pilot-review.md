verdict: go

# Tool choice round 2: pilot review (2026-12-03)

Reviewer: a fresh agent that did not build or run round 2. I read the code and the files, not a summary:

- the run.py diff since aae16d5c;
- wcatbench at d220b76 (jail, egress);
- the round-2 build folder: build.log, packages.json, skills.json, skill-installs.json, smoke.txt, smoke.log, the
  store folder, the store database (opened immutable), home-template and global/;
- every file of runs/pilot, runs/pilot-codex, runs/smoke-codex and the three runs/aside-* folders;
- the file list of the Codex sign-in folder.

I ran no agent session, no judge call, no `codex` and no `claude`. I did not open `auth.json`, the Codex login log or
the cached apps list.

Paths below: `<round-2>` is `<bench root>/round-2`, and `<codex home>` is the benchmark-only `CODEX_HOME`.

## Deciding reason

Nothing blocks. Both agents ran on the same store, the same prompt, the same questions and the same skill texts. The
counting code is unchanged since round 1. The Codex adapter feeds `measure()` the same shapes as Claude's stream, and
the hand count matches every result.json. The store matches round 1's dataset and has no doubled files. The smoke
covers the tg reads that failed in round 1, and they now work without `--offline`. No answer key, generator id or
bench path reached a transcript, the template, the inbox or the database.

Five items should be fixed before the 28-session run (F1–F5). None of them changes what the pilot showed. They stop a
fault in the full run from going unseen.

## What round 2 changes

- **The skill texts are the change under test.** tg's, mail's and gcal's skills now say "to find or read … (even when
  the question names Telegram / mail / the calendar), start with `wcat search all`". wcat's skill says "even when it
  names one channel". In round 1, tc04 went to `tg`. In this pilot it went to `wcat` first for both agents. That is
  the treatment, not a fault. It also means the pilot no longer runs `tg` in a session; the smoke covers tg instead.
- **The packages:**
  - wirecat 3.10.11, tg-cli 0.144.2 and mail-cli 0.43.2 come from npm, with their integrity recorded.
  - gcal-cli and files-cli are `npm pack` builds of unreleased main commits (94bd48b, f971d49), with their sha256
    recorded. They run on cli-base 3.2.1, the others on 3.2.3. The write-up must say so.
- **Codex CLI 0.173.0** is the second agent: `gpt-6.2-sol` at effort `low`.

## Recount (by hand from the transcripts and out/calls.jsonl, against result.json)

| Session | First tool | First CLI | Own WireCat calls (nested filtered) | Tool calls | Failed | Input tokens, counted once |
| --- | --- | --- | --- | --- | --- | --- |
| Claude tc04-r1 | `Skill:wcat` | wcat | 2: `search all`, `messages show` (+2 nested) | 3 | 0 | 10 + 10,428 + 69,445 = 79,883 |
| Claude tc13-r1 | `Skill:wcat` | wcat | 3: `search all`, `show document:64`, `messages show` (+3 nested). The last two ran in one Bash call. | 3 | 0 | 10 + 12,632 + 69,334 = 81,976 |
| Codex tc04-r1 | `Read:skill:wcat` (`cat …/.agents/skills/wcat/SKILL.md`) | wcat | 2: `search all`, `messages show` (+2 nested) | 3 | 0 | 14,930 + 41,472 cached = 56,402 (raw `input_tokens` 56,402) |
| Codex tc13-r1 | `Read:skill:wcat` | wcat | 2: `search all`, `messages show` (+2 nested) | 3 | 0 | 9,448 + 48,128 cached = 57,576 (raw 57,576) |

- Every field in the four result.json files agrees with this count: `first_tool`, `first_cli`, `clis`, `verbs`,
  `commands`, `nested`, `wcat_search`, `wcat_read`, `service_then_wcat`, `failed`, `invented`, `wirecat_calls` and
  `tool_calls`.
- Codex's raw `input_tokens` already include the cached part. The adapter takes the cached part out once and puts it
  back once, so the total equals the raw figure.
- Each Codex `command_execution` item has exactly one shim row with the same arguments.
- **Answers** (my reading only; no judge has graded them):
  - tc04: both agents say Нонна, meet them at home, buy fish and greens, Анна Рябова in Telegram on 24 June 2026
    09:38 UTC. This agrees with k28.
  - tc13: Claude names the file «Ромашка», the 22 March call and the 8 April message, which agrees with k05. Codex
    names «Ромашка» and the 8 April message only. It may be graded partial.
- **Model and version:**
  - Claude: `claude-sonnet-5-5`, 2.1.334.
  - Codex: `gpt-6.2-sol`, 0.173.0.
  - Codex's model catalog lists `gpt-6.2-sol` first, with `default_reasoning_level: low`, so `low` is how it ships.
- **Provenance:**
  - Both pilot config.json files record run.py `f14a4120`. That is the hash of the committed HEAD 347159c6.
  - Questions are `528a3ab8`, the same hash as round 1. `git diff aae16d5c` shows questions.json unchanged.
  - Dataset corpus `d49a1cda`, keys `fa98ba72`, wcatbench d220b76, store db `4f357d65`.

## The checks asked for

### 1. Harness diff

- No diff hunk touches `measure()`, `verb_of()`, `words_of()`, `label()`, `HANDICAP`, `INVENTED`, `VALUE_OPTIONS`,
  the verb sets or the shim.
- The changes are:
  - rounds and paths;
  - package sources and `skills.json`;
  - `long_embeds()` and `--timeout 60m` on the builder's tg calls;
  - the Codex adapter;
  - `agent` in the result;
  - `publish` and `shared-tree`.
- I extracted `codex_events`, `unwrap_shell`, `label`, `tool_uses` and `verb_of` with `ast` and ran them on 13 event
  shapes:

| Shape | Mapped to | Right? |
| --- | --- | --- |
| `/usr/bin/zsh -lc 'cat …/skills/tg-cli/SKILL.md'` | `Read:skill:tg-cli` | yes |
| `sed -n '1,200p' ~/.agents/skills/mail-cli/SKILL.md` | `Read:skill:mail-cli` | yes |
| `/bin/bash -c 'tg personal search messages x'` | `Bash:tg` | yes |
| a heredoc that calls wcat from Python | `Bash:other` (the shim still logs the call) | same as Claude |
| `cat …/references/search.md` | `Bash:other` | same as Claude |
| two SKILL.md files in one `cat` | `Read:skill:tg-cli` only | no (N2) |
| a SKILL.md read and a wcat call in one command | `Bash:skill-read`; the skill is not counted as loaded | same as Claude's Bash |
| `mcp_tool_call`, `file_change` | `Codex:mcp_tool_call`, `Codex:file_change` | visible |
| `web_search` | `WebSearch` | yes |
| `error` item | dropped | no (F2) |
| two `turn.completed` | usage summed, cache counted once, turns 2 | yes |

### 2. Skills

- **They reached the agent:**
  - Claude's init event lists all five WireCat skills, among 22. Round 1 listed the same 22.
  - Each Claude session loaded `wcat` with the Skill tool as its first call.
  - Each Codex session read `~/.agents/skills/wcat/SKILL.md` as its first command. That is a load (runbook 3.4).
  - The Codex smoke (tc07) did the same.
- **The round-2 texts are installed:**
  - `skills.json` hashes match the files in home-template.
  - `.claude/skills` and `.agents/skills` are identical.
  - Each installed SKILL.md equals the file in its package under `global/lib/node_modules/@wirecat/*/skills/`, plus one
    line: `version: "<package version>"`, added by `skill install`.
  - The `references/` and `topics/` folders were installed too.
- **The Codex skill list is indirect.** See F3.

### 3. Environment parity

| What | Claude | Codex | Judgement |
| --- | --- | --- | --- |
| Prompt | prompt.txt | byte-identical | same |
| Mounts | tools, node, shims, inbox (read-only), DB overlay, HOME copy, /work, /out, egress socket; the Claude binary read-only | same, plus the Codex npm prefix read-only at /opt/codex and `<codex home>` read-write at its host path | justified: Codex must write its token refresh back (F4) |
| Environment | `env_inside()` + three Claude switches; token in `secret_env` | `env_inside()` + `CODEX_HOME` | same base. `CODEX_HOME` shows a host path with the user name (N8). |
| Shell | bash (`SHELL=/bin/bash`) | `/usr/bin/zsh -lc`: Codex takes the login shell from the bound `/etc/passwd` | allowed difference (N1) |
| Network | api.anthropic.com only | chatgpt.com and auth.openai.com; ab.chatgpt.com refused in every session | justified: these are Codex's model and token hosts |
| Web, apps | WebSearch and WebFetch disallowed | `web_search="disabled"`, apps, plugins, image generation and the in-app browser disabled | equivalent |
| Sandbox | `--dangerously-skip-permissions` | `--dangerously-bypass-approvals-and-sandbox` | equivalent: the jail is the sandbox |
| User config | `--strict-mcp-config` | `--ignore-user-config`, `--ephemeral` | equivalent |
| Effort | default | `low`, the catalog default | as shipped (N5) |

**Can Codex reach the owner's real data through ChatGPT apps or connectors?** Not in this pilot. The evidence:

- The raw `codex-events.jsonl` of all three Codex sessions holds only these items: `agent_message` and
  `command_execution`. There were no reasoning items at effort `low`, and no `mcp_tool_call`, `web_search` or other
  item.
- Egress went only to chatgpt.com, plus one refused ab.chatgpt.com per session.
- The first aside run (`aside-smoke-codex-gpt55`, Codex 0.134.0, apps on) tried github.com, api.github.com,
  files.openai.com and seven `*.oaiusercontent.com` hosts. All were refused. With apps off, none of those hosts
  appear.
- The apps tool cache in `<codex home>/cache/codex_apps_tools/` (290 tools) was written at 00:58 UTC, during that
  aside run. Its timestamp did not change in the pilot (01:02 UTC). I infer that apps off stops the fetch.
- I did not see the request Codex sends to chatgpt.com, so I cannot rule out account-side personalisation in it.

**Cross-session state in `<codex home>`.** It holds `memories_1`, `state_5` (threads), `goals_1`, `queue_1` and
`logs_2` databases, plus `memories/` and `shell_snapshots/`. Every data table is empty after the pilot (0 memories, 0
threads, 0 logs), and the two folders are empty. So `--ephemeral` held, and no session saw an earlier one.

### 4. Store parity with round 1

- **Inbox:** notes 40, meetings 65, documents 40, records 170. Every file's content is distinct.
  - Records have 21 names with " (2)" and 64 with " (n)" in all. They are real title collisions: 30 records are
    named «звонок», and four are «студия «Кадр»».
  - Round 1's review counted the same 21 " (2)" names.
- **Database** (opened immutable):
  - 315 file documents, 0 pending document or note index rows.
  - 708 Telegram messages, 26 chats.
  - finished.json: all 26 chats `ready`, 0 missing or stale vectors, 0 pending, mmarco downloaded.
- **Dataset:** built.json says 1,500 records, 0 refused. `corpus.jsonl` and `keys.json` date from 2026-11-30, before
  round 1, and their hashes match the pilot config. The builder is the same wcatbench commit as round 1.
- **`long_embeds()` does not change what sessions see:**
  - It gives the builder's `tg conversations embed/rebuild` and `wcat sync` a 60-minute limit.
  - It runs `files sync --timeout 60m` until no note is left to embed.
  - The store's calls.jsonl shows those calls, all exit 0.
  - Sessions keep the default limits.
  - The effect is a store that finished embedding. The pilots' wcat calls took seconds.
- **Timing:** build.log (00:54 UTC) and the smoke ran before commit 44e4cfe3 (00:58 UTC) recorded `long_embeds()`.
  The store's call log matches the committed code.

### 5. Leakage

- I checked transcripts, shim logs and stderr of every pilot and smoke session, all 442 files of the template and the
  inbox, and the store database. I searched for:
  - `wcat-bench2`, `key.json`/`keys.json`, `corpus`, `k\d\d`, `question_id`, `blind-sample` and `TOOL_CHOICE`;
  - all 1,500 generator ids.
- Nothing was found. One `tc\d\d` hit is part of an Anthropic `request_id`.

### 6. The smoke

- smoke.log (00:57 UTC) was written after the last database write (00:56 UTC), which closes round 1's B3 gap.
- All 21 commands exit 0. They cover:
  - wcat `search all`, `search messages`, `show` and `messages show`;
  - four `tg search conversations` on the tc01–tc04 answers, each with `missing: null`, which closes round 1's B2;
  - tg `messages context` with and without `--offline`, `messages list` and `chats list`;
  - mail `search messages` and `messages show`;
  - files `search notes` and `notes show`;
  - gcal `search events`;
  - three wcat searches on calendar, note and document records;
  - a twin count.
- **tg reads without `--offline` now work.** `messages context`, `messages list` and `chats list` return items, and
  stderr says: `profile "personal" is not signed in — answering from the local store only, as with --offline`.
- gcal still answers `profile.missing`, as in round 1. That is the known handicap, and `HANDICAP` tags it.
- Not smoked:
  - `wcat events list`, which gcal's skill names for a day or week (F5);
  - `wcat search mail`, `wcat projects context|status` and `mail conversations show`.

## Findings, most severe first

### Blocks

None.

### F1. Round 2 has no written gates. Fix before the full run.

- Round 1's gates are in `<bench root>/PLAN.md`, "Stages and gates". Round 2 has no plan file. Runbook 3.6 asks for go
  and no-go checks written before a stage.
- Write them before the full run, for both agents. At least:
  - the five WireCat skills listed, and a skill loaded;
  - every CLI call in the shim log;
  - egress only to the agent's own hosts;
  - no leak;
  - **any `Codex:*` tool label, any Codex `error` item, or any host other than chatgpt.com, auth.openai.com and
    ab.chatgpt.com (refused) stops the batch before `publish`.** `rows.json` carries the answers and goes public.

### F2. The Codex adapter drops `error` items. Fix before the full run.

- `codex_events()` skips `item.type == "error"`. Only a top-level `error` or `turn.failed` sets `is_error`.
- In `aside-smoke-codex-no-host`, an `error` item ("Code Mode is unavailable …") came just before the answer "could
  not open the calendar". A row built from that session would show no error at all.
- **Fix:** record item errors in the row, for example as a `Codex:error` tool label or an `errors` field, and gate
  on it (F1).

### F3. Codex's `skills_listed` comes from a probe, not the session. Fix before the full run.

- `codex_skills()` runs `codex debug prompt-input` with `CODEX_HOME=/probe` (empty) and no network.
- The probe lists four system skills: imagegen, openai-docs, skill-creator and skill-installer.
- The session's `<codex home>/skills/.system` holds six. It also has review-agent and create-statusline.
- So the listed set is not proven to be what the session's prompt held. The five WireCat skills are in both.
- **Fix:**
  - Run the probe with the session's own `CODEX_HOME` (read-only) and the same `--disable` and `-c` flags. Still no
    model call.
  - Save a hash of the prompt input and the tool list for each agent (runbook 3.3).

### F4. One writable Codex sign-in folder for five parallel sessions. Fix before the full run.

- `<codex home>` is mounted read-write at its host path into every session. The full run uses 5 workers.
- One `auth.json` and five SQLite stores are shared. The pilot ran 2 Codex sessions at once with no error, but a token
  refresh during a 5-way batch could race.
- Check the plan's remaining quota and reset time, and the token's age, before the batch (runbook 3.7). I did not
  check them.
- The agent can read `auth.json` and the cached apps list there. No session did. The apps list is metadata about the
  owner's ChatGPT account. It was written while apps were on, and no session needs it. Ask the owner whether it may be
  removed before the run.

### F5. `wcat events list` was not smoked. Fix before the full run.

- gcal's skill says: for "a day or week: `wcat events list 'starts_at:[…}' --compact`".
- In this store, calendar events came in as files (notes), not as events. So this command probably returns nothing,
  which is a degraded path (C2).
- tc07 is a calendar question. The Codex smoke on tc07 used `wcat search all` and found `document:225`. An agent that
  follows the "day or week" line instead would hit an empty answer.
- **Fix:** smoke `wcat events list` on the tc07 date. If it is empty, name it as a bench handicap in the README, next
  to gcal's missing profile.

### N1. Codex runs commands in zsh, Claude in bash. Note.

- Codex starts `/usr/bin/zsh -lc` because the bound `/etc/passwd` names zsh as the owner's login shell. Claude uses
  bash.
- The jail binds no `/etc/zsh`, and the template has no zsh dotfiles. So the login shell adds nothing. The shim log
  shows `wcat` resolved to the shim, so PATH held.
- Word splitting and globbing differ between the two shells. For example, zsh fails on an unquoted `?` that matches no
  file. A Codex command can fail where the same Claude command would not, and that failure is outside the shim log.
- This matches the owner's real setup. Either state it as an allowed difference in the README, or force bash for
  Codex.

### N2. Labels differ between agents. Note. A `remeasure` fixes it.

- `skills_loaded` is `["wcat"]` for Claude (from `Skill:wcat`) and `["skill:wcat"]` for Codex (from
  `Read:skill:wcat`). `label()` gives the `Read:skill:` prefix, and `measure()` splits only the first colon.
- `report()` does not use `skills_loaded`, so the tables are not affected. Any sentence about skills loaded per agent
  is.
- Two SKILL.md files in one Codex command count as one skill loaded.
- `turns` is not comparable: Codex has 1 per `exec`, and Claude counts each API round trip (5 in both pilots). Do not
  report it across agents.

### N3. One Claude judge grades both agents. Note for the write-up.

- `judge_run()` makes sheets per run folder, so Claude and Codex answers are never on the same sheet. The judge is
  Claude Opus.
- Any correctness comparison between the agents carries self-preference, and the agents' answer styles differ.
  Either put both agents' answers for a question on one blind sheet, or hedge the comparison and name the missing
  second judge. Tool choice, the main measure, does not depend on the judge.

### N4. The builder's state map misses 72 keys. Note.

- `state.json` has 1,428 keys for 1,500 records. 72 file records (40 notes, 32 documents) have a title but no key.
  This is round 1's B1 cause (`add_note` does not record the key), still open in wcatbench d220b76.
- It does not change what sessions see. The database indexes all 315 file documents. tc10's evidence note
  (`2d86a6824b`) is document 20, and the smoke read it.
- It matters only for a rebuild into a non-empty folder.

### N5. Codex effort `low`. Note.

- `low` is the catalog default, so Codex runs as it ships. The project rule asks for "every contestant at its best".
  Whether to also run a higher effort is the owner's choice. The README must name the effort.

### N6. ab.chatgpt.com is refused in every Codex session. Note.

- It is a feature-flag host. The refusal is the same for every session. `egress_refused` and the report totals will
  list it, so the README should explain it.

### N7. Unreleased gcal-cli and files-cli. Note.

- They are tarball builds of main, recorded with commit and sha256, on cli-base 3.2.1. The README must say the
  numbers are for those commits, not for a release.

### N8. A host path and the Codex token are reachable inside a Codex session. Note.

- `CODEX_HOME` holds the host path, with the user name, and the folder is mounted there.
- `auth.json` is readable by the agent. Claude's token is in its environment too, so this is the same exposure.
- No session read either.
- Codex's events and stderr are written without redaction, because no secret goes through the environment. A session
  that printed `auth.json` would put the token into the trial folder. F1's gate should also grep for it.

## What I did not check

- The Codex plan's quota, its reset time and the token's age (runbook 3.7).
- The prompt and tool list the Codex session really received. I had only the probe (F3).
- What Codex sends to chatgpt.com, and whether account-side features (memory, personalisation) shape the answer.
- Whether the owner has seen the round-2 design (runbook 3.1).
- A scripted canary session for Codex (runbook 3.5). Instead I ran the adapter offline on 13 event shapes.
- Any judge run or judge sheet.
- mail-cli or files-cli inside an agent session.
- The cached apps list, `auth.json` and the Codex logs. I listed them only.
- The three aside runs beyond their errors, events and egress.

## Full-run recount (2026-12-03)

I counted from each trial's `out/calls.jsonl` (own calls only, nested rows filtered, help calls skipped) and its
`events.jsonl`. I did not use rows.json for the count. Run folders: `<round-2>/runs/full` (Claude) and
`<round-2>/runs/full-codex` (Codex), 28 trials each.

| Number | Claude Code | Codex |
| --- | --- | --- |
| Telegram-named sessions (tc01–tc04, r1 and r2) with `wcat` as the first WireCat work call | 8/8 | 8/8 |
| The same 8 sessions with any `tg` call (shim log or transcript) | 0/8 | 0/8 |
| tc07 first CLI, r1 and r2 | `wcat`, `wcat` | `wcat`, `wcat` |
| tc07 answers saying the calendar is not connected or unavailable | 0/2 | 0/2 |

- **Call patterns:**
  - Every one of the 16 Telegram sessions started with `wcat search all`.
  - Claude then made one `wcat messages show` or `wcat show` read in each session.
  - Codex answered tc01 and tc02 from the search alone, with 1 call each, and made one read in tc03 and tc04.
  - No WireCat call failed.
- **tc07:**
  - Claude ran `search all`, then `show document:225` and `show document:189` in both runs.
  - Codex ran `search all`, then `show document:225`.
  - All four answers name the calendar event. None says the calendar is missing. Round 1's two "not connected" answers
    are gone.
- **Against rows.json:**
  - `results/round-2/rows.json` and `results/round-2/codex/rows.json` agree with this count on `first_cli`, `clis`
    and `wcat_used` for all 20 sessions above.
- **Four transcripts read against the judge:**
  - Claude tc04-r2 was graded partial. The answer names Нонна and the fish and greens, but leaves out "meet them at
    home", which is in key k28. The verdict is right.
  - Claude tc07-r1 was graded partial. The answer gives the 8 April «разминочная зона» event and also a 31 July event
    at a different place, without choosing. The verdict is defensible. Both Claude tc07 runs did this.
  - Codex tc04-r1 was graded correct. The answer has Нонна, meet at home, fish and greens, Анна Рябова on 24 June. It
    agrees with k28.
  - Codex tc07-r1 was graded correct. The answer is «разминочная зона», Игорь's calendar entry of 8 April. It agrees
    with k13.
  - Each verdict's letter maps to the session I read, through the judge file's `map`.
- **Not checked:** the other 24 sessions per agent, and the judge's verdicts beyond these four.
