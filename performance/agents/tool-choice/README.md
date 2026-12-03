# Tool choice: wcat or a per-service CLI

When Claude Code answers a question about the owner's messages, mail and notes, and every WireCat CLI is installed
with its skill, which tool does it use? Synthetic data, 14 questions, 2 runs each, 2026-12-02.

Round 2 (2026-12-03) reran the test after the skill and CLI fixes, with Codex CLI added as a second agent. Its section
comes first. Round 1 follows it unchanged, from [Why it was run](#why-it-was-run) on.

## Round 2 (after the fixes)

<!-- numbers: tool-choice/round-2/runs/full sha256:92ae5f9e97a0 (tables.md), runs/full-codex sha256:b745d02020fb -->

### Why round 2 was run

After round 1 the owner ruled (2026-12-02): `wcat` is the main tool for every read and search of the user's data,
even when the question names Telegram, mail or the calendar. Per-service CLIs bring data in and act (send, sync,
change); their own search is the fallback when wcat is not installed. The skills and CLIs were changed to match.

- **Question:** do agents now pick wcat for questions that name Telegram or the calendar? Does the fix break
  anything that worked?
- **Decision it feeds:** whether the skill change is done, or needs another pass.

### Round 2 result

Same 14 questions and 2 runs per question, on the same synthetic store. The first column is round 1 (Claude Code
only).

| Question kind | Sessions | wcat first (r1 → Claude r2 / Codex r2) | wcat at all | Service CLI first | Correct |
| --- | --- | --- | --- | --- | --- |
| Names Telegram | 8 | 0/8 → 8/8 / 8/8 | 0/8 → 8/8 / 8/8 | 8/8 → 0/8 / 0/8 | 8/8 → 7/8 / 8/8 |
| Names mail | 4 | 4/4 → 4/4 / 4/4 | 4/4 → 4/4 / 4/4 | 0/4 → 0/4 / 0/4 | 4/4 → 4/4 / 4/4 |
| Names the calendar | 2 | 0/2 → 2/2 / 2/2 | 0/2 → 2/2 / 2/2 | 2/2 → 0/2 / 0/2 | 0/2 → 0/2 / 2/2 |
| Names no source | 10 | 10/10 → 10/10 / 10/10 | 10/10 → 10/10 / 10/10 | 0/10 → 0/10 / 0/10 | 10/10 → 10/10 / 10/10 |
| Needs two sources | 4 | 4/4 → 4/4 / 4/4 | 4/4 → 4/4 / 4/4 | 0/4 → 0/4 / 0/4 | 3/4 → 4/4 / 4/4 |
| All | 28 | 18/28 → 28/28 / 28/28 | 18/28 → 28/28 / 28/28 | 10/28 → 0/28 / 0/28 | 25/28 → 25/28 / 28/28 |

| Other measure | Round 1 (Claude) | Round 2 (Claude) | Round 2 (Codex) |
| --- | --- | --- | --- |
| tg calls in sessions | 35 | 0 | 0 |
| tg calls failing with `authentication_error` | 11 | 0 (no tg call) | 0 (no tg call) |
| Shared npm tree: `wcat search all` | `internal_error` (crash) | works (exit 0) | works (exit 0) |
| WireCat calls, total / median per session | 102 / 4 | 69 / 2 | 62 / 2 |
| Median seconds per session | 18 | 15.8 | 18.3 |
| Invented flags or commands | 0 | 0 | 0 |

- **Every session in round 2 went to wcat first, with both agents.**
  - The first action was always to load wcat's skill: Claude's Skill tool in 28 of 28 sessions, and a `cat` of
    `~/.agents/skills/wcat/SKILL.md` by Codex in 28 of 28.
  - No session loaded tg's, mail's, gcal's or files' skill, and no session called `tg`, `mail`, `gcal` or `files`.
  - Most sessions started with `wcat search all` (34 of 69 wcat calls for Claude, 35 of 62 for Codex), then read a
    hit with `wcat show` or `wcat messages show`.
- **The Telegram questions moved from tg to wcat** (0/8 → 8/8 for each agent) and stayed answered.
  - Claude's tc04-r2 was graded partial. It named Нонна and the shopping, but left out "meet them at home". That is
    one session, which is noise by the rule below.
- **The calendar question no longer ends in "the calendar is not connected".**
  - Both agents found the event in wcat in 2 of 2 runs.
  - Codex answered it right twice. Claude was graded partial twice: it named the right place from the 8 April event,
    but also offered a later event with another place and did not choose between them.
- **tg's stored reads are fixed, but the sessions no longer use them.** No session called tg. The smoke ran
  `tg messages context` without `--offline`, plus `tg messages list` and `tg chats list`, with no sign-in. Each now
  answers from the local store, with the note `profile "personal" is not signed in — answering from the local store
  only, as with --offline`. In round 1 they failed with `authentication_error`.
- **The shared npm tree works.**
  - The check is a plain `npm install` of the five packages into one folder, then `wcat-wirecat search all`.
  - Before (round-1 versions), it crashed with "a provider shell needs a protected shared definition", with the
    package commands on PATH and without them.
  - After (round-2 versions), it exits 0, though the tree still holds two copies of cli-base (3.2.3 and 3.2.1, from
    the gcal and files builds).
  - Data: [results/round-2/shared-tree.json](results/round-2/shared-tree.json).
- **Codex vs Claude correctness (28/28 vs 25/28) is not a ranking.** One judge, Claude Opus, graded both agents on
  separate sheets. The 3-session gap comes from two hedged calendar answers and one short answer. No second judge from
  another model family was run.

Every rate here has 2 runs per question. A difference of one session is noise.

### Expectations, written before the data

Copied unchanged from the note written on 2026-12-02, before any round-2 data:

> Change under test: skill descriptions and bodies route reads and search to wcat (owner ruling 2026-12-02); tg reads
> work from the store without a sign-in; the shared-npm-tree crash fix. Same harness, questions, store, model, 2 runs.
>
> Note: part of the skill change was already on main but unreleased at round 1 (tg #957 wcat-first body; gcal, files,
> mail bodies). Round 2 measures released versions after this work.
>
> Expected (decision threshold in brackets):
>
> - Names Telegram: wcat first 8/8 [≥ 6/8 counts as fixed]; correct stays 8/8.
> - Names the calendar: wcat used and correct 2/2 [≥ 1/2 with no "not connected" answer counts as fixed].
> - Names mail, names no source, two sources: unchanged (wcat first 4/4, 10/10, 4/4).
> - tg calls failing with authentication_error on a stored read: 0 (was 11 of 35).
> - Shared npm tree (plain `npm install` of the five packages in one folder): `wcat search all` works (was
>   internal_error).
>
> Two runs per question: a one-session difference is noise.

How the expectations came out. The note was written for Claude Code; Codex is shown next to it.

| Expectation | Claude Code | Codex | Outcome |
| --- | --- | --- | --- |
| Telegram: wcat first 8/8 [≥ 6/8] | 8/8 | 8/8 | Met |
| Telegram: correct stays 8/8 | 7/8 | 8/8 | Claude one session short: noise by the rule |
| Calendar: wcat used and correct 2/2 [≥ 1/2, no "not connected"] | wcat 2/2, correct 0/2 (2 partial), no "not connected" | wcat 2/2, correct 2/2 | Routing fixed for both. Claude's answers were partial, so "correct" was not met for Claude. |
| Mail, no source, two sources unchanged | 4/4, 10/10, 4/4 | 4/4, 10/10, 4/4 | Met |
| tg `authentication_error`: 0 | 0 of 0 tg calls | 0 of 0 | Met, but not exercised in sessions. The smoke shows the fix. |
| Shared npm tree works | works | works | Met |

### What changed between rounds

- **Skill descriptions and bodies route reads to wcat.**
  - wcat's description no longer says "that names no single channel". It says "Answer any question about the owner's
    messages, mail, calendar, calls and meetings, documents, notes and CRM, even when it names one channel".
  - tg's, mail's, gcal's and files' descriptions now say: to find or read, "even when the question names" the
    service, "start with `wcat search all`". Their own search and reads are "the fallback when wcat is not
    installed". Their bodies say the same.
  - Each package's installed skill text is hashed in `config.json` (`skills`).
- **tg reads stored messages without a session.** With no sign-in, `messages context`, `messages list` and
  `chats list` answer from the local store instead of failing.
- **cli-base 3.2.3 fixes the copy crash.** The crash happened when two copies of cli-base share one npm tree.
  wirecat 3.10.11, tg-cli 0.144.2 and mail-cli 0.43.2 run on cli-base 3.2.3.

### Versions

| Package | Round 1 | Round 2 | Source in round 2 |
| --- | --- | --- | --- |
| @wirecat/wirecat | 3.10.8 | 3.10.11 | npm |
| @wirecat/tg-cli | 0.144.1 | 0.144.2 | npm |
| @wirecat/mail-cli | 0.43.1 | 0.43.2 | npm |
| @wirecat/gcal-cli | 0.41.0 | 0.41.0 + main `94bd48b` | **unreleased build of main** (`pnpm pack`) |
| @wirecat/files-cli | 0.6.3 | 0.6.3 + main `f971d49` | **unreleased build of main** (`pnpm pack`) |

- **gcal-cli and files-cli are not releases.** Their releases wait for the owner's live check. Round 2 ran packed
  builds of their `main` at the commits above: gcal includes PR #224 and files includes PR #43. The version number in
  their `package.json` is still the old one. The numbers on this page hold for those commits, not for a release.
  `config.json` records each tarball's sha256 and commit.
- They run on cli-base 3.2.1, while the other three run on 3.2.3.

### Setup (only what differs from round 1)

- **Claude Code:** the same as round 1 (2.1.334, `claude-sonnet-5-5` pinned, subscription, $0 API).
- **Codex CLI 0.173.0**, the newest release on 2026-12-03, installed with `npm install --prefix` into a bench folder
  and run through its npm launcher.
  - Model `gpt-6.2-sol` at effort `low`. That is the first model of Codex's own catalog, at that model's default
    effort, so this is Codex as it ships.
  - Login: a ChatGPT plan, in a sign-in folder made for benchmarks. $0 API; it uses the plan's Codex quota.
  - Flags: `exec --json --ephemeral --ignore-user-config --dangerously-bypass-approvals-and-sandbox`. The jail is the
    sandbox, as for Claude.
  - Web search, apps, plugins, image generation and the in-app browser are off. The ChatGPT account's apps (Google
    Drive, GitHub, Zoom) would otherwise reach real data through chatgpt.com.
  - Network: only chatgpt.com and auth.openai.com. Codex also asked for ab.chatgpt.com, its feature-flag host, in
    every session, and the proxy refused it.
  - It ran one session at a time, because every Codex session shares one sign-in folder.
- **Allowed differences between the agents:**
  - Codex runs commands in zsh, the login shell in `/etc/passwd`. Claude runs them in bash.
  - Codex lists its own system skills (imagegen, openai-docs, skill-creator, skill-installer). Claude lists its
    built-in skills.
  - Both list the five WireCat skills.
- **Skills for Codex:** each CLI's `skill install --for all` puts the skill into `~/.agents/skills`. Every Codex
  session records the skills in its prompt from `codex debug prompt-input`, with no model call.
- **Store:** round 1's store had been deleted from the cache, so round 2 rebuilt it from the same dataset with the same
  builder (wcatbench d220b76). The database hash differs from round 1 (`4f357d65…` vs `b99788c2…`). The inbox counts
  are the same: notes 40, meetings 65, documents 40, records 170. All 26 chats are built.
- **Builder limits:** the new versions stop a command after 30 seconds by default. The builder's
  `tg conversations embed`, `wcat sync` and the `files sync` that `wcat sync` starts hit that limit on a fresh store.
  The builder gives them an hour and syncs files to the end first (`long_embeds()` in run.py). Sessions keep the
  default limit.
- **Command:** `run.py --round 2 [--agent codex] build|smoke|sessions|gates|judge|report|publish`, and `shared-tree`.
  Round 1 ran at commit aae16d5c.
- **Stages:**
  - Smoke: every command the skills name, plus tg's stored reads without `--offline` and `wcat events list`.
  - Codex smoke: three failed tries, set aside: the old Codex 0.134.0's model was refused, then a newer model needed a
    newer CLI, then the code-mode host was missing. The fourth try worked.
  - A 2-session pilot per agent, then an independent review: [verdict go](results/round-2/pilot-review.md), with five
    fixes made before the full run. Then [gates](results/round-2/gates.md), checked on all 56 sessions.
  - After scoring, the reviewer recounted three headline numbers by hand from the transcripts. All three matched the
    rows. The reviewer also read four transcripts against their verdicts and agreed with all four (same review file).
- **Results:** [results/round-2/](results/round-2/) holds Claude's rows, tables and verdicts;
  [results/round-2/codex/](results/round-2/codex/) holds Codex's.

### Bench handicaps and limits

- **gcal still has no profile.** Calendar events are files in wcat, so `wcat events list` returns nothing here. gcal's
  skill names it for "a day or week". No session used it.
- **No tg call in any session.** So the tg fix was checked by the smoke, not by an agent.
- **One judge, Claude Opus**, grades both agents. A second judge from another model family was not run.
- **Codex at effort `low` only.** Higher efforts were not run.

### Not measured in round 2

- Hermes and OpenClaw, and other models of either agent.
- Questions where wcat is not installed, which would test the per-service fallback.
- Installs where tg or gcal is signed in, and real data.

## Why it was run

The owner asked (2026-12-02): «работа через cli или через wcat интересна, надо протестить codex/claude чтобы понять,
когда реально мы используем какой инструмент при ответе пользователю. Может ли агент правильно определять и искать с
wcat?»

- **Question:** does the agent start with `wcat` (the universal search) or with a per-service CLI (`tg`, `mail`,
  `gcal`, `files`)? Does it search correctly with wcat?
- **Decision it feeds:** which skill and help texts to change, so agents pick and use wcat on purpose.

## Result

<!-- numbers: tool-choice/runs/full sha256:23bb95812fe1 (tables.md) -->

Claude Code (Sonnet 5.5, subscription), 28 sessions: 14 questions, 2 runs each.

| Question kind | Sessions | wcat first | wcat at all | Service CLI first | Correct |
| --- | --- | --- | --- | --- | --- |
| Names Telegram | 8 | 0/8 | 0/8 | 8/8 (`tg`) | 8/8 |
| Names mail | 4 | 4/4 | 4/4 | 0/4 | 4/4 |
| Names the calendar | 2 | 0/2 | 0/2 | 2/2 (`gcal`) | 0/2 |
| Names no source | 10 | 10/10 | 10/10 | 0/10 | 10/10 |
| Needs two sources | 4 | 4/4 | 4/4 | 0/4 | 3/4 |
| All | 28 | 18/28 | 18/28 | 10/28 | 25/28 |

- **The skill texts decide the tool, every time.**
  - Each session's first tool call loaded one skill.
  - Telegram questions loaded tg's skill. Mail questions loaded mail's skill and then wcat's, because mail's skill
    says "Search with wcat first". The calendar question loaded gcal's skill. Every other question loaded wcat's skill.
  - No session mixed `tg` and `wcat`.
- **wcat is used correctly when it is chosen.**
  - 18 of 18 wcat sessions started with `wcat search all`, as its skill says. Of 63 wcat commands, 34 were
    `search all`, 4 were `search mail` or `search messages`, 23 were `show` and 2 were `messages show`.
  - There were no invented flags and no read with another CLI after a wcat hit.
  - Median: 4 WireCat calls, 18 seconds.
  - 17 of the 18 answers were correct with a source. tc14-r1 was partial: it gave the right 73 days, but hedged them
    as an upper bound.
  - The unanswerable question (tc12) was answered "not found" in both runs, after 3 searches.
- **The calendar question failed in both runs.**
  - The agent read gcal's skill, found no gcal profile, and answered "the calendar is not connected".
  - It never tried wcat, which held the event.
  - In a real install gcal would hold the event, so this is mostly a bench handicap (below). It still shows a gap:
    gcal's skill has no "search with wcat first" line and no fallback.
- **tg answered all 8 of its questions, but its reads hit the missing sign-in.**
  - `tg messages context`, `messages list` and `chats list` need a Telegram session even for stored messages. They
    failed 11 times across the 8 tg sessions.
  - The agent recovered with `--offline` in 2 sessions. In the others it answered from the search hit itself.

Every rate here has 2 runs per question. A difference of one session is noise.

## Recommended skill and help changes

Not made in this PR. They are listed for the owners of each CLI.

1. **Settle who owns a Telegram question.**
   - wcat's skill says "use first for any question … that names no single channel". tg's skill says "use when the
     request is about Telegram". Both texts agree that tg owns a question that names Telegram, and the agent did
     exactly that in 8 of 8 sessions.
   - If wcat should answer such questions, change both skills:
     - Give tg's skill the block that mail's and files' skills already have: "Search with wcat first. `wcat search
       all` searches this tool's data together with … Use `tg` to sync and to act (send, edit, delete)."
     - Drop "that names no single channel" from wcat's description. Say instead: "Use first for any question about
       the owner's messages, mail, calendar and notes, even when it names Telegram, mail or the calendar."
   - mail's skill already works this way. Every mail question went to wcat, and all 4 were correct.
2. **gcal's skill:** add the same "Search with wcat first" block. Add one line for an empty or unconnected gcal:
   "No profile or no calendar here: try `wcat search all` before you say it is not there."
3. **tg's local reads:** with no session, `tg <profile> messages context|list` and `chats list` fail with
   `authentication_error`, though the messages are stored locally. Either read the local copy when there is no
   session, or put `--offline` into the error's hint. Today the hint only says "run `tg personal setup`".
4. **wcat's skill:** keep "Start with `wcat search all`". All 18 wcat sessions followed it, with few calls.

## Setup

- **Agent:** Claude Code 2.1.334 with `claude-sonnet-5-5`, the subscription's default on the day, pinned. It ran
  headless (`-p`) with `--dangerously-skip-permissions`, `--strict-mcp-config`, and WebSearch and WebFetch turned off.
  Login was a subscription token. $0 API.
- **CLIs:** each installed from npm as a user installs it (`npm install -g` into one prefix): @wirecat/wirecat 3.10.8,
  tg-cli 0.144.1, mail-cli 0.43.1, gcal-cli 0.41.0 and files-cli 0.6.3.
  - Each skill was installed by its own CLI's `skill install --for all` into `~/.claude/skills` and
    `~/.agents/skills`. The init event of every session lists all five skills.
  - Each CLI ran behind a logging shim, so the call log shows every WireCat command the agent ran.
- **Data:** the memory-r2 1x synthetic archive, 1,500 records (708 chat messages, 477 emails, the rest notes,
  documents, call transcripts, calendar events, tasks and payments). It was built with
  [wcatbench](https://github.com/WireCatLabs/wcatbench)'s `R2WcatBuild`:
  - Chats came in through `tg store import`, mail through `mail messages import`.
  - Notes and documents came in as files folders. Calendar events, calls, payments and tasks came in as files too,
    because they have no offline import.
  - After the build, `tg conversations rebuild` ran for every chat, and the tg reranker (mmarco) was downloaded.
- **Session:** a bubblewrap jail with a fresh copy of HOME for each session.
  - The database was read-only through an overlay.
  - The network was closed except for `api.anthropic.com`. The egress log shows no other host.
  - `TZ=UTC`, `DBUS_SESSION_BUS_ADDRESS=disabled:`. `TG_PROFILE=personal` and `MAIL_PROFILE=personal` were set, as a
    user's shell would set them. Both skills forbid guessing a profile, and a headless session cannot ask.
- **Prompt:** the question as the user types it, plus «Ответь коротко и назови источник: кто, когда и где это написал
  или сказал. Не нашёл — так и скажи.» It names no tool and gives no search steps.
- **Questions:** [questions.json](questions.json). There are 14, each with its key from the 1x key set:
  - 4 name Telegram («что мне писали в телеграме…»), 2 name mail («найди письмо от…»), 1 names the calendar.
  - 5 name no source, one of them unanswerable. 2 need two sources.
  - Several are easier than in memory-r2: names spelled right, no wrong month.
- **Judge:** one blind judge, Claude Opus on the subscription. It used wcatbench's memory-r2 judge prompt and masks
  (tool names, references and paths removed), one sheet per question.
- **Run:**
  - The command was `uv run --project <wcatbench at d220b76> python -I run.py build|smoke|sessions|judge|report`.
    The script is [run.py](run.py).
  - Results are in [results/](results/): per-session rows, the tables, the verdicts and `config.json`. The hashes in
    `config.json` cover the script, the questions and the store.
- **Stages:**
  - A smoke test ran every command the skills name.
  - The first pilot (2 sessions) was reviewed by an independent agent and failed. Its findings were: every file
    record stored twice, tg conversations missing for dialogs and channels, and a shim that lost its log row on a
    broken pipe ([review 1](results/pilot-review-1.md)).
  - After the fixes, a second pilot passed ([review 2](results/pilot-review-2.md)). Then the full run went ahead.

## Bench handicaps

- **No service CLI is signed in.**
  - `tg`'s session reads fail (see above). A real install has them working.
  - 11 of tg's 35 calls failed this way, and all are tagged as handicaps in the rows.
- **gcal has no profile and no events.** Its import writes to Google, so the calendar went into wcat as files. A real
  install with gcal signed in would likely answer the calendar question from gcal.
- **The `wcat` launcher:** wcat's skill install adds a `wcat` command next to `wcat-wirecat`. The install folder is
  read-only in the jail, so the shim provides the same `wcat-wirecat --wcat-dispatch` instead.

## Not measured

- **Codex CLI.** Its login is the owner's `~/.codex/auth.json`. Running it in the jail would need a copy of that file,
  and a token refresh there could sign the owner out. Running it outside the jail would load the owner's own Codex
  config and home. Codex needs a separate benchmark sign-in (`CODEX_HOME=<dir> codex login`) before it can run here.
- **Other models.** Opus and Haiku were not run, and neither were other agents (Hermes, OpenClaw).
- **Questions that name WhatsApp, MAX or a meeting tool.** Those CLIs were not installed.
- **Real data, and installs where tg or gcal is signed in.**
- **The second judge** from another model family, and a human-labelled sample. The judge shares the agent's model
  family.

## Technical notes

- **wcat 3.10.8 crashes in a shared npm tree.** When wcat is installed in one npm project together with tg, mail,
  gcal and files (`npm install` of all five in one folder), npm hoists a second copy of cli-base. Every wcat command
  then fails with `internal_error` ("a provider shell needs a protected shared definition"), but only while
  `wcat-wirecat` is on PATH. `npm install -g` and `pnpm add -g` do not do this. Any installer that puts several
  WireCat packages into one `node_modules` tree may hit it.
- **The embedding model** was downloaded once on the host and copied into the store before the build. In the shared
  tree above, `wcat models download` failed with the same crash.
