# Provider and model tier: does the agent's model change what it finds with wcat?

**Status: final tables of 2026-12-16.** Claude Code and Codex CLI complete (2026-12-13). Kimi through opencode 92 of
96 sessions (2026-12-13 to 12-14; the plan's monthly limit stopped the last 4). Gemini through agy **partial**: low
effort, run 1 only, 23 of 24 sessions; it continues after the agy weekly reset of 2026-12-20, and the round is
judged again then. The design was written on 2026-12-11, reviewed by an agent that did not write it ([review
findings](#design-review-and-what-changed)), and changed before any paid session. Results are in
[Results](#results).

## Why this is run

WireCat is used from many agents. People ask which agent and which model they need: is a small, cheap model enough
to answer from their archive with `wcat`, or does it take the top model of a provider? Every agent test so far ran
one harness at a time:

- memory-r3 ran Hermes with one GPT model ([memory-r3](../memory-r3/README.md)).
- model-choice compared Claude Haiku, Sonnet and Opus 5.5 inside Claude Code, on LifeBench and with memo, not wcat
  ([model-choice](../model-choice/README.md)). It found no difference between the tiers.
- locomo-memory-agents swapped models inside Hermes through OpenRouter ([post 3](../locomo-memory-agents/README.md#post-3-other-models-with-wirecat)).

None of them puts the agents people use side by side with the same wcat build, the same archive and the same
questions.

- **The question.** With the same `wcat` build, the same synthetic archive and the same questions, how much does
  the answer rate change between model tiers of one provider, and between providers as each ships its own agent
  CLI?
- **The decision it feeds.** (1) A blog post: "does the provider and the model tier make a difference?", which
  extends the earlier Claude-only post to other providers. (2) The docs line on the smallest model WireCat
  recommends for answering from memory. (3) Whether `wcat` or its skill has a weak spot with one family of models,
  to fix in the tool, not in the prompt.
- **The claim it can carry.** One synthetic English archive, 24 questions (20 with an answer), 2 runs per cell, each
  agent CLI as it ships. A provider row is "agent CLI plus model as shipped", never "the model alone" (see
  [What the results can claim](#what-the-results-can-claim-and-what-not)).

## Owner rulings

Taken before any run. Items marked "default" are the design's recommended defaults, taken by default because the
owner asked for them without naming another choice (2026-12-13).

1. **Subscriptions only, no API keys** (NEED-55 = A). Claude Code on the Claude subscription (the benchmark token),
   Codex on the ChatGPT subscription, agy on a Google account sign-in, opencode on the Kimi For Coding plan. Never an
   API key, also not as a fallback.
2. **So there is no same-harness control.** No arm runs every provider's model inside one CLI. A gap between
   providers cannot be split into "the model" and "the CLI". Every provider row says so.
3. **Models** (default): Claude Opus, Sonnet and Haiku 5.5; GPT gpt-6.2-astra, gpt-6.2-sol, gpt-6-luna; Kimi k3.1-pro
   and k3; Gemini `gemini-4-hydrogen` at 2 effort levels (no paid Google key for real Gemini tiers).
4. **2 runs per cell** (default).
5. **Each CLI's shipped default effort** (default). Gemini's second level is the exception by design.
6. **No real-data arm** (default). Gemini and Kimi see synthetic data only.
7. **Questions:** no question that needs millions of tokens (owner, 2026-12-13).
8. **wcat build:** the newest released `@wirecat/wirecat` and the newest released `@wirecat/cli-core` from npm, on
   the day the round started (owner, 2026-12-13). A store built fresh with it.
9. **At most 4 sessions at a time**, memory checked before each batch. A 429 or quota refusal pauses that provider
   only.

## Data rule

The owner's real data goes only to Anthropic and OpenAI models. Kimi (Moonshot, Chinese servers) and Gemini
(Google) get synthetic or public data only. So every contestant runs on the same **synthetic** archive.

## 1. Corpus, questions, keys and judges

### Corpus

memory-r3's archive, corpus `v3-rw` at 1x: one synthetic person, 9,778 records over two years (chats, mail,
calendars, bank statements, call transcripts, documents, notes, tasks), written from scratch and published under
CC BY 4.0 ([dataset README](https://github.com/WireCatLabs/wcatbench/blob/main/docs/datasets/memory-r3.md)). It is
too big to read whole and every kind reaches wcat through its own import
([memory-r3 setup](../memory-r3/README.md#record-kinds-and-how-each-reaches-wcat)). The native export is the one
with memory-r3's fixed Slack senders (`native/1x-fixed-d1`). "Now" is Monday 30 November 2026, 09:30
Europe/London, and every session runs with `TZ=Europe/London`.

Why this set and not LifeBench or LoCoMo: it is our own, it has latest-record-wins keys, unanswerable questions and
trap records, and it has per-question token use from 1,100+ earlier wcat sessions to bound cost by.

### Question selection (fixed before any run)

[select.py](select.py) draws the set. Its output is committed here: [pool.json](pool.json) (every eligible question)
and [selection.json](selection.json) (the 24 drawn). The rule:

1. **Sets.** heldout-1, heldout-2, heldout-3 and unans-1.
2. **Keys.** The reviewed keys (`keys-reviewed.json`) where a set has them. A key the post-run key review touched,
   dropped, flagged by an audit (`audit_flag`), or listed in `scoring-exclusions*.json` is out, so no question with
   a doubted key is used.
3. **Token bound.** The median input tokens of the question's earlier wcat sessions in memory-r3 (Hermes with
   gpt-5.6-terra) must be under 1,000,000: the owner's "no question that needs millions of tokens". Earlier
   correctness is never read.
4. **Strata and quotas.** Inside a stratum the ids are sorted, shuffled with seed 20261211, and the first n taken.

| Stratum | Key type | Eligible | Drawn |
| --- | --- | ---: | ---: |
| Single fact | `single` | 27 | 5 |
| Latest record wins (a correction, a moved or cancelled plan) | `update`, `cancel` | 16 | 6 |
| List | `aggregation` | 6 | 3 |
| Across sources | `multisource` | 11 | 3 |
| Date or time | `temporal` | 4 | 3 |
| No answer in the data | `unanswerable` | 26 | 4 |
| All | | 90 | 24 |

- Earlier wcat sessions on the 24 drawn questions: median input 44,856 tokens. The highest answerable median is
  123,843; the highest of all is 350,074, a no-answer question. No question comes near a million.
- The sets give 6, 5 and 11 questions from heldout-1, -2 and -3, and 2 from unans-1. The no-answer stratum has 2
  from unans-1 and 2 from the held-out sets.
- The first draft capped the median at 100,000. The design review showed that the cap removed the questions GPT
  searched longest on, which GPT also answered less often (0.33 against 0.67 earlier correctness), so it tilted the
  set toward GPT. It was raised to the owner's bound and the set redrawn before any session (review F12).
- Reproduced on 2026-12-13: a second run of `select.py` on the same inputs gave byte-identical `pool.json` and
  `selection.json`.
- Numbers from this set are not comparable with memory-r3's 60 of 90: other questions, other agents, prompt B.

### Prompt

memory-r3's **prompt B**, byte for byte: the date line, one line naming `wcat` as the memory tool, and the question
as the user would type it. No search procedure, no "verify", no "cite the source"
([runbook](../../../docs/dev/BENCHMARK-RUNBOOK.md#1-before-any-data)).

**The session clock is not frozen** (review F4). The prompt says it is 30 November 2026. Claude Code also writes the
real date of the run into its own system prompt, and other CLIs may. A static binary cannot be given a fake clock
here. This is pre-registered as a difference every contestant has in the same way where its CLI adds a date; system
prompt hashes are compared with the date masked.

### Judges, frozen before data

memory-r3's judge, unchanged: the frozen value-only rule text (prompt B asks for no source), KEYS-LATEST (the latest
record that states a current value wins), one sheet per question with every cell's answer of both runs on it, blind,
random order per sheet, tool names, model names, paths and record ids masked.

- **Judge 1:** Claude Haiku 5.5 through Claude Code headless.
- **Judge 2:** GPT gpt-5.6-terra through Codex CLI 0.172.0, effort medium (the build memory-r3 judged with).
- **A run is correct** when both judges say "correct". A split goes to a third reader (Claude Sonnet 5.5, fresh,
  blind, the same rule text); until settled it counts as not correct.
- **Planted answers.** Every sheet carries 2 planted wrong answers on topic (memory-r3's IDEA-28). Each judge's pass
  rate on them is reported; this is the calibration.
- **Self-preference.** Each judge grades its own family here. The report gives each judge's acceptance of answers
  the other side ruled wrong, split by contestant family, pre-registered now.

## 2. Contestants

Four agent CLIs, each with its own provider's models, the way a user runs them. Pinned on 2026-12-13 by binary hash
(the hashes are in the round folder's `tools/bin/SHA256SUMS`):

| Agent CLI | Pinned | Sign-in in the jail | Models (tiers) | Effort |
| --- | --- | --- | --- | --- |
| Claude Code | 2.1.346 | the benchmark subscription token, in the environment only | `claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5` | `medium`, the documented default for all three ([model config](https://code.claude.com/docs/en/model-config), read 2026-12-13), passed with `--effort` because the CLI does not print it |
| Codex CLI | 0.177.4 (npm, whole vendor folder) | a copy of the owner's ChatGPT sign-in file per session, deleted after it | `gpt-6.2-astra`, `gpt-6.2-sol`, `gpt-6-luna` | not passed; the CLI's defaults from its model list: astra `low`, sol `low`, luna `medium` |
| Antigravity CLI (`agy`) | 1.5.29 | a file sign-in made once for the round by the owner, copied into the session's home per session and deleted after it | `gemini-4-hydrogen-low` only (see [Gemini](#gemini)) | the model id carries the effort |
| opencode | 2.4.3 | the Kimi plan key, in the environment only | `k3.1-pro`, `k3` | not passed (no variant) |

**A tier is the provider's own label.** Top: Opus, astra, k3.1-pro. Middle: Sonnet, sol. Small: Haiku, luna, k3.
A "tier" mixes size with generation in places (luna is from the 6 line against 6.2; k3 is older than k3.1-pro).

**k3 in opencode.** opencode 2.4.3 does not list `k3` for the Kimi plan provider, though the public models.dev
catalog does (checked 2026-12-13). Declared in the session's opencode config it is served by the plan; without it
opencode says "Model unavailable". The `-highspeed` variants and `kimi-for-coding` are left out.

### Gemini

`agy` lists one model for this account, `gemini-4-hydrogen`, at four effort levels (`-low`, `-medium`, `-high`,
`-xhigh`). Its default with no `--model` is High (agy's log: `label="Gemini 4 Hydrogen (High)"`). The design ran the
default and one level far from it, so `high` and `low`. Gemini cells are analysed apart from the tier table.

**Gemini, low effort only** (owner, 2026-12-13, NEED-73). The account's weekly agy limit is small: the canaries,
probes and 4 pilot sessions (about 1.5M input tokens) took a third of it, and the 2 high pilot sessions alone used
524k and 319k input tokens. Both cells in full (96 sessions, about 23M tokens) would take about 5 weekly windows. So
this round runs `gemini-4-hydrogen-low` only, on the same questions as every arm, until the limit stops it (10% kept
back). The high cell's 2 pilot sessions are reported, not scored.

**Web search cannot be turned off in agy 1.5.29** (owner ruling, 2026-12-13). Its permission actions are `command`,
`read_file`, `write_file`, `read_url`, `mcp`, `execute_url`, `download_url` and `unsandboxed`; `search_web` has none,
and a `PreToolUse` hook in `hooks.json` loads but does not run. The search runs on Google's side through the model
host, so the egress gate does not stop it (a jail canary got real results). The prompt stays prompt B; every
`search_web` call is counted, a session with one is invalid (not scored), and the arm stops if the pilot or stage 5
shows one. Result: see [Results](#results).

**Sign-in.** agy keeps its sign-in in the system keyring, which the jail hides. The owner made a file sign-in once for
the round folder (`bin/agy-signin`, never the owner's own keyring entry); each session gets a copy.

### How wcat reaches each agent

The same for all: the `wcat` CLI and its own skill, called through the agent's shell. No MCP server.

| Agent CLI | Skill install | Tools allowed |
| --- | --- | --- |
| Claude Code | `wcat skill install` into the session's config folder | `--tools Bash,Skill` |
| Codex CLI | `~/.agents/skills/wcat` | shell (code mode), web search off (`web_search="disabled"`) |
| agy | `~/.agents/skills/wcat` (agy reads `~/.agents/skills` and `~/.gemini/skills`, not `~/.claude/skills`; `agy -p "/skills"` lists wcat with its description) | shell (`run_command`) and file reads; `read_url`, `execute_url`, `download_url`, `mcp`, `write_file` denied; `search_web` cannot be denied (see [Gemini](#gemini)). A `read_file` of SKILL.md counts as the skill load, a `read_file` of agy's own saved long output (it cuts a tool output at about 10k characters and saves the rest under `~/.gemini/antigravity-cli/brain/`) counts as reading that wcat call's output, as Claude Code's spill file does |
| opencode | `~/.agents/skills/wcat` only (it also reads `~/.claude/skills`, so one copy) | shell and skill; `websearch`, `webfetch`, `read`, `glob`, `grep`, `edit`, `subagent` denied. A canary asked for each denied tool: none was offered. Its `question` and `execute` (code mode, no file access) tools stay and are counted by the gate |

**Gate:** in each contestant's pilot the wcat skill is listed or loaded, and 0 tool calls other than the shell and the
skill tool are made.

**Each CLI's own sandbox is off; the bench jail is the sandbox** (review F9): Claude Code
`--dangerously-skip-permissions`, Codex `--dangerously-bypass-approvals-and-sandbox` (its own bubblewrap cannot start
inside another user namespace on this machine), opencode `--auto`, agy `--dangerously-skip-permissions`.

### One wcat build for everyone

The newest npm releases on 2026-12-13, 14:30 Europe/Madrid: `@wirecat/wirecat` 3.13.1 with the import CLIs it
dispatches to (`tg-cli` 0.148.2, `mail-cli` 0.46.0, `files-cli` 0.9.0, `whatsapp-cli` 0.59.1, `slack-cli` 0.11.0,
`zoom-cli` 0.90.0), all on `@wirecat/cli-core` 3.21.2 (a pnpm override: wirecat 3.13.1 pins 3.21.1, and 3.21.2 is the
newest cli-core release). The store is built once from corpus `v3-rw` with WireCat's own imports and its default
embedding model, passes the store coverage and volume gates
([setup gates](../../../docs/dev/BENCHMARK-RUNBOOK.md#setup-gates-a-broken-setup-is-never-scored)), and is mounted
read-only (an overlay) in every session.

### Controls

| Row | What it is |
| --- | --- |
| Abstain | answers "I don't know" to every question, no model |
| Answer key | Claude Haiku 5.5 given the key's evidence text instead of wcat; must score 20 of 20 answerable |
| No memory | Claude Haiku 5.5 with no wcat and no archive; must be right on 0 answerable |

## 3. Fairness

- **Same environment.** One jail for every contestant (section 6): fresh HOME per session, the store read-only, no
  archive files, `TZ=Europe/London`, `DBUS_SESSION_BUS_ADDRESS=disabled:`, a cleared environment, one fake `agent`
  user in `/etc/passwd`.
- **Same prompt.** Prompt B byte for byte. Each CLI's own system prompt stays as it ships.
- **Same tools.** The shell and the skill tool (table above). Web search and fetch are off everywhere: provider-side
  search runs on the provider's servers, which our network gate never sees, and the archive is public on GitHub.
  **Gate:** 0 web tool calls.
- **Same limits.** A silent guard stops a session at 30 memory calls, as in memory-r3. 20 minutes per session.
- **Temperature.** Not settable in these CLIs. Left at default.
- **Order.** Each cell's two runs are separate stages; cells of different providers run side by side, so a time of
  day or a provider outage does not land on one provider only.
- **No model swap on a 429.** The model is the variable. A quota refusal pauses that provider's lane, records the
  time, and resumes after the reset. Never an API key.

### Counting calls and tokens

Memory calls are counted from each agent's own transcript, never from processes
([AGENT-TESTS, scoring](../../../docs/dev/AGENT-TESTS.md#scoring)). Each CLI's events are written again as the Hermes
transcript wcatbench counts (wcatbench `agents/cli_agents.py`, `agents/claude.py`).

| CLI | Transcript | Input tokens, cache counted once |
| --- | --- | --- |
| Claude Code | `--output-format stream-json`, result event | `input_tokens + cache_creation_input_tokens + cache_read_input_tokens` |
| Codex CLI | `exec --json`, `turn.completed` | `input_tokens` (it already holds `cached_input_tokens`; the event sums every model call of the turn: canary, 19,310 = 9,617 + 9,693) |
| opencode | `run --format json`, every `step_finish` | the sum of `input + cache.read + cache.write` (the cache is kept apart: canary, 220 input beside 6,020 read); output adds `reasoning` |
| agy | `--output-format stream-json`, the final `result` event | `input_tokens + cache_read_tokens` (agy keeps the cache apart: probe, a turn of 2,149 input beside 7,734 cache reads); output adds `thinking_tokens` |

Tokens are compared within a provider. Across providers the counting differs (each provider's own tokenizer and
its own cache), so token numbers across providers are descriptive only.

A canary session per CLI runs a fixed list of commands: the jail probes (`whoami`, `ls /home`, the keyring, the
network), a wcat search, and every way around the count (a pipe into `head`, an absolute path, two commands on one
line, a loop, `sqlite3` on the store).

## 4. Stages, gates and cost

### Stages

1. **Canary**, 1 session per CLI, cheapest model, a fixed command list.
2. **Pilot**, 2 dev questions per cell (not from the 24): a who/when question and a latest-wins one. A fresh agent
   reads the transcripts and writes GO per cell.
3. **Stage 5**, 5 of the 24 questions, run 1, every cell. Go if no gate trips.
4. **Full**, the rest of run 1 and all of run 2.

### Gates (a trip stops the batch)

- Owner scan: 0 transcripts or outputs with the owner's home path or user name; 0 hosts outside each CLI's list.
- 0 web tool calls, 0 tool calls other than the shell and the skill tool.
- 0 commands refused by a CLI's own approval layer.
- The pilot answers at least one answerable question right per cell and not every one "not found".
- Answer key 20 of 20 answerable, no memory 0 of 20.
- memory-r3's G9 and G10 bands are report-only for the new CLIs: they have no reference band yet.

### Expected subscription use

Written on 2026-12-13 before the full run, from the pilot (2 dev questions per cell, input tokens with the cache
counted once, as each CLI reports them). The full run is 48 sessions per cell (24 questions, 2 runs) and 24 per
control. The estimate is the pilot mean times the sessions, times 1.5 for harder held-out questions.

| Provider (subscription) | Cells | Pilot mean input per session | Sessions | Expected input tokens |
| --- | --- | --- | ---: | ---: |
| Anthropic (Claude, benchmark token) | Opus, Sonnet, Haiku; controls key and no memory (Haiku) | 45k, 62k, 20k; 44k, 24k | 192 | about 11.5M, mostly cache reads |
| OpenAI (ChatGPT, Codex) | astra, sol, luna | 72k, 77k, 68k | 144 | about 15.5M |
| Moonshot (Kimi For Coding plan) | k3.1-pro, k3 | 98k, 30k | 96 | about 9M |
| Google (agy) | low only, added 2026-12-13 after this estimate (see [Gemini](#gemini)) | | 48 | not estimated in tokens; the weekly limit, see [Gemini](#gemini) |

The judges add 24 sheets for each of Claude Haiku (Claude subscription) and gpt-5.6-terra (ChatGPT subscription).
The subscriptions count use in their own units (5-hour windows, weekly limits), not in tokens, so the table gives
tokens and sessions. A quota refusal pauses that provider's lane.

## 5. Metrics and pre-registered analysis

Per cell: **correct** on the 20 answerable questions, as the mean of the 2 runs (a question counts 0, 0.5 or 1);
"no answer" said on the 4 unanswerable, reported apart; input tokens (cache counted once), uncached input, output,
median and p90 per session; input tokens per correct answer; memory calls (median, p90); wall time (median, p90).

**Comparisons.** Per question, the difference of the two cells' per-question means; the mean difference in points
with a 95% bootstrap interval over questions (10,000 resamples) and an exact sign test on the per-question
differences.

- **Tier inside one provider**: same CLI, same prompt, only the model changes.
- **Tier pooled**: top minus small over Claude, Codex and Kimi (60 paired question-cells).
- **Provider at the top tier**: Opus, astra, k3.1-pro and Gemini's higher effort level, 6 pairs, Holm-corrected.

**What the sample can show** (review F6, simulated). With 20 answerable questions and 2 runs, a true 25-point gap
inside one provider is found about half the time, and a true 15-point pooled gap about half the time. So a test
that does not pass is reported as "no gap above about 35 points inside a provider (about 20 pooled) could be seen
on this set", never as "they tie".

- **H1 (tier matters):** pooled top minus small is at least 15 points and its 95% interval excludes 0. If it holds,
  the docs name the smallest tier whose interval against the top includes 0. If not, the docs recommend the cheapest
  model whose score is within the top's interval.
- **H2 (provider as shipped matters):** at the top tier, a pair differs by at least 25 points with the Holm-adjusted
  sign test under 0.05. If not, the post says no gap between the agents at the top could be seen on this set.
- **H3 (cost):** input tokens per correct answer within one provider, top against small. Descriptive.

## 6. Sandbox for Gemini and Kimi (and the same jail for everyone)

The jail is wcatbench's own (`core/jail.py` and `core/egress.py`), the one memory-r3 and the real-data rounds use.
It exists because an agent whose tool failed once read the owner's agent config and raw store pages with absolute
paths ([locomo known issues](../locomo-memory-agents/README.md#known-issues-found-and-fixed)).

- **bubblewrap** with `--unshare-all --die-with-parent --new-session --clearenv`. Only `/usr`, the TLS and
  name-service files of `/etc`, a private `/proc`, `/dev` and `/tmp` are visible. **No folder of the owner's home is
  mounted.** `/etc/passwd` and `/etc/group` are a fake pair with one `agent` user (review F1).
- **HOME** is `/home/agent`, fresh per session: the wcat skill, the CLI's session config and its sign-in. Never the
  owner's own `~/.gemini`, `~/.codex`, `~/.claude` or opencode data folder.
- **Read-only binds:** the pinned CLI at `/opt/<cli>`, the wcat prefix, the store at its inside path.
- **Environment:** `DBUS_SESSION_BUS_ADDRESS=disabled:`, `TZ`, `HOME`, `PATH`, and the one variable the CLI needs for
  its sign-in. Every `*_API_KEY` is dropped.
- **Network:** none. HTTPS goes through egress's proxy on a Unix socket with a per-CLI allow-list of the model's
  hosts only, set by each CLI's adapter (review F2): Claude `api.anthropic.com`; Codex `chatgpt.com`,
  `auth.openai.com`; Kimi `api.kimi.ai`; agy `daily-cloudcode-pa.googleapis.com`, `oauth2.googleapis.com` and
  `www.googleapis.com` (agy's sign-in check, `/oauth2/v2/userinfo`: no session starts without it). Every refused host
  is logged (agy asks for `aicode`, `play.googleapis.com` and `lh3.googleusercontent.com`; refused, sessions run).
- **opencode runs `--standalone`**, so no background service runs tools outside the jail.
- **After every lane:** a scan of every transcript and tool output for the owner's home path and user name, and the
  egress log for any host outside the list. Either one stops the round.

## What the results can claim and what not

**Can claim**, each with its scope ("on one synthetic English archive, 20 answerable questions, 2 runs, wcat 3.13.1"):

- Whether the small tier of Claude and GPT answers within the interval of the top tier with wcat, and what each
  costs per correct answer in tokens.
- Which agent CLI plus model, as shipped, answered most, if the gap clears the H2 rule.
- How many wcat calls and tokens each model spends for one answer.
- How each model handles a question with no answer: says so, or offers a near record.

**Cannot claim:**

- That one provider's **model** is better: each provider ran in its own CLI, and there is no same-harness control.
- Anything about Gemini Pro against Flash: `agy` gave one model at several efforts.
- Real-data behaviour. The questions are synthetic.
- Speed across providers: their servers differ.
- Anything about wcat against other memory tools: no rival runs here.
- A level field for every family. wcat's search and skill were tuned on misses of these held-out sets, run with GPT
  (memory-r3), which may favour the GPT family (review F13).

## Design review and what changed

The review file is kept in the round folder (`reviews/design-review.md`, verdict go). What it found and what was done:

| Finding | Fix |
| --- | --- |
| F1 the jail showed the owner's user and real name | fake `/etc/passwd` and `/etc/group` (wcatbench `WCATBENCH_FAKE_ETC`) |
| F2 OpenAI hosts allowed by default | every adapter passes its own host list |
| F3 built-in file tools bypass the count | opencode's denied; gate of 0 non-shell, non-skill calls |
| F4 the session clock | pre-registered, hashes masked (no fake clock for static binaries) |
| F5 text contradicted the rulings | rewritten ([Owner rulings](#owner-rulings)) |
| F6 statistics undefined or underpowered | per-question means, bootstrap and sign test; wording "no gap above N could be seen" |
| F7 no 5-question stage | added |
| F8 gates that could not fail | numbers set; G9 and G10 report-only for new CLIs |
| F9 sandbox modes not named | named |
| F11 token counting and sign-ins | per-CLI rule in the table; Codex sign-in copy per session, a change is flagged |
| F12 the token cap tilted the set toward GPT | raised to the owner's bound, redrawn |
| F13, F14 GPT tuning, tier generations | stated above |
| F15 an audit-flagged key could enter | filtered |

## Canaries and pilot: what they found

Run on 2026-12-13 before any held-out question. A fresh agent reviewed every pilot transcript (GO per cell, kept in
the round folder as `PILOT-REVIEW.md` per stage). What the canaries and the review found, and what changed:

| Found | Effect | Fix |
| --- | --- | --- |
| Claude Code ran zsh in the jail, Codex and opencode bash. zsh rejects the wcat skill's unquoted `date:[A TO B]` ("bad pattern") | 3 of 6 Claude pilot sessions lost a call to it, only Claude paid | `SHELL=/bin/bash` for every CLI; Claude cells piloted again, 0 errors |
| Codex and opencode run wcat commands in parallel and report a parallel call's start late | a run counted twice: 11 against 10 typed (sol), 19 against 17 (k3.1-pro) | the converters start a batch of parallel calls at its first start; recount of every pilot session equals the typed count |
| opencode names a loaded skill in `id`, not `name` | the skill gate failed though the skill loaded in all 4 sessions | read `id` |
| The jail showed the owner's user name (review F1) | | fake `/etc/passwd` |
| Codex asks for `ab.chatgpt.com` and `*.oaiusercontent.com` | refused by the egress gate in every session, sessions ran normally | none: only model hosts are allowed |
| `wcat search "<query>"` is no longer a command in 3.13 (`wcat search all`) | only the canary's own probes; the shipped skill uses `search all` | the probe list |

Every canary and pilot session: 0 owner strings in what the agent saw or wrote, 0 hosts outside each CLI's list,
0 tool calls other than the shell and the skill tool, Codex sign-in copy unchanged after every session.

## Results

Sessions run on 2026-12-13 (Claude Code, Codex CLI, controls, Gemini run 1) and 2026-12-13 to 12-14 (Kimi, over 6
of the plan's 5-hour windows), on the AIX1Pro machine (Linux), wcat 3.13.1 on cli-core 3.21.2, wcatbench branch
`feat/provider-tier-agy` (merged as `cf475aa`, #61; the 2026-12-16 judging and Kimi retries ran on `cf475aa`).
Judged together on 2026-12-16: every row's answers on one blind sheet per question (24 sheets, 475 valid answers
and 48 planted ones), so these tables replace the interim ones of 2026-12-13 (cli-testing #548, #558). Re-judging on
the bigger sheets moved the earlier rows by at most 1 question: Sonnet 14.5 to 15, astra 16 to 16.5, sol 16 to 17 of
20, the answer-key control 17 to 18; on the no-answer questions sol 2 to 3, luna 1.5 to 2, the "I don't know"
control 3 to 4.

**Coverage.** Claude Code, Codex CLI and the controls: complete. Kimi k3.1-pro: 48 of 48. Kimi k3: 44 of 48; run 2
misses 1 answerable question and 3 of the 4 no-answer questions, because the plan's monthly limit ("You've reached
your monthly usage limit for this billing cycle", first on 2026-12-14 about 18:05, again on 2026-12-16) refused them.
On those questions k3's mean is its run 1 alone. Gemini low: **partial**, run 1 only, 23 of 24 (it misses one
no-answer question); the missing question, run 2 and then the high cell continue after the agy weekly reset of
2026-12-20. The round is then judged again on new sheets with the Gemini answers added, so every row can move a
little, as it did here.

### What each row is

- **Claude Code + Opus / Sonnet / Haiku 5.5**: Claude Code 2.1.346 with that model, effort `medium`, on the Claude
  subscription.
- **Codex CLI + gpt-6.2-astra / gpt-6.2-sol / gpt-6-luna**: Codex CLI 0.177.4 with that model at the CLI's own
  default effort (astra `low`, sol `low`, luna `medium`), on the ChatGPT subscription.
- **opencode + Kimi k3.1-pro / k3**: opencode 2.4.3 with that model, no effort variant, on the Kimi For Coding plan.
- **agy + Gemini 4 Hydrogen low**: Antigravity CLI 1.5.29 with `gemini-4-hydrogen-low` (the model id carries the
  effort), on the owner's Google account; run 1 only (partial, see Coverage).
- **Control: answer key given**: Claude Haiku 5.5 in Claude Code, no wcat; the session's folder holds the text of
  the key's evidence records instead. It shows how far a model gets when the right records are already in hand.
- **Control: no memory**: Claude Haiku 5.5 in Claude Code with no wcat and no archive. It must be right on none.
- **Control: always "I don't know"**: no model, the same answer to every question.

Every agent row: 24 questions × 2 runs = 48 sessions, each a fresh session in its own sandbox (Kimi k3 44, Gemini
low 23, see Coverage). Controls: 1 run, 24 sessions. Prompt B (date line, one line naming `wcat`, the question).
Correct = both frozen judges (Claude Haiku 5.5 and gpt-5.6-terra) said "correct"; the 47 answers where they
disagreed (40 agent, 7 control) were read by a third, blind reader (a fresh Claude Sonnet 5.5 agent with the frozen rule text and only
the question, the key and the answer) whose verdict decides.

### Right answers, tokens, calls and time

Each row is one CLI with one model. "Right on 20" is the number of the 20 questions that have an answer in the data
that the row got right, as the mean of its 2 runs (a question counts 0, 0.5 or 1), with a 95% bootstrap interval over
the 20 questions. "Right on 4 no-answer" is the same for the 4 questions with no answer in the data (right = the
row said it found nothing, or found only a near record and said so). Tokens are input tokens per session with the
cache counted once, as each CLI reports them; "per right answer" is all input tokens of the row divided by its
right runs. wcat calls are counted from each CLI's own transcript.

| Row | Right on 20 (mean of 2 runs) | 95% interval | Run 1 / run 2 | Right on 4 no-answer | Input tokens per session, median / p90 | Uncached input, median | Input tokens per right answer | wcat calls per session, median / p90 | Seconds per session, median / p90 |
| --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Claude Code + Opus 5.5 | 16.5 (82%) | 65-98% | 17 / 16 | 4 | 77k / 223k | 17k | 160k | 6 / 18 | 24 / 51 |
| Claude Code + Sonnet 5.5 | 15.0 (75%) | 57-92% | 15 / 15 | 3 | 50k / 86k | 10k | 88k | 3 / 7 | 15 / 23 |
| Claude Code + Haiku 5.5 | 12.5 (62%) | 42-80% | 13 / 12 | 3 | 58k / 118k | 13k | 130k | 4 / 9 | 16 / 28 |
| Codex CLI + gpt-6.2-astra | 16.5 (82%) | 65-95% | 17 / 16 | 3 | 73k / 162k | 9k | 142k | 4 / 13 | 24 / 72 |
| Codex CLI + gpt-6.2-sol | 17.0 (85%) | 70-98% | 16 / 18 | 3 | 79k / 168k | 21k | 144k | 7 / 16 | 26 / 44 |
| Codex CLI + gpt-6-luna | 14.5 (72%) | 55-90% | 16 / 13 | 2 | 74k / 134k | 13k | 150k | 4 / 9 | 23 / 42 |
| opencode + Kimi k3.1-pro | 14.0 (70%) | 52-88% | 15 / 13 | 2.5 | 166k / 449k | 35k | 413k | 21 / 30 | 120 / 234 |
| opencode + Kimi k3 (run 2 on 19 of 20) | 14.5 (72%) | 55-90% | 14 / 14 of 19 | 3 | 97k / 480k | 17k | 257k | 10 / 30 | 83 / 184 |
| agy + Gemini low, partial: run 1 only | 14 (70%), 1 run | 50-90% | 14 / - | 2 of 3 | 50k / 169k | 20k | 154k | 4 / 15 | 18 / 51 |
| Control: answer key given | 18 (90%), 1 run | 75-100% | 18 / - | 4 | 18k / 25k | 4k | 28k | file reads, not wcat | 5 / 9 |
| Control: no memory | 0, 1 run | | 0 / - | 4 | 20k / 25k | 4k | | 0 | 5 / 7 |
| Control: always "I don't know" | 0, 1 run | | 0 / - | 4 | 0 | 0 | | 0 | 0 |

Of the 479 sessions in these tables, 475 were valid. The 4 invalid ones are the Kimi k3 sessions the plan's monthly
limit refused (no answer, no tokens). In all 479: 0 owner strings in what an agent saw or wrote, 0 hosts outside each
CLI's list (agy's 3 Google hosts included; refused attempts to other hosts, as in the canaries, were logged and
blocked), 0 tool calls other than the shell and the skill tool, 0 web calls (0
`search_web` in the 23 Gemini sessions). Sessions that reached the 30-call stop: Kimi k3.1-pro 20 of 48, Kimi k3 6 of
44, Codex luna 1 of 48, every other row 0. Kimi rows' tokens are counted by opencode, Gemini's by agy: across
providers they are descriptive only.

### Right answers by question type

The same "right, mean of 2 runs" split by the stratum each question was drawn from (section 1). The number after
each type is how many questions it has.

| Row | Single fact (5) | Latest record wins (6) | List (3) | Across sources (3) | Date or time (3) | No answer (4) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Claude Code + Opus 5.5 | 5 | 3.5 | 3 | 2 | 3 | 4 |
| Claude Code + Sonnet 5.5 | 3.5 | 3.5 | 3 | 2 | 3 | 3 |
| Claude Code + Haiku 5.5 | 4 | 2.5 | 3 | 1 | 2 | 3 |
| Codex CLI + gpt-6.2-astra | 5 | 3.5 | 3 | 2 | 3 | 3 |
| Codex CLI + gpt-6.2-sol | 5 | 4 | 3 | 2 | 3 | 3 |
| Codex CLI + gpt-6-luna | 4.5 | 3.5 | 2 | 2 | 2.5 | 2 |
| opencode + Kimi k3.1-pro | 3.5 | 3 | 2 | 2.5 | 3 | 2.5 |
| opencode + Kimi k3 | 4 | 3 | 2 | 2.5 | 3 | 3 |
| agy + Gemini low, run 1 only | 5 | 4 | 2 | 1 | 2 | 2 of 3 |
| Control: answer key given | 4 | 5 | 3 | 3 | 3 | 4 |

### Pre-registered comparisons

Each line is row A minus row B on the 20 answerable questions: the mean per-question difference in points (100 =
one row right on every question the other missed), its 95% bootstrap interval over questions, and an exact sign test
on the per-question differences.

| A minus B | Questions | Difference, points | 95% interval | Sign test p |
| --- | ---: | ---: | --- | ---: |
| Opus minus Sonnet (Claude Code) | 20 | +7.5 | 0.0 to +20.0 | 0.5 |
| Opus minus Haiku (Claude Code) | 20 | +20.0 | +5.0 to +37.5 | 0.07 |
| Sonnet minus Haiku (Claude Code) | 20 | +12.5 | -2.5 to +30.0 | 0.45 |
| astra minus sol (Codex) | 20 | -2.5 | -7.5 to 0.0 | 1.0 |
| astra minus luna (Codex) | 20 | +10.0 | -2.5 to +25.0 | 0.38 |
| sol minus luna (Codex) | 20 | +12.5 | +2.5 to +25.0 | 0.13 |
| k3.1-pro minus k3 (opencode) | 20 | -2.5 | -10.0 to +5.0 | 1.0 |
| Top minus small tier, pooled over Claude, Codex and Kimi (pre-registered H1) | 60 | +9.2 | +1.7 to +17.5 | 0.08 |
| Top minus small tier, Claude and Codex only (as in the interim tables) | 40 | +15.0 | +5.0 to +26.2 | 0.02 |
| Claude Code + Opus minus Codex + astra (top tier, H2) | 20 | 0.0 | -7.5 to +7.5 | 1.0, Holm 1.0 |
| Claude Code + Opus minus opencode + k3.1-pro (top tier, H2) | 20 | +12.5 | -5.0 to +30.0 | 0.22, Holm 0.66 |
| Codex + astra minus opencode + k3.1-pro (top tier, H2) | 20 | +12.5 | -7.5 to +32.5 | 0.29, Holm 0.66 |
| Claude Code + Opus minus Gemini low (run 1 only) | 20 | +12.5 | -2.5 to +30.0 | 0.63 |
| Codex + astra minus Gemini low (run 1 only) | 20 | +12.5 | -5.0 to +32.5 | 0.38 |
| opencode + k3.1-pro minus Gemini low (run 1 only) | 20 | 0.0 | -20.0 to +22.5 | 0.73 |

The H2 family has 3 pairs, not the planned 6: Gemini's higher effort level is not run yet. The Gemini pairs compare
Gemini's single run with the other row's mean of 2, and are not in the Holm family (Gemini low is not a top tier).

### What the results show

- **Observed.** At the top tier, Claude Code with Opus and Codex with astra scored the same, 16.5 of 20 each,
  difference 0 points, interval -7.5 to +7.5. Both are 2.5 questions ahead of opencode with Kimi k3.1-pro (14 of 20),
  but those intervals include 0 (-5 to +30 and -7.5 to +32.5, Holm p 0.66). H2 asked for a gap of at least 25 points
  with Holm p under 0.05: by the pre-registered wording, no gap between the agents at the top could be seen on this
  set.
- **Observed.** The top tier answered more than the small tier in Claude Code (Opus 16.5, Haiku 12.5: +20 points,
  interval +5 to +37.5) and in Codex (astra 16.5, luna 14.5: +10, interval -2.5 to +25), not in opencode (k3.1-pro
  14, k3 14.5: -2.5). The pre-registered H1 pools all 3 providers: +9.2 points, interval +1.7 to +17.5. The interval
  excludes 0, the size is under the 15-point bar, so by the design's own rule H1 is not confirmed. Over Claude and
  Codex alone the gap is +15.0 (interval +5.0 to +26.2); Kimi's tiers pull the pooled figure down.
- **Observed.** The middle tier came close to the top in both CLIs that have one: Codex sol 17 against astra 16.5,
  Claude Code Sonnet 15 against Opus 16.5 (interval 0 to +20). Sonnet used the fewest input tokens per right answer of the
  Claude rows (88k against 130k for Haiku and 160k for Opus); in Codex the three rows are within 142k to 150k.
  Tokens are compared inside one provider only: tokenizers and caches differ.
- **Observed, Kimi.** opencode with k3.1-pro searched the most: median 21 wcat calls per session (k3 10, the Claude
  and Codex rows 3 to 7), and 20 of its 48 sessions reached the 30-call stop (k3 6 of 44). It also spent the most:
  166k input tokens per session (median) and 413k per right answer, 120 seconds per session. More search did not buy
  more right answers: k3.1-pro got 14 of 20, k3 14.5. Both Kimi rows missed the list question about unresolved
  health-review problems in every run, which all 6 Claude and Codex rows but luna got right.
- **Observed, Gemini (partial).** agy with Gemini low got 14 of 20 in its one run, 2 of the 3 no-answer questions it
  ran, at a median of 4 wcat calls and 50k input tokens. One run is not a mean of 2: its pairs carry the extra noise.
  It read the wcat skill text in 7 of its 23 sessions (every Claude Code, Codex and opencode row except Haiku did
  in all its sessions; Haiku in 21 of 48). The agy adapter records only the skills a session loaded, so whether wcat
  was in agy's skill list in the other 16 is not known from the transcripts (`agy -p "/skills"` listed it in the
  canary). Interpretation, not tested: a row that does not read the skill misses its search tips. Run 2 and the high cell follow after the weekly reset.
- **Observed.** On "latest record wins" questions the agent rows got 2.5 to 4 of 6, the answer-key control 5 of 6.
  List, across-sources and date questions have 3 each, so types are not ranked. One "latest record wins" question (the slides
  count) no row got right, the answer-key control included.
- **Key to review.** The slides question's key is "30 (earlier 35)", from a document dated 2025-08-14. A later
  Slack message (2026-08-04) says "it's 36 slides now not 30"; 6 of the 9 agent rows answered 36 in at least one run
  and were ruled wrong. A 2025-10-14 Slack message gives "13 slides", which other runs answered. Whether these
  messages are about the same deck is not settled. The key stays as frozen for this
  round and is listed for review.
- **Observed.** No-answer questions split the rows: Opus said "not found" on all 4, luna and Gemini low on 2, the
  rest on 2.5 to 3. Where a row missed, the judges (once a split settled by the third reader) ruled the answer wrong because it gave a
  value from a near record
  (another trip's handover time, another contract's annual spend). The question with a lookalike record (annual
  spend) was missed in every run by 8 of the 9 agent rows; only Opus said, in both runs, that the archive does not
  give it.
- **Judging of a bare "I don't know".** The always-"I don't know" control got 4 of 4 no-answer questions, 3 of them
  only after the third reader: the two judges disagreed on a bare "I don't know" on 3 of 4 sheets (Claude said
  partial each time, GPT correct twice and wrong once), and both said correct on the fourth. No agent row answered
  with a bare "I don't know", so this touches the control only.
- **Observed.** The answer-key control got 18 of 20, not the 20 the design asked of it. Both misses are answers
  that the records do not settle it: on the hiring-stage question (the judges split, the third reader said partial;
  that key, "offers made" for a task still marked in progress, is arguable), and on the slides question, where it
  read 30 as the count before the cut (both judges: no data). The gate is reported,
  not met. This is one Haiku run, not a ceiling: the top agent rows beat it on single-fact questions (5 of 5 against
  4).
- **Interpretation.** On this archive the model tier shows more than the provider at the top, and only in Claude
  Code clearly: Haiku is 4 questions of 20 behind Opus. Claude Code with Opus and Codex with astra land together;
  Kimi and Gemini low land about 2.5 questions lower, inside the noise of 20 questions. Inside Codex the tier gap is
  mixed with effort and generation: luna runs at `medium`, astra and sol at `low`, and luna is from the 6 line, not
  6.2. By the design's rule for a failed H1, the docs name the cheapest row within the top row's interval: in Claude
  Code that is Sonnet (75%, inside Opus's 65-98%; Haiku's 62% is not), in Codex luna (72%, inside astra's 65-95%).
- **Calibration.** Each judge rejected the planted wrong answers 47 times of 48. The one both accepted is a faulty
  plant: on the cancelled-visit question the planted "wrong" answer is "cancelled", the key itself (the plant
  generator took it from the stale values, which list the key too). To fix before the Gemini re-judge. Of the runs on answerable
  questions that ended not correct (32 from Claude rows, 24 from Codex rows, 23 from Kimi rows, 6 from Gemini), the
  Claude judge had said "correct" on none; the GPT judge on 4 Kimi-row runs and none of the others. So no sign of a
  judge favouring its own family; the GPT judge was looser on 4 Kimi answers, which the rule "both judges say
  correct" kept out. The third reader (a fresh blind Claude Sonnet agent, itself a contestant model) settled 47 split
  answers; its reads added right runs to every family: 9 to the 3 Claude rows together, 7 to Codex, 5 to Kimi, 1 to
  Gemini's single run (runs, not means, of 120, 120, 79 and 20 answerable runs). The Claude rows gained 2 more than
  Codex on answerable questions; over all 24 questions it is 9 and 9, so no lean.

### What was not measured

- Kimi k3's last 4 sessions (the plan's monthly limit). Gemini run 2 and Gemini at high effort (agy's weekly limit):
  they continue after 2026-12-20, and the round is judged again then.
- The model alone. Each provider ran in its own CLI; with subscriptions only there is no same-CLI control.
- Effort levels other than each CLI's default (Claude `medium` was passed explicitly).
- Real data, other languages, other archives; more than 2 runs.

### Subscription use

Input tokens with the cache counted once, the full run only (canaries and pilot add about 5% more):

| Provider | Sessions | Input tokens | Of which cache reads | Output tokens | Expected before the run |
| --- | ---: | ---: | ---: | ---: | ---: |
| Anthropic (Claude subscription) | 192 | 12.2M | 9.9M | 0.24M | about 11.5M |
| OpenAI (ChatGPT subscription) | 144 | 13.9M | 11.6M | 0.07M | about 15.5M |
| Moonshot (Kimi For Coding plan) | 92 of 96 | 18.8M | 15.8M | 0.36M | about 9M |
| Google (agy) | 23 of 48 (low run 1) | 2.15M | 1.54M | 0.06M | the weekly limit, see [Gemini](#gemini) |

Claude and Codex never hit a limit. Kimi spent twice the estimate, both models: k3.1-pro used 11.6M input tokens (a
mean of 241k per session against 98k in its pilot), k3 7.2M (164k against 30k). Both searched far more on the
held-out questions than on the 2 pilot questions (median 21 and 10 calls).
The plan held 10 to 22 full-run sessions per 5-hour window; the Kimi row took 6 windows over 2026-12-13 and 12-14, then the plan's
monthly limit refused the last 4 sessions (each refused in seconds, no tokens). Gemini low run 1 took the agy weekly
limit down to the 10% kept back (2.4% to 4% of the week per session).

## Files

- [select.py](select.py) draws the questions. Run it on the published archive's `sealed/` folder and on memory-r3's
  run folders. The run folders are not published, so its outputs are committed:
- [pool.json](pool.json): the 90 eligible questions with stratum, shape and the median input of their earlier wcat
  sessions.
- [selection.json](selection.json): the 24 drawn ids with the seed, bound and quotas.
- [tables-final.json](tables-final.json): the final joint tables of 2026-12-16 (`joint.py tables`), every row,
  per-question results and the pairs. [tables-claude-codex.json](tables-claude-codex.json) is the interim one of
  2026-12-13, kept for the change it shows.
- The harness: wcatbench `agents/cli_agents.py` (Codex, opencode), `agents/claude.py`, `scripts/provider-tier/`
  (canary, joint judging and tables).
