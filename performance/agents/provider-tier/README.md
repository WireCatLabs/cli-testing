# Provider and model tier: does the agent's model change what it finds with wcat?

**Status: run on 2026-12-13 for Claude Code and Codex CLI; the Kimi rows wait for the plan's quota window; Gemini
not run.** The design was written on 2026-12-11, reviewed by an agent that did not write it ([review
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
| Antigravity CLI (`agy`) | 1.5.29 | a file sign-in made once for the round by the owner | `gemini-4-hydrogen` at its default effort and one other level | see [Gemini](#gemini) |
| opencode | 2.4.3 | the Kimi plan key, in the environment only | `k3.1-pro`, `k3` | not passed (no variant) |

**A tier is the provider's own label.** Top: Opus, astra, k3.1-pro. Middle: Sonnet, sol. Small: Haiku, luna, k3.
A "tier" mixes size with generation in places (luna is from the 6 line against 6.2; k3 is older than k3.1-pro).

**k3 in opencode.** opencode 2.4.3 does not list `k3` for the Kimi plan provider, though the public models.dev
catalog does (checked 2026-12-13). Declared in the session's opencode config it is served by the plan; without it
opencode says "Model unavailable". The `-highspeed` variants and `kimi-for-coding` are left out.

### Gemini

`agy` lists one model for this account, `gemini-4-hydrogen`, at several effort levels. The Gemini axis is effort, not
model size. The round runs its shipped default and one level far from it (`low` if the default is `high` or above,
else `xhigh`), pre-registered here. Gemini cells are analysed apart from the tier table.

**Not run in this round.** agy keeps its sign-in in the system keyring, and the jail hides the keyring
(`DBUS_SESSION_BUS_ADDRESS=disabled:`). With it hidden, agy reports "not signed in", and no file sign-in existed on
the machine (checked 2026-12-13). A file sign-in made once by the owner for the round folder, never the owner's own
keyring entry, would let the Gemini cells run later on the same store and questions, judged on the same sheets.

### How wcat reaches each agent

The same for all: the `wcat` CLI and its own skill, called through the agent's shell. No MCP server.

| Agent CLI | Skill install | Tools allowed |
| --- | --- | --- |
| Claude Code | `wcat skill install` into the session's config folder | `--tools Bash,Skill` |
| Codex CLI | `~/.agents/skills/wcat` | shell (code mode), web search off (`web_search="disabled"`) |
| agy | to be confirmed by its canary | shell; web tools off |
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
| agy | to be confirmed by its canary | |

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
| Google (agy) | not run, see [Gemini](#gemini) | | 0 | 0 |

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
  `auth.openai.com`; Kimi `api.kimi.ai`; agy from its canary. Every refused host is logged.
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

Run on 2026-12-13, 15:50 to 17:20 Europe/Madrid, on the AIX1Pro machine (Linux), wcat 3.13.1 on cli-core 3.21.2.
**Interim: the Kimi rows are not in these tables yet.** The Kimi plan's 5-hour usage limit closed at 16:53 after 22
of the 96 Kimi sessions (see [Subscription use](#subscription-use)). The design puts every row's answers on one
blind sheet per question, so these tables judge the 6 Claude and Codex rows and the 3 controls on such sheets now,
and the whole round is judged again on new sheets, Kimi included, once Kimi finishes. The Claude and Codex numbers
below can move by that re-judging; the final tables replace these.

### What each row is

- **Claude Code + Opus / Sonnet / Haiku 5.5**: Claude Code 2.1.346 with that model, effort `medium`, on the Claude
  subscription.
- **Codex CLI + gpt-6.2-astra / gpt-6.2-sol / gpt-6-luna**: Codex CLI 0.177.4 with that model at the CLI's own
  default effort (astra `low`, sol `low`, luna `medium`), on the ChatGPT subscription.
- **Control: answer key given**: Claude Haiku 5.5 in Claude Code, no wcat; the session's folder holds the text of
  the key's evidence records instead. It shows how far a model gets when the right records are already in hand.
- **Control: no memory**: Claude Haiku 5.5 in Claude Code with no wcat and no archive. It must be right on none.
- **Control: always "I don't know"**: no model, the same answer to every question.

Every agent row: 24 questions × 2 runs = 48 sessions, each a fresh session in its own sandbox. Controls: 1 run, 24
sessions. Prompt B (date line, one line naming `wcat`, the question). Correct = both frozen judges (Claude Haiku 5.5
and gpt-5.6-terra) said "correct"; the 38 answers where they disagreed were read by a third, blind reader (Claude
Sonnet 5.5) whose verdict decides.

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
| Claude Code + Sonnet 5.5 | 14.5 (72%) | 52-90% | 15 / 14 | 3 | 50k / 86k | 10k | 91k | 3 / 7 | 15 / 23 |
| Claude Code + Haiku 5.5 | 12.5 (62%) | 42-80% | 13 / 12 | 3 | 58k / 118k | 13k | 130k | 4 / 9 | 16 / 28 |
| Codex CLI + gpt-6.2-astra | 16.0 (80%) | 62-95% | 17 / 15 | 3 | 73k / 162k | 9k | 147k | 4 / 13 | 24 / 72 |
| Codex CLI + gpt-6.2-sol | 16.0 (80%) | 62-95% | 15 / 17 | 2 | 79k / 168k | 21k | 153k | 7 / 16 | 26 / 44 |
| Codex CLI + gpt-6-luna | 14.5 (72%) | 55-90% | 16 / 13 | 1.5 | 74k / 134k | 13k | 150k | 4 / 9 | 23 / 42 |
| Control: answer key given | 17 (85%), 1 run | 70-100% | 17 / - | 4 | 18k / 25k | 4k | 30k | file reads, not wcat | 5 / 9 |
| Control: no memory | 0, 1 run | | 0 / - | 4 | 20k / 25k | 4k | | 0 | 5 / 7 |
| Control: always "I don't know" | 0, 1 run | | 0 / - | 3 | 0 | 0 | | 0 | 0 |

All 360 sessions in these tables (6 agent rows × 48, 3 controls × 24) were valid: 0 errors, 0 owner strings in what an agent saw or wrote, 0 hosts
outside each CLI's list, 0 tool calls other than the shell and the skill tool, 0 web calls. One Codex luna session
reached the 30-call stop.

### Right answers by question type

The same "right, mean of 2 runs" split by the stratum each question was drawn from (section 1). The number after
each type is how many questions it has.

| Row | Single fact (5) | Latest record wins (6) | List (3) | Across sources (3) | Date or time (3) | No answer (4) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Claude Code + Opus 5.5 | 5 | 3.5 | 3 | 2 | 3 | 4 |
| Claude Code + Sonnet 5.5 | 3.5 | 3.5 | 2.5 | 2 | 3 | 3 |
| Claude Code + Haiku 5.5 | 4 | 2.5 | 3 | 1 | 2 | 3 |
| Codex CLI + gpt-6.2-astra | 5 | 3.5 | 2.5 | 2 | 3 | 3 |
| Codex CLI + gpt-6.2-sol | 5 | 4 | 2 | 2 | 3 | 2 |
| Codex CLI + gpt-6-luna | 4.5 | 3.5 | 2 | 2 | 2.5 | 1.5 |
| Control: answer key given | 4 | 5 | 2 | 3 | 3 | 4 |

### Pre-registered comparisons

Each line is row A minus row B on the 20 answerable questions: the mean per-question difference in points (100 =
one row right on every question the other missed), its 95% bootstrap interval over questions, and an exact sign test
on the per-question differences.

| A minus B | Questions | Difference, points | 95% interval | Sign test p |
| --- | ---: | ---: | --- | ---: |
| Opus minus Sonnet (Claude Code) | 20 | +10.0 | 0.0 to +22.5 | 0.25 |
| Opus minus Haiku (Claude Code) | 20 | +20.0 | +5.0 to +37.5 | 0.07 |
| Sonnet minus Haiku (Claude Code) | 20 | +10.0 | -7.5 to +27.5 | 0.73 |
| astra minus sol (Codex) | 20 | 0.0 | -7.5 to +7.5 | 1.0 |
| astra minus luna (Codex) | 20 | +7.5 | -2.5 to +17.5 | 0.38 |
| sol minus luna (Codex) | 20 | +7.5 | 0.0 to +15.0 | 0.25 |
| Claude Code + Opus minus Codex + astra (top tier, provider) | 20 | +2.5 | -5.0 to +10.0 | 1.0 |
| Top minus small tier, pooled over Claude and Codex (Opus-Haiku, astra-luna) | 40 | +13.8 | +3.8 to +23.8 | 0.02 |

### What the results show

- **Observed.** The top tier of each provider answered more than its small tier: Opus 16.5 against Haiku 12.5,
  astra 16 against luna 14.5 of 20. Pooled over the two providers the top tier is 13.8 points ahead and the interval
  (+3.8 to +23.8) excludes 0. The pre-registered H1 asked for at least 15 points with the interval above 0: the
  interval holds, the size falls just under the bar, so by the design's own rule H1 is not confirmed.
- **Observed.** At the top tier, Claude Code with Opus and Codex with astra answered the same within 1 question
  (16.5 and 16 of 20, difference +2.5 points, interval -5 to +10). H2 asked for a gap of at least 25 points: by the
  pre-registered wording, no gap between the agents at the top could be seen on this set.
- **Observed.** Inside Codex the middle tier sol matched the top tier astra (16 and 16). Inside Claude Code Sonnet
  sat between Opus and Haiku and used the fewest input tokens per right answer of the Claude rows (91k against 130k
  for Haiku and 160k for Opus). Tokens are compared inside one provider only: tokenizers and caches differ.
- **Observed.** On "latest record wins" questions the agent rows got 2.5 to 4 of 6, the answer-key control 5 of 6.
  For most rows it is the weakest type by share, but not for all (Haiku got 1 of 3 on across-source questions), and
  the other types have 3 questions each, so types are not ranked. Only on the calibration-date question did most
  misses give the earlier value; on the others misses said "not found" or gave another figure.
- **Key to review.** The slides question's key is "30 (earlier 35)", from a document dated 2025-08-14. A later
  Slack message (2026-08-04) says "it's 36 slides now not 30"; 4 of the 6 agent rows answered 36 in at least one run
  and were ruled wrong. Whether that message is about the same deck is not settled. The key stays as frozen for this
  round and is listed for review.
- **Observed.** No-answer questions split the rows: Opus said "not found" on all 4, gpt-6-luna on 1.5, sol on 2.
  Where a row missed, both judges ruled the answer wrong because it gave a value from a near record (another trip's
  handover time, another contract's annual spend). One question with a lookalike record was missed by 5 of the 6
  agent rows; only Opus said the archive does not give it.
- **Judging of a bare "I don't know".** The always-"I don't know" control got 3 of 4 no-answer questions only after
  the third reader: the two judges disagreed on a bare "I don't know" on 3 of 4 sheets (one said correct, the other
  partial or wrong), and both said partial on the fourth. No agent row answered with a bare "I don't know", so this
  touches the control only.
- **Observed.** The answer-key control got 17 of 20, not the 20 the design asked of it. Its misses: twice Haiku said
  the file did not settle the question (judged "no data"), once it listed the items without saying which were still
  open (partial). The gate is reported, not met. Interpretation: some of the 20 questions are hard to answer right
  even with the evidence in hand, and one key ("offers made" for a hiring task still marked in progress) is
  arguable. This is one Haiku run, not a ceiling: the top agent rows beat it on single-fact questions (5 of 5
  against 4).
- **Interpretation.** On this archive the model tier shows more than the provider at the top: Haiku is 4 questions
  of 20 behind Opus (interval above 0), luna 1.5 behind astra (interval includes 0), while Claude Code with Opus and
  Codex with astra land together. The pooled tier gap covers 2 of the 3 planned providers (40 question-pairs, not
  60). Inside Codex the tier gap is mixed with effort and generation: luna runs at `medium`, astra and sol at `low`,
  and luna is from the 6 line, not 6.2. Codex's middle model is as good as its top one here; Sonnet is the cheapest
  Claude row per right answer.
- **Calibration.** Each judge rejected the planted wrong answers 47 (Claude Haiku) and 46 (GPT) times of 48. Of the
  runs on answerable questions that ended not correct (33 from Claude rows, 27 from Codex rows), the GPT judge had
  said "correct" on 2 Claude-row runs and 0 Codex-row runs, the Claude judge on 0 and 0: no sign of a judge favouring
  its own family. The third reader (Claude Sonnet, itself a contestant model) settled 38 split answers; its reads
  added 4.5 right answers to the 3 Claude rows together and 4.5 to the 3 Codex rows together (mean of 2 runs, of 60
  answerable question-rows each), so it did not favour
  its own family either.

### What was not measured

- Kimi (k3.1-pro, k3): partly run, waiting for the plan's quota window. Gemini (agy): not run (no file sign-in).
- The model alone. Each provider ran in its own CLI; with subscriptions only there is no same-CLI control.
- Effort levels other than each CLI's default (Claude `medium` was passed explicitly).
- Real data, other languages, other archives; more than 2 runs.

### Subscription use

Input tokens with the cache counted once, the full run only (canaries and pilot add about 5% more):

| Provider | Sessions | Input tokens | Of which cache reads | Output tokens | Expected before the run |
| --- | ---: | ---: | ---: | ---: | ---: |
| Anthropic (Claude subscription) | 192 | 12.2M | 9.9M | 0.24M | about 11.5M |
| OpenAI (ChatGPT subscription) | 144 | 13.9M | 11.6M | 0.07M | about 15.5M |
| Moonshot (Kimi plan) | 22 of 96 | 2.8M | 2.3M | 0.07M | about 9M |

Claude and Codex never hit a limit. The Kimi plan's 5-hour limit closed at 16:53 after about 3.2M input tokens over
the day's 30 Kimi sessions; 74 refused sessions (each refused in seconds, no tokens) were set aside to run again
after the reset. The estimate gave tokens, not the plan's windows: on this plan one window held about a third of the
Kimi row.

## Files

- [select.py](select.py) draws the questions. Run it on the published archive's `sealed/` folder and on memory-r3's
  run folders. The run folders are not published, so its outputs are committed:
- [pool.json](pool.json): the 90 eligible questions with stratum, shape and the median input of their earlier wcat
  sessions.
- [selection.json](selection.json): the 24 drawn ids with the seed, bound and quotas.
- The harness: wcatbench `agents/cli_agents.py` (Codex, opencode), `agents/claude.py`, `scripts/provider-tier/`
  (canary, joint judging and tables).
