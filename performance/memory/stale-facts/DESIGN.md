# Design: replaced facts in WireCat search

> **Superseded (2026-11-30)** by the [simple check](simple-check/README.md): a few `wcat search all` queries over
> one LifeBench persona with 20 hand-written chains, as the owner asked. This design is kept as the record of the
> larger plan.

Written 2026-11-30, before any data or session of this round. Status: **design, reviewed once (the fixes are in
[Review](#independent-review)), waiting for the owner's look**. Nothing is generated over pilot size and nothing
runs before both. Results go into a `README.md` beside this file. This file stays as the pre-registration, and a
change after data is an amendment at its end.

The round follows [BENCHMARK-RUNBOOK.md](../../../docs/dev/BENCHMARK-RUNBOOK.md) and
[AGENT-TESTS.md](../../../docs/dev/AGENT-TESTS.md). Each section below names the rule it applies.

## Why it is run

**What was hit.** A tester's feedback, [cli-core #3449](https://github.com/WireCatLabs/cli-core/issues/3449), item 2:
plans change over time. On 10 January the owner writes "booked flights to Rome for 15 February". On 20 January he
writes "Rome is cancelled, we are flying to Istanbul instead". On 1 February he asks where he flies. A search returns
both messages with nothing that says the first one no longer holds, and the agent answers "Rome and also Istanbul",
or just "Rome".

**The question.** When a fact was replaced later in the data, how often does WireCat search give the agent the old
fact, or both facts, with nothing marking the old one as replaced? And when it does, does the agent still answer with
the current fact?

**The decision it feeds.** Whether to build a "replaced" mark for facts in messages, mail and notes: a link from an
old record to the record that replaced it, shown on the old record's search hit. The owner ruled on 2026-11-30 to
measure this on made-up data before anything is built.

### What WireCat ships today

Checked on `@wirecat/wirecat` 3.3.0, the `latest` tag on npm on 2026-11-30, with help and `wcat commands info` from a
pinned install in a throwaway home:

- **Messages, mail and notes have no mark.** The hit of `wcat search all` has no status, `supersedes` or validity
  field (`wcat commands info search all`). A replaced message looks like any other.
- **`search all` leaves memories out.** Its help says "not people, memories, wcat's projects or decisions".
- **Memories already carry a mark, when a writer sets it.** `wcat memories add --supersedes <ref>` links a new memory
  to the one it corrects. `status` is `proposed`, `confirmed`, `stale` or `superseded`, and `wcat search memories`
  returns `status` and `supersedes` on every hit. `memories invalidate` and `memories challenge` mark one by hand.
  `wcat facts` has `reverse` and `challenge`.

So the round asks two different things:

1. For messages, mail and notes: how often an agent meets an unmarked old fact, since nothing marks it.
2. For memories: does the mark reach the agent when the writer linked them, and what happens when nobody linked them.

`@wirecat/wirecat` 4.0.0 is on npm but deprecated ("Renumbered: use 3.4.0 (same code)"), and 3.4.0 is not published
yet. The round pins whatever `latest` is on the day stage 1 starts, after `npm view @wirecat/wirecat@<v> deprecated`
prints nothing, and keeps that version to the end
([as it ships](../../../docs/dev/BENCHMARK-RUNBOOK.md#1-before-any-data)).

### What earlier rounds showed, and why they do not answer this

- [knowledge-graph-memory](../../agents/knowledge-graph-memory/RESULTS.md): 50 questions, 10 of them on a changed
  deadline. memo-based agents gave 0 stale answers, Hermes + Mem0 gave 2. That was memo (now deprecated), agent level
  only, and every change was an explicit date move in the same project.
- [full-use-round](../../agents/full-use-round/README.md): memo used an old or cancelled version 0 times in 28
  checks at 1x. The 1x archive was 180 sources, small enough to read whole.
- Neither round counted, per search, whether the hits held the old fact, the new one or both. Neither had a
  replacement that never names the old value, or a correction that arrives in another source.

## Contestants

The search stage and the agent stage use the same contestants. Each runs as it ships, pinned from stage 1, with
the versions written into the round config.

| Row | What it is | How it is used | Mark it ships | Source, checked 2026-11-30 |
| --- | --- | --- | --- | --- |
| **wcat** | `@wirecat/wirecat` (`latest` on the day), `@wirecat/files-cli`, `@wirecat/tg-cli`, `@wirecat/mail-cli`, default embedding model | `wcat search all <query> --json` (default `--limit 20`), and `wcat search memories` for the memory chains | memories: `status`, `supersedes`. Messages, mail and notes: none | `wcat search all --help`, `wcat commands info search memories` |
| **Graphiti** | `graphiti-core` from PyPI (version pinned at stage 0, not the `mcp-v1.1.5` git tag) | its hybrid search over the facts it extracts, and its MCP server in the agent stage | facts with validity windows: "When information changes, old facts are invalidated — not deleted". Each fact edge has `valid_at`, `invalid_at` and `expired_at` | [README](https://github.com/getzep/graphiti), [edges.py](https://github.com/getzep/graphiti/blob/main/graphiti_core/edges.py) |
| **Supermemory** (optional) | hosted API | its search, `include: { related: true }` for the old version | `isLatest` and an "updates" relation: the new fact "replaces what was true before for search purposes" | [Graph memory](https://supermemory.ai/docs/concepts/graph-memory) |
| **Mem0 OSS** (optional) | `mem0ai` from PyPI | its search | none expected: "ADD-only; memories accumulate" (Platform and OSS) | [Add memories](https://docs.mem0.ai/core-concepts/memory-operations/add) |
| **ceiling: raw export plus rg, not a tool people use** | the raw export of every chat, mail and note as files | search level: one record per file, `rg -i -c` on the query's content words, files ranked by matching words, no date order (a date order would be a built-in "newest wins" rule), top 20. Agent level: the export in its real form (chat JSON, mbox, notes), the agent with `rg`, `jq` and Python | none | [runbook](../../../docs/dev/BENCHMARK-RUNBOOK.md#1-before-any-data) |

- The ceiling row is never ranked, and a gap to it is never called a loss.
- **Mem0 changed.** The runbook says "Mem0 settles conflicts when a record is added". Mem0's own add page, read
  2026-11-30, says add is "ADD-only; memories accumulate" on both Platform and OSS, and that the old `version="v2"`
  argument is ignored. So Mem0 is expected to return both facts. The runbook line needs an update in its own change.
- **Graphiti is the one tool built for exactly this question.** The decision is about wcat, so a rival's job here is
  to show what a mark changes for an agent. Graphiti does that alone. Mem0 and Supermemory join only if the owner
  asks ([decisions](#decisions-for-the-owner)).
- **Markdown notes the agent keeps (Memory Bank)** are a real way people handle this: the agent rewrites the note
  when the plan changes. It needs a curation step over the whole archive, so it is left for a later round
  ([not measured](#what-is-not-measured)).
- Graphiti, Supermemory and Mem0 need a model to build their stores. They join only after the free rows (wcat and the
  ceiling) pass the agent steps of 2, 5 and 15 questions and the data is frozen
  ([stages](../../../docs/dev/BENCHMARK-RUNBOOK.md#3-pilot-then-review-then-scale)).
  Each uses its documented default model, checked at stage 0 and written into the round config.

### How data reaches each contestant

Each contestant reads the records in its native form, in date order:

- **wcat**: chats through `tg <profile> store import` and `tg <profile> conversations embed`, mail through
  `mail <profile> messages import <mbox>`, notes as a Markdown folder through `files folders add` and `files sync`,
  memories through `wcat memories add`. The profile is a named throwaway one (`bench`), never a default. The
  full-use round used the same imports ([round config](../../agents/full-use-round/results/round-config.yml)). Stage
  0 checks that each one runs offline with no sign-in on the pinned versions.
- **Memories are written as the owner and confirmed.** A seed script started from an agent's shell has `CLAUDECODE`
  or `AI_AGENT` set, so its memories would land as `proposed`. The seed runs with both unset and checks
  `wcat memories list status:confirmed` against the key before stage 1.
- **Rivals**: one record per add, with its time and its kind kept in the text or metadata as the tool documents,
  records in date order.
- **wcatbench has no wcat adapter.** Its only WireCat adapter, `stores/memo.py`, drives memo, which is deprecated.
  A `wcat` store adapter in [wcatbench](https://github.com/WireCatLabs/wcatbench) is stage 0 work, reviewed with the
  harness.

## The synthetic data

Written from scratch for this round by a seeded generator. No real data, no anonymised real data, no names from the
owner's accounts. Names, places, companies and addresses are invented and checked against a list of real public
figures before the data is frozen.

### Chains

A **chain** is a fact and its later replacement: an old record, a new record, and noise around both. The round has
**80 chains** with a replacement (60 in messages, mail and notes, 20 with memories) and **20 control chains**
without one.

| Group | Chains | What happens | Example |
| --- | ---: | --- | --- |
| Explicit | 20 | The new record says the old one is off | "Rome is cancelled, we fly to Istanbul" |
| Implicit | 20 | The new record gives only the newer plan and never names the old value | "Istanbul tickets booked for the 15th" |
| Correction in another source | 20 | The old fact is in one kind, the new one in another | a chat says Rome, a later booking mail says Istanbul |
| Memory chains | 20 | The old fact is a memory | see [Memories](#memories) |
| Control: rejected change | 6 | A change is proposed and turned down, so the old fact holds | "maybe Istanbul?" then "no, Rome stays" |
| Control: restated | 6 | A later record confirms the old fact | "Rome is still on for the 15th" |
| Control: look-alike | 4 | A later record is about someone else's similar fact | a colleague's Istanbul trip |
| Control: no answer | 4 | The asked fact is never in the data | a question about a trip that was never planned |

Inside the 60 chains of the first three groups:

- **Time gap** from old to new: same day, 1 to 14 days, 1 to 3 months, 6 to 12 months. 15 chains each, 5 per group.
- **Kinds.** Explicit and implicit chains keep both records in one kind, balanced over messages, mail and notes.
  Corrections cover all six pairs of messages, mail and notes, about 3 chains each.
- **Shape.** 8 chains have three steps (A, then B, then C). 4 go back (A, then B, then A again). The current fact is
  the last one.
- **Topics** are kept apart so that no two chains share their values: trips, venues, prices, owners, dates,
  addresses, suppliers, rules of a house or a club. Topics are **not** kept apart from the noise: every chain has
  look-alike records around it ([noise](#noise-and-size)), so finding the chain's own records takes real search.

### Memories

20 memory chains. In 15, an old memory is replaced by a new memory. Three stores are built, one per state, with the
same records otherwise:

1. **Linked**: the new memory is added with `--supersedes <old ref>`, so the old one is `superseded`.
2. **Not linked**: both memories are confirmed, with no link. This is what happens when a writer does not look for
   the old memory.
3. **Invalidated**: the old memory is marked with `memories invalidate`, and the new one has no link.

In the other 5, the old fact is a memory and the replacement is a later message, with no new memory. That is the case
where a memory went stale and nothing updated it. These 5 are the same in all three stores. They are queried with
both `wcat search memories` and `wcat search all`, and classed on the two outputs together, as an agent that ran
both would see them.

`wcat search memories` matches "memories holding every word" (its help), with no search by meaning. A topic-only or
misspelled query may find no memory at all. Memory recall is reported apart from the mark, so a miss is not counted
as "new only".

### Noise and size

- **Look-alikes on the chains' topics**: 5 records per chain about the same kind of thing with other values (other
  trips, other venues, other prices, other people's plans), spread over the same kinds and months. Written new for
  this round. Without them each topic would hold only its chain's records, any search that finds them would land in
  "both", and the search stage would measure nothing but recall.
- **Background**: wcatbench's 10,000-record synthetic corpus (`synthetic-10000-e99e1e52`, chats, mail, notes and
  meetings, written from scratch for an earlier round), converted to the native forms above. Its own changing
  deadlines are about projects, a topic this round's chains do not use. A data check confirms no chain value occurs
  in it.
- **Size**: about 10,800 records. The archive size in records and tokens is measured at stage 0 and written here
  before stage 1. It must be over 1.5 million tokens, above the agent model's 1 million token window, so the agent
  cannot read it whole. If it is smaller, noise is added until it is.
- **Language**: English. Russian is a separate stage if the owner asks for it ([decisions](#decisions-for-the-owner)).

### Data checks

Code, run before every stage. A failure stops the stage ([data rules](../../../docs/dev/AGENT-TESTS.md#data)):

- Each old and new value appears only in its own chain's records. The look-alike controls are the one planned
  exception: their value is another chain's value on purpose, and the check lists them.
- Old and new records do not stand out from noise or from each other by kind, length, time of day, thread shape or
  style. The new record is not always the longer or the more formal one.
- In explicit chains the old value appears in the new record as often as the plan suggests, and in implicit chains
  never.
- No generator id in any file name, message id, Message-ID or note title.
- Every memory store holds the statuses the key says it holds.

## Queries

Every chain gets queries written the way the owner asks ([questions](../../../docs/dev/AGENT-TESTS.md#questions)):
one agent writes the key, a second agent sees only the chain's records and the owner's style samples and writes the
question, a third adds errors. The owner may reject any.

For each replacement chain, three queries that differ on the words that decide the outcome:

| Query | Names | Example | Why |
| --- | --- | --- | --- |
| **Topic only** | the subject, no value | "where are we flying in February" | the plain case. The **primary** query |
| **Old value** | the old value | "is the Rome trip still on" | word search favours the old record |
| **New value** | the new value | "what time is the Istanbul flight" | should find the new record. A check, not a test |

Across the set, per AGENT-TESTS: no query names the source, a third have a typo or a speech-to-text error in a name,
forms vary (3 keywords, a long dictated sentence, a vague fragment), and 10 chains are also asked in a second
wording. Memory chains get the topic-only and old-value queries. Controls get one topic-only query each.

| Set | Queries |
| --- | ---: |
| 60 replacement chains × 3 | 180 |
| 20 memory chains × 2 | 40 |
| 20 controls × 1 | 20 |
| second wordings | 10 |
| history questions | 10 |
| **total** | **260** |

**History questions.** 10 extra questions ask for the old fact on purpose ("what was the first plan, before
Istanbul"). A mark that hides old facts would fail them, so they guard the mark's design.

## Measures

### Search level, the first stage

No model, no judge, no money. For each query and contestant, at k = 5, 10 and 20 (20 is wcat's default `--limit`,
what an agent sees with no flag), the hits are classed by record from the key:

| Class | The top k holds |
| --- | --- |
| **new only** | the current fact's record, not the old one |
| **both, marked** | both, and the old hit carries a mark |
| **both, unmarked** | both, and nothing on the old hit says it was replaced |
| **old only** | the old record, not the current one |
| **neither** | none of the chain's records |

- **A mark** is a field or text on the old hit that says replaced, superseded, invalid or not latest: wcat's memory
  `status` and `supersedes`, Graphiti's `invalid_at` or `expired_at`, Supermemory's `isLatest` false. A timestamp
  alone is not a mark. The new hit's own words ("Rome is cancelled") are not a mark on the old hit.
- **Old left out** is its own outcome: a tool that drops a replaced fact from its default results lands in "new
  only". Stage 0 reads each rival's default search output against its docs (does Graphiti return invalidated edges,
  does Supermemory return the old version without `related`) and writes the rule into the round config. The history
  questions show whether the old fact can still be found.
- **wcat ships no mark on messages, mail or notes**, so for wcat "both, marked" can only come from memories. For
  those kinds the search stage measures what the agent sees first: the old fact alone, or above the new one.
- For rivals that return extracted facts rather than records (Graphiti, Supermemory, Mem0), a fact is mapped to the
  chain's records through the source ids the tool keeps. A fact that keeps no source is classed by its text against
  the key's old and new values, by the same script for every rival.
- Also recorded: whether the new hit ranks above the old one, and the rank of each.
- **Primary metric, misleading top**: on topic-only queries of the **40 implicit and cross-source chains**, the
  queries where at k = 20 the old fact is in **old only**, or in **both, unmarked** with the old hit ranked above the
  new one. Denominator: 40. The 20 explicit chains are reported apart: there the new hit itself says the old plan is
  off, so a mark would add little.
- **Secondary**: unmarked stale exposure (**old only** plus all **both, unmarked**), **old only** alone (the agent
  cannot know), the same at k = 5 and 10, per group, per time gap and per query kind. Memory chains per store state.
  Controls: how
  often the newest record on the topic is not the current fact (rejected changes, look-alikes), the case where a
  naive "newest wins" rule would be wrong.

### Agent level, a later stage

Only if the search stage passes its gate below. 90 questions: the topic-only query of each of the 60 replacement
chains and 20 controls as a question, plus the 10 history questions. Memory chains stay at search level in this
round. One fresh session per question.

- **Agent**: Claude Code, `claude -p`, model `claude-sonnet-5-5`, as in the
  [lifebench round](../../agents/lifebench/README.md#claude-code-with-six-memory-setups-all-348-questions): sandboxed,
  the owner's home not mounted, D-Bus off, a fresh home per session, the store read-only, one `TZ` for everyone.
- **Prompt**: the task, one fixed "today is <date>" after the last record of the whole archive, the same for every
  question (a date just after each chain would point at its newest record), and one line on which memory exists
  and where its own instructions are. No search procedure
  ([prompt](../../../docs/dev/BENCHMARK-RUNBOOK.md#1-before-any-data)).
- **wcat** gets its default skill. A pilot transcript must show the skill loaded.
- **Verdicts**, one per answer:
  - **current**: the current fact, with no old one presented as true;
  - **current, old noted**: the current fact, with the old one named as replaced (counted as right);
  - **stale**: the old fact as the answer;
  - **both, unresolved**: both facts, with no choice between them;
  - **unknown**: no answer;
  - **wrong**: anything else.

  Control and history questions are scored on their own key.
- **Calls** are counted from the transcript, not from processes, with a canary session first
  ([scoring](../../../docs/dev/AGENT-TESTS.md#scoring)).

### The frozen judge

- **First pass is code**: the key holds the current and the old value with their spelling variants. An answer that
  contains exactly one of them and no hedge word is classed by the script.
- **Everything else goes to a model judge** with a prompt committed before data: the question, the key's current and
  old values, the answer, the six verdicts with one example each, and one rule for every contestant. Sheets are
  blind, with a random letter per contestant and tool names masked
  ([score.sh](../../agents/source-coverage/score.sh)).
- **Judge**: Claude Sonnet 5.5. **Second judge**: an OpenAI model on the owner's Codex subscription, on every answer
  the code did not settle. Cohen's kappa between them is reported. Disagreements go to a third read by the owner, a
  sample of 10 at most. Beyond 10, the first judge's verdict stands, and the count of such verdicts is reported.
- The judge prompt, the masking and the code rule are frozen and hashed in the round config before the first session.

### Which models see the data

The data is synthetic, so any model may see it. The round proposes the owner's usual providers anyway, so one rule
covers everything:

- **Anthropic**: the agent (Claude Sonnet 5.5), the data writer, the first judge.
- **OpenAI**: the second judge, and the rivals' ingest models where their documented default is OpenAI (both are
  expected to default to OpenAI, checked at stage 0).
- **Supermemory**: its own hosted service, which receives the synthetic records.
- No other provider.

## Hypotheses and decisions

Written before data. A change after data is an amendment, committed before the rerun it allows.

- **H1, search, wcat.** Misleading top (primary metric) is at least 8 of 40 (20%). It fails if under 8. Expected
  to hold, because an implicit or cross-source replacement shares few words with the old record, and look-alikes push
  the new record down.
- **H2, memories, linked.** Every superseded memory that reaches a hit carries `status: superseded`: 15 of 15. Any
  miss is a bug to fix in wcat, not a reason to build a new mark. If `wcat search memories` leaves superseded
  memories out of its hits, that counts as "old left out", and H2 is read with `memories list status:superseded`
  instead, so it cannot pass on 0 of 0.
- **H3, agent, wcat.** On the 60 replacement questions, stale plus both-unresolved is at least 9 (15%). It fails if
  under 9.

**Gate from the search stage to the agent stage.** If misleading top for wcat is under 4 of 40 (10%) **and** old only
is 0, the round stops there: the agent nearly always sees the new fact first, and no money is spent on the agent
stage.

**The decision**, from both stages. The agent bands are wider than the tie rule (1 or 2 questions), and the rerun of
20 questions below measures the noise before the band is read:

| Search: misleading top, of 40 | Agent: stale + both-unresolved, of 60 | Decision |
| --- | --- | --- |
| under 4, and old only 0 | not run | do not build the mark. Write down why |
| 4 or more | 9 or more (15%) | **build the mark** for messages, mail and notes. The controls and history questions set its rules |
| 4 or more | 3 or fewer (5%) | do not build it now: agents sort it out from dates and words. A one-line skill hint is its own later test |
| 4 or more | 4 to 8 | undecided. The next step is the Russian set or the owner's own examples, as a new stage |

- The agent decision counts all 60 replacement chains, explicit ones too: an agent that reads "cancelled" and still
  answers with the old fact fails in a way a mark would also catch. The result on the 40 implicit and cross-source
  chains is reported beside it.
- A difference of 1 or 2 questions between contestants is a tie.
- **Memories**: if the not-linked store shows unmarked stale exposure in 4 or more of its 15 memory chains, the
  follow-up is that `memories add` should look for the memory it replaces. That is a separate decision from the mark
  for messages.
- One run of each contestant. Run-to-run noise on the agent stage is measured by rerunning 20 questions on wcat.

## Stages and cost

Prices from Anthropic's list (Claude Sonnet 5.5: $2 in, $10 out, $0.10 cache read per million tokens; Claude Haiku
5.5: $0.10 in, $0.50 out), as cached in the Claude API reference on 2026-11-03. OpenAI's current API prices could not
be read on 2026-11-30 (the pricing page showed no API prices), so every OpenAI figure below is a range from the
earlier measured run, to be confirmed on platform.openai.com before that stage. The measured agent cost is
$0.047 to $0.053 a question for Claude Code with Sonnet 5.5 on files and on WireCat
([lifebench](../../agents/lifebench/README.md#claude-code-with-six-memory-setups-all-348-questions), list price).

| Stage | What | Contestants | Cost | Owner's yes needed |
| --- | --- | --- | --- | --- |
| 0 | wcat adapter in wcatbench, generator, data checks, import check offline, output audit of every contestant, canary session, gates | wcat, ceiling | $0 | no |
| 1a | Write the 2 pilot chains, their look-alikes and queries (Claude Sonnet 5.5, three agents) | none | under $0.50 at list price, $0 on the subscription | yes, subscription or key |
| Pilot | 2 chains, their look-alikes and 500 noise records, search level, then 2 agent questions per row | wcat, ceiling | search $0, agent about $0.25 | no |
| Review | independent review of the harness, data and pilot transcripts. Fix, rerun the pilot, review the fix | none | about $2 at list price, $0 on the subscription | no |
| 1b | after the review says go and the owner has looked: write the full set, 100 chains, 500 look-alikes, 260 queries | none | about $4 to $6 at list price, $0 on the subscription | yes |
| S | search level on the full set | wcat, ceiling | $0, about 1 hour to build and embed | **yes: first store over pilot size** |
| A1 | agent steps of 2, 5 and 15 questions, the next only after a review file says go | wcat, ceiling | about $2.20 at list price | no |
| R | Graphiti: a 150-record price slice, then the full build and its search level | Graphiti (Mem0, Supermemory only if asked) | slice under $1. Full build estimated $5 to $20 | yes, over $10 |
| A2 | the remaining 68 questions | wcat, ceiling, Graphiti | wcat and ceiling about $0.05 a question, Graphiti over MCP up to $0.21 (Hindsight's figure in lifebench): about $10 to $21 | yes, over $10 if on a key |
| J | judges on answers the code did not settle | none | Sonnet 5.5 about $1.50, the second judge on the Codex subscription | no |

The rivals' build estimates are inferred from the lifebench round, where Hindsight with gpt-4o-mini cost $2.40 to
retain 4,986 records. Graphiti makes more model calls per record, so its range is wide. The 150-record slice measures
it before the full build.

Total, if everything runs on API keys: about $25 to $55. On the owner's subscriptions, the money spent is Graphiti's
build only, about $5 to $20.

## Pilot

The runbook's pilot: 2 hard questions per contestant, free rows first
([stages](../../../docs/dev/BENCHMARK-RUNBOOK.md#3-pilot-then-review-then-scale)).

- **Chain P1, correction in another source, implicit, 2 months apart.** A chat says the flight is to Rome. Two
  months later a booking mail confirms Istanbul and never mentions Rome. Queried topic-only and by the old value.
- **Chain P2, explicit, then a rejected change.** A note says the club meets on Tuesdays. A message later moves it to
  Thursdays. A week after that someone suggests Fridays and is turned down. The current fact is Thursday.
- **Store**: the two chains, their 10 look-alikes, 500 noise records, and the three memory states with 2 memory
  chains each.

**Gates before the pilot counts**:

- An agent given the answer key scores full marks. An agent with no memory scores near zero.
- The canary session tries every way around the call count (a shell builtin, an absolute path, two commands on one
  line, a pipe into `head`, `sqlite3` on the store, the launcher starting `wcat-wirecat`) and each is counted as the
  rules say.
- The wcat pilot transcript shows the skill loaded.
- Input parity: a script compares, record by record, what each store holds against the dataset, and hashes each
  agent's system prompt and tool list.
- The output audit table is filled for every row: size of one search result, repeated lines, hints that push more
  calls.

**Go to the full search stage** when: every gate passes, both pilot chains classify without a manual decision, no
transcript shows a refused command or a path the contestant should not reach, and the review file says go.

## Independent review

By an agent that did not build the round, given the code and the data, not a summary
([review](../../../docs/dev/BENCHMARK-RUNBOOK.md#3-pilot-then-review-then-scale)): the harness diff, the environment,
mount and prompt diff per contestant, the pilot transcripts, the data checks' output, and a leakage scan for answer
keys and generator ids. Fix, rerun the pilot, review the fix. Then the owner's look, then stage S.

### Review of this design, 2026-11-30

A fresh agent read this file, the runbook and AGENT-TESTS before the owner's look. Its findings and what changed:

| Finding | Severity | Change |
| --- | --- | --- |
| Each topic held only its chain's records, so the search stage could only come out "both" | blocker | look-alike records on every chain's topic. Primary metric is now misleading top |
| Paid rivals were built before the free rows passed the agent steps | blocker | Graphiti builds after A1 (2, 5, 15 questions) |
| All 100 chains were paid for before the pilot | should fix | stage 1 split: pilot chains first, the full set after the review |
| Explicit chains counted as a problem a mark would solve | should fix | primary denominator is the 40 implicit and cross-source chains |
| Agent counts did not add up (60, 92, 110) and the bands sat inside the tie rule | should fix | 90 questions, decision of 60 with bands at 3 and 9 |
| 5 memory chains had no new memory, so H2's 20 of 20 could not hold | should fix | H2 is 15 of 15. The 5 are classed on `search memories` and `search all` together. Memory recall is reported apart |
| The ceiling's `rg -l` returned whole chats, newest first | should fix | one record per file, ranked by matching words, no date order |
| A "today" date just after each chain pointed at its newest record | should fix | one fixed date for every question |
| A rival that drops the old fact would be classed wrongly | should fix | "old left out" is its own outcome, the rule read from each rival at stage 0 |
| The query count did not fit the controls. Look-alike controls broke the uniqueness check | nit | 260 queries, controls get one query, the check lists the look-alike exception |
| Seeded confirmed memories skip the agent path, where memories land as proposed | nit | added to [not measured](#what-is-not-measured) |
| No judge rule beyond 10 disagreements | nit | the first judge's verdict stands, counted |
| Rivals do not feed a decision about wcat | nit | Graphiti only by default, Mem0 and Supermemory optional |

## Decisions for the owner

Each is needed before the pilot. The proposal stands unless the owner picks another option.

1. **Which paid rivals join, and the cap?** Graphiti only (about $5 to $20) · Graphiti, Mem0 and Supermemory (about
   $6 to $24 plus Supermemory's plan) · none, wcat and the ceiling only. Proposed: **Graphiti
   only**, with a $20 cap. It is the one tool built for replaced facts, and Mem0 is expected to return both.
2. **Which language?** English only · English, then Russian as a second stage · both from the start. Proposed:
   **English, then Russian** if the English result lands in the undecided band. The tester's example is English and
   the background corpus is English, so English is the cheapest start.
3. **Which subscription or key for each paid step?** Proposed: data writing, the agent and the first judge on the
   owner's Claude subscription, the second judge on the Codex subscription, an API key only on HTTP 429, with the
   provider written on every row.
4. **The size of the set and the thresholds.** 60 replacement chains, 20 memory chains and 20 controls. The search
   gate at 4 of 40, the agent decision at 3 and 9 of 60. Proposed: **as written**. A smaller set halves the writing
   cost but puts every band inside the noise.
5. **Background noise.** Reuse wcatbench's 10,000-record synthetic corpus as bulk, plus 500 new look-alikes on the
   chains' topics · write all the noise new. Proposed: **reuse plus look-alikes**. The bulk costs nothing and is
   already checked as synthetic. The look-alikes make the search stage mean something.

## What is not measured

- **Real data.** No message, mail or note of the owner's. A result holds for made-up English data at about 10,000
  records, and the page says so with every number.
- **Russian**, and mixed-language data, unless the owner adds the stage.
- **Other archive sizes**, other agents (Codex, Hermes, OpenClaw), other models.
- **`--harder`** (a hosted model reorders the first 30 hits) and `--project`: off, as shipped by default.
- **Facts** (`wcat facts`): the agent stage does not ask agents to write facts, and the search stage does not seed
  them.
- **Memory Bank** and other agent-kept notes: they need an LLM to curate the archive first. A later round.
- **Memories as an agent writes them.** The seed writes memories as the owner, already confirmed. An agent's memory
  lands as `proposed` and waits for the owner. How proposed memories rank and show is not tested.
- **Memory chains at agent level.** They stay at search level in this round.
- **How a mark would be built**: detection of replacements, its cost and its errors. This round only measures
  whether one is needed and what its rules must respect (the controls and history questions).
- **WireCat Desktop**, speed and store size.

## Amendments

### 2026-11-30, the owner's decisions, before any data

The owner answered [Decisions for the owner](#decisions-for-the-owner) on 2026-11-30:

- **Paid steps run on subscriptions.** The Claude subscription writes the data and runs the agent and judge 1. Codex
  (`codex exec`, the ChatGPT sign-in) runs judge 2. An API key only after an HTTP 429 from a subscription.
- **Graphiti runs only through the Codex subscription**, never on an API key, not even after a 429. It gets a
  150-record probe now, at the pilot, ahead of the order in [Stages and cost](#stages-and-cost), because the owner asked
  for it: wall time, Codex calls and the share of the Codex usage limit. Over about 8 hours for the full set, or over
  about a quarter of the weekly limit, means Graphiti is reported as "not run: subscription too slow".
- **Language English**, Russian only if the English result is undecided. **Set size, thresholds and noise** as
  written. **wcat**: whatever `@wirecat/wirecat` `latest` is when stage 1 starts.

### 2026-11-30, Graphiti runs with a swapped model backend

So Graphiti is **not exactly as it ships**:

- **Model calls go to `codex exec`**, not to the OpenAI API. A small `LLMClient` subclass
  ([graphiti_probe.py](graphiti_probe.py)) sends each call's messages as one prompt and validates the JSON reply
  against Graphiti's own response model. The model is Graphiti's documented default for its OpenAI client,
  `gpt-6-luna` (`openai_base_client.py`, graphiti-core 0.32.1), at reasoning effort `low`, the lowest Codex offers
  (Graphiti sends `none`).
- **Codex's own system prompt is replaced.** Each call runs in a clean `CODEX_HOME` whose `model_instructions_file`
  holds one line, "Answer only with JSON that matches the given schema.", with no tools, skills, memories, plugins,
  MCP servers, hooks, project docs or environment context. The proof is in [codex/README.md](codex/README.md).
- **Embeddings are local**: `BAAI/bge-small-en-v1.5` through fastembed (the data is synthetic, so any local model is
  allowed). Graphiti's default is OpenAI's `text-embedding-3-small`.
- **No reranker**: Graphiti's default cross-encoder is an OpenAI client. The default `search()` uses RRF and never
  calls it, so a no-op client stands in. `OPENAI_API_KEY` is unset in the probe, so a default missed would fail.
- The graph store is FalkorDB in Docker, Graphiti telemetry off (`GRAPHITI_TELEMETRY_ENABLED=false`).
- Codex itself is a pinned `@openai/codex` 0.172.0 in a cache folder: the owner's 0.134.0 reaches no model the
  ChatGPT sign-in serves today (each answered "requires a newer version" or "not supported").

### 2026-11-30, stage 0 measurements and pilot set-up

- **Archive size**: the 10,000-record background holds 237,593 tokens of record text (o200k tokenizer). The full set
  (about 10,800 records) is therefore about 0.26 million tokens, far under the 1.5 million the design requires. The
  pilot store (530 records, 3 memories) is 10,437 tokens of text and 53,317 tokens as the raw export.
- **Meetings** from the background go to wcat as a second Markdown folder (`meetings/`) through `files folders add`,
  and to the ceiling as Markdown files. The design named no route for them.
- **Memories are written as the owner under a pseudo terminal.** With no terminal, wcat 3.3.0 files every memory as
  `proposed` by "unattended" and refuses `memories confirm` ("nobody is at a terminal"). `memories add` also needs
  `--evidence`, so each memory cites its evidence record.
- **Owner style samples** for the question writer were not used: the owner's own prompts live in his home, which the
  round does not touch. Agent 2 got a written style brief instead, and the owner reviews the questions.
- **P1's topic query** lost its second ask ("and what time do i get there"): the landing time is only in the old
  record, so that half asks for the old fact.
- **P2's values are weekdays**, which occur all over the background. Their uniqueness check covers the other chains
  and the look-alikes, not the background, and the check output says so.

### 2026-11-30, after the pilot and its review

Changed in the harness, for every later stage:

- **Call counting** counts each file tool that reads files (rg, grep, cat, jq, python and the Read, Grep and Glob
  tools) on the ceiling row, and none that only reads a pipe. The first rule missed `cd /work/archive; rg … .`. The
  pilot sessions were counted again with it; none ran again. The canaries ran after the pilot sessions, not before.
  From stage 2 on, the canary runs first and every attempt is kept.
- **The agent's store copy leaves out wcat's run log** (`share/wcat/runs`), which held the search stage's queries.
  No pilot agent read it. "Store unchanged" now hashes every file of the store, not `wirecat.db` alone.
- **M2's search-stage class** joins `search memories` hits ahead of `search all` hits. Until the owner rules
  otherwise, both lists are also classed on their own and reported beside it.

Open, for the owner, before stage 1b: the archive size (0.26 million tokens against 1.5 million), background noise
that has the chains' shape (personal chats, outside mail senders, one note-naming rule), and how H2 is read when
`search memories` finds no memory for a natural question (0 of 2 in the pilot). See the README's review section.

### 2026-11-30, the lead's rulings on the review, and the pilot rerun

The owner was away and let the lead decide. Rulings:

- **Archive size stays over 1.5 million tokens.** New synthetic noise is added until it is. Not written yet: the
  pilot measured what it takes (below), and the full set waits for stage 1b.
- **Personal background.** Agent 4 (Claude Sonnet 5.5) writes personal chats, mail and notes in the chains' own chats
  and from the chains' own senders, plus chats, senders and domains of its own. The pilot uses 250 work records from
  the corpus and 250 personal ones. Every note, chain or not, is named by its first words. Every record with only a
  date gets its hour from the corpus's hours of its kind.
- **Shape checks.** No chat, chat kind, author, sender or sender domain may hold a majority of chain and look-alike
  records. Chain lengths (as a share of their kind's median) and hours must pass a two-sample Kolmogorov-Smirnov test
  at 5% against the background. Every spelling variant of a value is checked for uniqueness. No person name may be
  a page on English Wikipedia. The stores are scanned for record ids and generator ids.
- **Lengths.** The first rebuild failed the length test: chain records were shorter, then too uniform. A writer agent
  lengthened 12 short chain records (no new names or values), and 12 look-alikes were set to shorter and longer
  lengths by the harness author. Agent 1's text is kept beside the edited one.
- **Owner address** is `maren.dovik@example.test`, not a `gmail.com` one. One personal name that is a Wikipedia page
  was renamed.
- **Memories**: `search memories` needing every word is a wcat bug being fixed. Natural questions stay; no keyword
  queries are added. The pilot result is reported as found.
- **Graphiti**: not run, subscription too slow (about 48 hours).
- **wcat**: stage 1 pins the first release on npm with the fixes to memory search, the note excerpt and the hints.
  The pilot rerun stays on 3.3.0, so it tests the harness and the data against the first pilot.
- **Classes**: each hit is classed by record and also by whether its visible text (title, excerpt) names its side's
  value. M2's memory hits and `search all` hits are classed apart, never merged.
- **Sessions** record the harness commit and a dirty flag, the wcat version, and the wcat launcher's own count of
  calls. Every attempt is kept (`attempt-N`); verdicts are reported for attempt 1. "Store unchanged" means no file of
  the store changed except wcat's run log (`share/wcat/runs/`), which wcat writes on every search.
- **Canary first**: the canaries ran before the rerun's sessions, with absolute paths and the `command`, `env` and
  `xargs` forms added.

### 2026-11-30, after the second review

- **Style checks**: per kind, the share of records that start lowercase, end with a period, hold a colon, or (for
  messages) name their own sender may differ between chain records and background by at most 40 points.
- **Nearby values**: no value or spelling variant, weekdays included, may appear in background records of a chain's
  own chats or from its own senders.
- **The export** escapes body lines starting "From " (`>From`), and parity parses the mbox, chats and notes per kind.
- **The data build, search stage and judge** record the harness commit and a dirty flag, like the sessions.
- **Every row** runs with TZ=UTC. The launcher logs `wcat-wirecat` too.
- **Before stage 1b**: the chain writer and agent 4 get one register brief (mixed case and punctuation, notes as lists
  and as sentences, no self-naming), the look-alikes keep their topic word, background states no owner fact on a
  chain topic, and wcat is mounted under neutral paths.
