# Tool choice: wcat or a per-service CLI

When Claude Code answers a question about the owner's messages, mail and notes, and every WireCat CLI is installed
with its skill, which tool does it use? Synthetic data, 14 questions, 2 runs each, 2026-12-02.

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
