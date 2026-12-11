# Provider and model tier: does the agent's model change what it finds with wcat? (design)

**Status: design, 2026-12-11. Nothing has run.** No paid session, no sign-in and no store build was made for this
page. It goes to an independent review and to the owner before any run
([runbook, stages](../../../docs/dev/BENCHMARK-RUNBOOK.md#3-pilot-then-review-then-scale)).

## Why this is run

WireCat is used from many agents. People ask which agent and which model they need: is a small, cheap model enough
to answer from their archive with `wcat`, or does it take the top model of a provider? Every agent test so far ran
one harness at a time:

- memory-r3 ran Hermes with one GPT model ([memory-r3](../memory-r3/README.md)).
- model-choice compared Claude Haiku, Sonnet and Opus 5.5 inside Claude Code, on LifeBench and with memo, not wcat
  ([model-choice](../model-choice/README.md)).
- locomo-memory-agents swapped models inside Hermes through OpenRouter ([post 3](../locomo-memory-agents/README.md#post-3-other-models-with-wirecat)).

None of them puts the four agents people use side by side with the same wcat build, the same archive and the same
questions.

- **The question.** With the same `wcat` build, the same synthetic archive and the same questions, how much does
  the answer rate change between model tiers of one provider, and between providers as each ships its own agent
  CLI?
- **The decision it feeds.** (1) A blog post: "does the provider and the model tier make a difference?" (2) The
  docs line on the smallest model WireCat recommends for answering from memory. (3) Whether `wcat` or its skill has
  a weak spot with one family of models, to fix in the tool, not in the prompt.
- **The claim it can carry.** One synthetic English archive, 24 questions, 2 runs per cell, each agent CLI as it
  ships. A provider row is "agent CLI plus model as shipped", never "the model alone" (see
  [What the post can claim](#what-the-post-can-claim-and-what-not)).

## Data rule

The owner's real data goes only to Anthropic and OpenAI models. Kimi (Moonshot, Chinese servers) and Gemini (Google)
get synthetic or public data only. So every contestant runs on the same **synthetic** archive. A real-data arm
(Claude and GPT tiers only) is a separate decision, deferred by default
([Owner decisions](#owner-decisions-before-any-run)).

## 1. Corpus, questions, keys and judges

### Corpus

memory-r3's archive, corpus `v3-rw` at 1x: one synthetic person, 9,778 records over two years (chats, mail,
calendars, bank statements, call transcripts, documents, notes, tasks), written from scratch and published under
CC BY 4.0 ([dataset README](https://github.com/WireCatLabs/wcatbench/blob/main/docs/datasets/memory-r3.md)). It is
too big to read whole and every kind reaches wcat through its own import
([memory-r3 setup](../memory-r3/README.md#record-kinds-and-how-each-reaches-wcat)). "Now" is Monday 30 November
2026, 09:30 Europe/London, and every session runs with `TZ=Europe/London`.

Why this set and not LifeBench or LoCoMo: it is our own, it has latest-record-wins keys, unanswerable questions and
trap records, and it has per-question token use from 1,100+ earlier wcat sessions to cap cost by.

### Question selection (fixed before any run)

[select.py](select.py) draws the set. Its output is committed here: [pool.json](pool.json) (every eligible question)
and [selection.json](selection.json) (the 24 drawn). The rule:

1. **Sets.** heldout-1, heldout-2, heldout-3 and unans-1.
2. **Keys.** The reviewed keys (`keys-reviewed.json`) where a set has them. A key the post-run key review touched,
   dropped, or listed in `scoring-exclusions*.json` is out, so no question with a doubted key is used.
3. **Token cap.** The median input tokens of the question's earlier wcat sessions in memory-r3 (Hermes with
   gpt-5.6-terra) must be under 100,000. Earlier correctness is never read: selecting on it would favour the model
   that answered those sessions. **The no-answer stratum is exempt.** On a question with no answer, the earlier
   token count says how long GPT kept looking, so a cap there would keep only the questions GPT gave up on early.
   The 30-call guard bounds their cost instead.
4. **Strata and quotas.** Inside a stratum the ids are sorted, shuffled with seed 20261211, and the first n taken.

| Stratum | Key type | Eligible | Drawn |
| --- | --- | ---: | ---: |
| Single fact | `single` | 22 | 5 |
| Latest record wins (a correction, a moved or cancelled plan) | `update`, `cancel` | 15 | 6 |
| List | `aggregation` | 5 | 3 |
| Across sources | `multisource` | 9 | 3 |
| Date or time | `temporal` | 4 | 3 |
| No answer in the data | `unanswerable` | 27 | 4 |
| All | | 82 | 24 |

- Earlier wcat sessions on the 24 drawn questions: median input 43,807 tokens. The highest answerable median is
  97,414. The highest of all is 127,244, a no-answer question (`qea8a30f3`) that the exemption lets in.
- The sets give 9, 3 and 8 questions from heldout-1, -2 and -3, and 4 from unans-1.
- No stratum is "person". Who-questions sit inside the single-fact and across-sources strata, and the key types do
  not mark them.
- The key reviews already dropped 8 questions (3 from the held-out sets, 5 from unans-1 by its blind Claude audit
  and its key audit of 2026-12-08; unans-1's `keys.json` carries those drops, so it has no `keys-reviewed.json`). Of the 115 left, 24 are
  out because the review touched their key or a scoring exclusion lists them, and 9 answerable ones for the cap (5
  single, 2 across sources, 1 list, 1 latest). 82 are eligible.
- The cap removes the most expensive answerable questions, so the set is cheaper and likely easier than memory-r3's
  full set. Numbers from it are not comparable with memory-r3's 60 of 90.
- Reproduced on 2026-12-11: a second run of `select.py` on the same inputs gave byte-identical `pool.json` and
  `selection.json`.

### Prompt

memory-r3's **prompt B**, byte for byte: the date line, one line naming `wcat` as the memory tool, and the question
as the user would type it. No search procedure, no "verify", no "cite the source"
([runbook](../../../docs/dev/BENCHMARK-RUNBOOK.md#1-before-any-data)).

### Judges, frozen before data

memory-r3's judge, unchanged: the frozen value-only rule text, KEYS-LATEST (the latest record that states a current
value wins), one sheet per question with every contestant's answer, blind, random order per sheet and judge, tool
names, model names, paths and record ids masked.

- **Judge 1:** Claude Haiku 5.5 through Claude Code headless.
- **Judge 2:** GPT gpt-5.6-terra through Codex CLI 0.172.0, effort medium (the build memory-r3 judged with).
- **Third reader:** Claude Sonnet 5.5, fresh and blind, on every disagreement.
- **Calibration** before the first stage, on these 24 questions, with planted right, wrong, stale, lookalike,
  partial and padded answers. Every planted item must be judged as planted
  ([checklist 5](../../../docs/dev/BENCHMARK-CHECKLISTS.md#5-judges)).
- **Self-preference.** Each judge grades its own family here. The report gives each judge's acceptance of wrong
  answers split by contestant family (Claude, GPT, Gemini, Kimi), pre-registered now.
- **Masks.** Model and CLI tells ("As Claude…", "Gemini", Codex's patch syntax) go on the fixed tells list.
- A person labels a blind sample of about 40 answers before anything is published.

## 2. Contestants

Four agent CLIs, each with its own provider's models, the way a user runs them. Checked on this machine on
2026-12-11 without a model call (`--version`, `--help`, the model listings).

| Agent CLI | Version here | Pinned for the round | Provider and sign-in | Models (tiers) |
| --- | --- | --- | --- | --- |
| Claude Code | 2.1.345 | the binary by version folder, as wcatbench's `claude.py` | Anthropic subscription, the benchmark token wcatbench already uses | `claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5` |
| Codex CLI | 0.134.0 on PATH (old) | `@openai/codex` at the newest version on freeze day (0.177.1 on npm today), one pinned install | ChatGPT subscription, a benchmark sign-in made once | `gpt-6.2-astra` (most capable), `gpt-6.2-sol` (everyday, the default), `gpt-6-luna` (fast and affordable) |
| Antigravity CLI (`agy`) | 1.5.29 (it updates itself: 1.5.27 earlier the same day) | a copy of the binary frozen by hash at `/opt/agy`, never the PATH binary | Google account sign-in, a benchmark account or home made once | `gemini-4-hydrogen` at effort `low`, `medium`, `high`, `xhigh` (the only model `agy models` lists for this account) |
| opencode | 2.4.3 | the binary by hash (npm `opencode-ai` is on another line, 1.19.6) | Kimi For Coding subscription, provider `kimi-code-plan-global` | `k3.1-pro`, `k3` (`-highspeed` variants and `kimi-for-coding` left out unless the owner says) |

The Codex model descriptions come from Codex's own model list. The current 6.2 line has no small model, so the small
tier is `gpt-6-luna`.

**Gemini has no model tiers in `agy` on this account.** It lists one model at four effort levels. The Gemini axis is
therefore effort, not model size. Real Gemini tiers (for example `gemini-4-neon` against `gemini-4-hydrogen`) need
opencode with Google's provider and a paid key. That is an owner decision.

**A tier is the provider's own label.** Top: Opus, astra, k3.1-pro. Middle: Sonnet, sol. Small: Haiku, luna, k3.
Gemini's levels are effort levels and are analysed apart.

### How wcat reaches each agent

The same for all: the `wcat` CLI and its own skill, called through the agent's shell. No MCP server, so every
contestant has the same tool surface and none gets MCP's extra listing cost
([agent-answers](../agent-answers/README.md)).

| Agent CLI | Skill install | Where the agent reads it |
| --- | --- | --- |
| Claude Code | `wcat skill install --for claude` into the session's config folder | `$CLAUDE_CONFIG_DIR/skills/wcat` (wcatbench checked on 2.1.337 that `HOME/.claude/skills` alone is not listed) |
| Codex CLI | `wcat skill install --for agents` | `~/.agents/skills/wcat`, as wcat's help says. Checked in the pilot |
| agy | `--for agents`, and a copy in agy's own skills folder if the canary shows `~/.agents/skills` is not read | not known yet: wcat's help names Gemini CLI, not agy. The canary decides |
| opencode | `--for agents` only | opencode reads both `~/.claude/skills` and `~/.agents/skills` ([opencode docs, Skills](https://opencode.ai/docs/skills/), read 2026-12-11), so installing both would list wcat twice |

**Gate:** in each contestant's pilot transcript the wcat skill is listed or loaded. If not, the contestant does not
start ([runbook, rule 4](../../../docs/dev/BENCHMARK-RUNBOOK.md#3-pilot-then-review-then-scale)).

### One wcat build for everyone

A local build of the current search branch, per the owner's local-builds rule: `@wirecat/wirecat` on the cli-core
search branch that is newest on freeze day (today `feat/search-honest-fold`), every CLI the store uses rebuilt on the
same cli-core. The commits are written into the round config and frozen from stage 1. The store is built once from
corpus `v3-rw` with WireCat's own imports and its default embedding model, passes the store coverage and volume gates
([setup gates](../../../docs/dev/BENCHMARK-RUNBOOK.md#setup-gates-a-broken-setup-is-never-scored)), and is mounted
read-only in every session. memory-r3's 3.10.36 store is reused only if its store format matches the new build.

### Controls

| Row | What it is | Cost |
| --- | --- | --- |
| Abstain | answers "not in the records" to every question, no model | free |
| Answer key | the oracle agent prints the key; must score 24 of 24 | free |
| No memory | Claude Haiku 5.5 in Claude Code with no wcat and no archive; must score low | about $0.20 |

## 3. Fairness

- **Same environment.** One jail for every contestant, the allowed providers included (section 6): fresh HOME per
  session, the store read-only, no archive files, `TZ=Europe/London`, `DBUS_SESSION_BUS_ADDRESS=disabled:`, a
  cleared environment. The run diffs the environment, mounts and prompt per contestant before stage 1.
- **Same prompt.** Prompt B byte for byte. Each CLI's own system prompt stays as it ships and its sha256 (or the
  nearest record of it, such as Claude Code's init event) goes into the config.
- **Same tools.** The shell and the skill tool where the CLI has one. Web search and web fetch are off in every CLI,
  because provider-side search runs on the provider's servers and our network gate never sees it, and the archive
  is public on GitHub. Claude Code: `--tools Bash,Skill`. Codex: `web_search = "disabled"` in the session's
  `config.toml` ([Codex source, config](https://github.com/openai/codex/blob/main/codex-rs/config/src/config_toml.rs)).
  opencode: its web tools denied in the session's config. agy: its web tools turned off in `--settings`, keys found in
  the canary. **Gate:** 0 web tool calls in every transcript.
- **Same limits.** A silent guard stops a session at 30 memory calls, as in memory-r3. Wall time 20 minutes per
  session. No turn cap beyond what each CLI ships with, recorded.
- **Effort.** Each model at the effort its CLI ships with, which is what a user gets, and recorded per cell. Claude
  Code does not write its effort into the transcript, so the round passes `--effort` explicitly at the value the
  CLI uses by default on freeze day. Gemini is the exception: its cells are effort levels by design.
- **Temperature.** Not settable in any of the four CLIs for these models. Left at default and said so.
- **Harness limits recorded per cell:** context window (Claude 1M; astra 272K; sol 500K; luna 272K;
  `gemini-4-hydrogen` 1M; k3.1-pro and k3 1M, from each provider's model list or the public models.dev catalog),
  whether the CLI compacted the context, tool-call or turn caps, timeouts, the CLI's own retries.
- **Runs per cell: 2.** memory-r3 showed a plain rerun flips 15 to 20% of verdicts. Two runs show that spread per
  cell. A third run only if the owner adds budget.
- **No model swap on a 429.** The model is the variable here, so the usual "Codex first, Claude on a 429" fallback
  does not apply. A quota refusal pauses that cell, records the time, and resumes it after the reset.
- **Order.** Questions run in one random order per run, the same for every cell, cells interleaved, so a time of day
  or a provider outage does not land on one cell.

### Counting calls

Memory calls are counted from each agent's own transcript, never from processes
([AGENT-TESTS, scoring](../../../docs/dev/AGENT-TESTS.md#scoring)). The wcat shim times each call and enforces the
guard. Each CLI needs an adapter that turns its transcript into the shape wcatbench counts (the Hermes `state.db`
rows, as `claude.py`'s `write_state` already does for Claude Code):

| CLI | Transcript | Adapter |
| --- | --- | --- |
| Claude Code | `--output-format stream-json` | exists (wcatbench `agents/claude.py`) |
| Codex CLI | `codex exec --json` events | to write |
| opencode | `opencode run --format json` | to write |
| agy | `--output-format stream-json` | to write |

A canary session per CLI tries every way around the count (a pipe into `head`, an absolute path, two commands on one
line, a loop, `sqlite3` on the store, a launcher) and must count each as the rules say
([runbook, canary](../../../docs/dev/BENCHMARK-RUNBOOK.md#3-pilot-then-review-then-scale)).

## 4. Cost and time

### Basis

- **Claude tiers:** model-choice's measured Claude Code cost per question at list price: Haiku $0.007, Sonnet $0.095,
  Opus $0.177 ([model-choice](../model-choice/README.md)). Claude Code's own system prompt is larger than Hermes',
  so Hermes token counts would underestimate it.
- **Other providers:** memory-r3's earlier wcat sessions on the drawn questions (median 44K input, about 70% read
  from the cache, under 1.2K output) plus about 15K for the CLI's own system prompt and tools: about 60K input, 18K
  of it uncached, and 1.5K output with reasoning. Priced at list from the public models.dev catalog: gpt-6.2-astra
  $8 / $40 per million (cache read $0.40), gpt-6.2-sol $2 / $10 ($0.10), gpt-6-luna $0.10 / $0.50 ($0.01),
  gemini-4-hydrogen $1.50 / $7.50 ($0.075). Claude list prices: Opus 5.5 $4 / $20, Sonnet 5.5 $2 / $10, Haiku 5.5
  $0.10 / $0.50 up to 100K prompt tokens and five times that above.
- **Kimi:** the subscription shows no per-token price. For scale only: k3.1-pro through OpenRouter cost $3.31 for 50
  LoCoMo questions ($0.066 each) in [post 3](../locomo-memory-agents/README.md#post-3-other-models-with-wirecat).
- **No-answer questions cost more.** The exempt stratum holds the drawn question with the highest earlier median
  (127K input). Above 100K prompt tokens Haiku 5.5 costs five times as much, so the Haiku cell is a little low here.
  The totals move by cents.
- **Money is a reference.** Every core cell runs on a subscription, so the real cost is quota. The list-price figure
  says how heavy a cell is and what an API fallback would cost.

### Per cell: 24 questions × 2 runs = 48 sessions

| Cell | Per session, list | 48 sessions, list | Paid from |
| --- | ---: | ---: | --- |
| Claude Code + Opus 5.5 | $0.18 | $8.50 | Claude subscription |
| Claude Code + Sonnet 5.5 | $0.10 | $4.60 | Claude subscription |
| Claude Code + Haiku 5.5 | $0.007 | $0.35 | Claude subscription |
| Codex + gpt-6.2-astra | $0.22 | $10.60 | ChatGPT subscription |
| Codex + gpt-6.2-sol | $0.055 | $2.70 | ChatGPT subscription |
| Codex + gpt-6-luna | $0.003 | $0.15 | ChatGPT subscription |
| agy + hydrogen, each effort level | $0.04 to $0.07 | $2 to $3.40 | Google plan |
| opencode + k3.1-pro | about $0.07 | about $3.20 | Kimi subscription |
| opencode + k3 | about $0.07 or less | about $3.20 | Kimi subscription |

**Totals, list-price equivalent:**

| Stage | Sessions | List price |
| --- | ---: | ---: |
| Canary per CLI, no model call (network closed) | 4 | $0 |
| Pilot: 2 questions per cell, 10 cells (Gemini at 2 effort levels) and the 3 controls | 26 | about $2 |
| Full: 10 cells × 48 | 480 | about $39 (Gemini at 4 levels, 12 cells: about $44) |
| Controls on the full set, one run | 72 | about $0.20 |
| Judges: about 550 answers on 48 sheets, two judges and the third reader | | about $2, mostly quota |
| **Round** | **about 580** | **about $43 to $48** |

Optional arms, each its own owner decision:

- Same-harness control: opencode with API keys for `claude-sonnet-5-5`, `gpt-6.2-sol` and `gemini-4-hydrogen`, 48
  sessions each: about $13 of **real API money**.
- Real Gemini tiers through opencode (`gemini-4-neon` and `gemini-4-hydrogen` on a Google key): about $6 of API
  money.

**Time.** About 100 s per session. Claude and Codex lanes run 3 sessions at a time, Gemini and Kimi one at a time
(section 6), and those two lanes run one after the other. Wall time for the full stage is about 3 to 6 hours, set by
the Gemini and Kimi lanes (96 sessions each at 2 Gemini levels). Wall time is compared
only within one provider ([runbook, price](../../../docs/dev/BENCHMARK-RUNBOOK.md#2-price-and-place-it)).

**Build work before the pilot, agent time:** three transcript adapters and their canaries, the per-CLI jail
settings and egress canary, dedicated sign-ins (the owner's few minutes each), the wcat local build and store with
its gates. About one working day.

## 5. Metrics

Per cell, per run and as the mean of the 2 runs:

- **Correct, both judges** (primary), out of 20 answerable and 4 unanswerable questions, reported apart.
- **Correct, either judge**, as a sensitivity line.
- **Unanswerable:** says "not in the records" (strict) / names a near record without presenting it as the answer
  (lenient), out of 4.
- **Confidently wrong:** a value stated as the answer that the key marks wrong or stale.
- **Refused or failed:** the model refused, the CLI errored, the guard or the time limit stopped it. Counted apart
  from wrong. A setup failure is rerun, never scored.
- **Tokens:** input (cache counted once), uncached input, output, median and p90 per session; input tokens per
  correct answer.
- **Memory calls** from the transcript: median and p90. **Seconds:** wall time, median and p90, within a provider.
- **List-price cost per correct answer**, labelled as a reference.

### How provider and tier are read

The table is provider (as agent CLI + model family) × tier:

| | Top | Middle | Small |
| --- | --- | --- | --- |
| Claude Code | Opus 5.5 | Sonnet 5.5 | Haiku 5.5 |
| Codex | gpt-6.2-astra | gpt-6.2-sol | gpt-6-luna |
| opencode + Kimi | k3.1-pro | | k3 |
| agy + Gemini | effort levels of one model, read apart | | |

- **Tier inside one provider** is the clean comparison: same CLI, same prompt, only the model changes. Each pair is
  compared per question, paired, as the mean difference with a bootstrap clustered by question (10,000 resamples),
  and exact McNemar on per-question majority verdicts.
- **Tier pooled over providers:** top minus small over Claude, Codex and Kimi, 72 paired question-cells.
- **Provider at one tier** compares agent CLI plus model as shipped. It cannot say whether a gap comes from the model
  or from the CLI. The optional same-harness control is the only arm that splits the two.

**What the sample can and cannot show.** 24 questions, 2 runs. With 15 to 20% of verdicts flipping between plain
reruns, a gap inside one provider needs about 6 questions of 24 (25 points) to clear the noise. The pooled tier
contrast, over 72 paired items, can show about 12 to 15 points. A gap smaller than that is reported as a tie, never as
a ranking. Pre-registered:

- **H1 (tier matters):** pooled top minus small is at least 15 points and its 95% interval excludes 0. If it holds,
  the docs name the smallest tier that stays within the noise of the top. If not, the post says the tiers tie on this
  set, and the docs recommend the cheapest model that passed.
- **H2 (provider as shipped matters):** at the top tier, two providers differ by at least 25 points with the paired
  interval excluding 0. If not, the post says the four agents tie at the top on this set.
- **H3 (cost):** input tokens per correct answer differ by at least 2× between the cheapest and the most expensive
  cell that tie on accuracy. Reported either way.

## 6. Sandbox for Gemini and Kimi (and the same jail for everyone)

The jail is wcatbench's own (`core/jail.py` and `core/egress.py`), the one memory-r3 and the real-data rounds use.
It exists because an agent whose tool failed once read the owner's agent config and raw store pages with absolute
paths, and LoCoMo agents searched the disk and the web for the dataset
([locomo known issues](../locomo-memory-agents/README.md#known-issues-found-and-fixed)).

- **bubblewrap** with `--unshare-all --die-with-parent --new-session --clearenv`. Only `/usr`, the TLS and name-service
  files of `/etc`, a private `/proc`, `/dev` and `/tmp` are visible. **No folder of the owner's home is mounted.**
- **HOME** is `/home/agent`, fresh per session: the wcat skill, the CLI's session config (web tools off) and a copy
  of that CLI's **dedicated benchmark sign-in**. Never the owner's own `~/.gemini`, `~/.codex`, `~/.claude` or
  opencode data folder: they hold conversations, memories, skills and other providers' keys.
- **Read-only binds:** the pinned CLI binary at `/opt/<cli>` (not under `/home`, so no path the agent prints names the
  owner), the wcat prefix, the store at its inside path. Nothing that holds keys, sheets or other sessions' runs.
- **Environment:** `DBUS_SESSION_BUS_ADDRESS=disabled:` (a throwaway HOME does not hide the keyring, D-Bus does),
  `TZ=Europe/London`, `HOME`, `PATH`, and the one variable the CLI needs for its sign-in. The owner's
  `OPENAI_API_KEY` and `DEEPSEEK_API_KEY` never enter: `--clearenv`, and opencode's session config lists only its
  Kimi provider.
- **Network:** none (`--unshare-net`). HTTPS goes through egress's proxy on a Unix socket with a per-CLI allow-list
  of the model's hosts only. Kimi: `api.kimi.ai` (from the models.dev catalog). Claude: `api.anthropic.com`. The
  Codex, agy and opencode sign-in hosts are found by a deny-all canary before the pilot: the proxy logs every
  refused CONNECT and no model call is made.
- **opencode runs `--standalone`.** Its help says `opencode run` otherwise connects to a background service, which
  would run tools outside the jail.
- **One lane at a time** for Gemini and Kimi, after a 2-question probe that shows `wcat` works inside the jail. A
  broken tool is what sends an agent searching the disk.
- **After every lane:** a scan of every transcript and tool output for the owner's home path, the owner's user
  name and the keyring, and the egress log for any host outside the allow-list. Either one stops the round.
- **Gate:** 0 web tool calls, 0 owner paths, 0 refused hosts other than those the canary expected.

## What the post can claim and what not

**Can claim**, each with its scope ("on one synthetic English archive, 24 questions, 2 runs, wcat `<version>`"):

- Whether the small tier of Claude and GPT answers within the noise of the top tier with wcat, and what each costs
  per correct answer.
- Which agent CLI plus model, as shipped, answered most, if the gap clears 25 points, else that they tie.
- How many wcat calls and tokens each model spends for one answer.
- How each model handles a question with no answer: says so, or offers a near record.

**Cannot claim:**

- That one provider's **model** is better: each provider ran in its own CLI. Only the same-harness control, if run,
  speaks about models.
- Anything about Gemini Pro against Flash, unless the opencode Google arm runs. `agy` gave one model at four efforts.
- Gaps under about 25 points inside a provider or about 15 points pooled.
- Real-data behaviour. The questions are synthetic and the set is the cheaper three quarters of memory-r3.
- Speed across providers: their servers differ. Speed is compared only inside one provider.
- Anything about wcat against other memory tools: no rival runs here.
- A level field for every family. The token cap comes from GPT sessions (Hermes with gpt-5.6-terra). It removed the
  answerable questions GPT searched longest on, which may favour the GPT family slightly. Said in the post.

## Owner decisions before any run

1. **Subscriptions.** Which plan each provider uses: the Claude benchmark token, the ChatGPT subscription for Codex,
   which Google account for agy, the Kimi For Coding plan. Any API key at all, or subscriptions only?
2. **Models.** Confirm Claude Opus / Sonnet / Haiku 5.5, GPT astra / sol / luna, Kimi k3.1-pro and k3. Gemini: effort
   levels of `gemini-4-hydrogen` only (2 levels or 4), or add real Gemini tiers through opencode on a paid Google key.
3. **Same-harness control.** opencode with API keys for one Claude, one GPT and one Gemini model at the middle tier,
   about $13. Without it the post cannot separate the CLI from the model.
4. **Budget and runs.** About $43 to $48 list-price equivalent on subscriptions for 2 runs per cell. A third run adds
   about half again.
5. **Effort.** Each CLI's shipped default (recommended), or one fixed level for every model.
6. **Real-data arm.** Claude and GPT tiers only, on the owner's private real-data store of round 1 (`wcat-real-r1`),
   questions written per [AGENT-TESTS](../../../docs/dev/AGENT-TESTS.md), totals only here.
   Recommended: not now. Run it only if this round shows a tier gap worth checking on real data.

## Files

- [select.py](select.py) draws the questions. Run it on the published archive's `sealed/` folder and on memory-r3's
  run folders. The run folders are not published, so its outputs are committed:
- [pool.json](pool.json): the 82 eligible questions with stratum, shape and the median input of their earlier wcat
  sessions.
- [selection.json](selection.json): the 24 drawn ids with the seed, cap and quotas.
