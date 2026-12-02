# Agent memory benchmarks: a reference

What the public benchmarks and vendor evaluations of agent memory measure, how they check themselves, and what went
wrong with them in public. We keep it so a WireCat benchmark round can borrow what works and avoid known traps. Every
round follows [BENCHMARK-RUNBOOK.md](../../dev/BENCHMARK-RUNBOOK.md) and [AGENT-TESTS.md](../../dev/AGENT-TESTS.md).
This folder is the background those rules come from.

Facts were checked on the date given on each page, mostly 2026-11-29 and 2026-12-02.

Labels:

- **verified**: read in the primary source, such as a paper, a repository file, a dataset file or official docs.
- **secondary**: seen only in a search snippet or a third-party page.
- **inferred**: our reasoning from verified facts.
- **opinion**: a vendor or personal blog. A claim, not a fact.

## Pages

Benchmarks:

- [LongMemEval](longmemeval.md): 500 questions over chat histories of about 115k or 1.5M tokens. It has per-type judge
  prompts and a date on every question.
- [LoCoMo](locomo.md): 10 long two-person dialogues and 1,986 questions. It is the most quoted set, and its answer key
  is known to be wrong in places.
- [MemoryAgentBench](memoryagentbench.md): four competencies, with chunks fed to the agent turn by turn. It has a
  no-history control.
- [BEAM](beam.md): conversations of 128k to 10M tokens, scored by nuggets (small atomic facts).
- [LifeBench](lifebench.md): one synthetic year of phone data per user. It is the closest public set to a personal
  archive.
- [Newer benchmarks (2026)](newer-2026.md): call budgets, several judges, facts written before the text, and the
  "memory tax".

Vendor evaluations:

- [Mem0](mem0.md): the paper, the public harness with a lenient judge, and the disputes.
- [Zep](zep.md): the paper, the rebuttal of Mem0, and its own corrected number.
- [Letta](letta.md): the filesystem baseline, the Letta Leaderboard and FrontierMemory.
- [OpenViking](openviking.md): agent runs with a more permissive judge, which it says itself.
- [Supermemory MemoryBench](supermemory-memorybench.md): a harness that saves each stage and reports latency and tokens.

Practice:

- [Validation practices](validation-practices.md): how benchmarks and agent evals check themselves, what we adopted and
  why, and what we still lack.
- [How benchmark write-ups are structured](write-ups.md): ten well-known posts, their openings and order, and what to
  copy.

## Comparison

| | Data | Size | Question types | Scoring | Self-checks | Runs |
|---|---|---|---|---|---|---|
| [LongMemEval](longmemeval.md) | user–assistant chats, generated and human-edited | S about 115k tokens, M about 1.5M, 500 questions | 6 question types plus 30 abstention | GPT-4o judge, one prompt per type, 97–98% agreement with experts | expert rewrite of all questions, oracle set, `question_date` | 1 |
| [LoCoMo](locomo.md) | two-agent dialogues, about 15% of turns human-edited | 10 dialogues released, about 26k tokens each, 1,986 questions | single-hop, multi-hop, temporal, open-domain, adversarial | F1 in the paper; LLM judges in later harnesses | human edit of turns | 1 |
| [MemoryAgentBench](memoryagentbench.md) | existing long-context sets cut into chunks, plus new sets | 103k to 1.44M tokens per context | retrieval, test-time learning, long-range understanding, conflict resolution | per dataset; GPT-4o judge where needed | no-history control below 4% | 1 |
| [BEAM](beam.md) | generated conversations from a chronological plan | 128k, 500k, 1M, 10M tokens; 2,000 questions | 10 abilities, abstention to temporal | nuggets 0 / 0.5 / 1, Kendall tau for ordering | every probe validated by a human | 1 |
| [LifeBench](lifebench.md) | one synthetic year per user: calls, SMS, calendar, notes, chats, health | 10 users, about 13k entries and 3.66M tokens each | extraction, multi-hop, temporal and update, non-declarative, unanswerable | LLM judge after retrieval | proposer and checker agents during generation | 1 |
| [2605.07313](newer-2026.md#call-budget-260507313) | whole conversations as noise | 4.2k to 1.03M tokens | QA | gpt-4o-mini judge | Pass@B with a call budget | 1 |
| [Mem0 paper](mem0.md) | LoCoMo | as LoCoMo, adversarial dropped | as LoCoMo | lenient LLM judge | none of its own | 10, mean ± sd |
| [Zep paper](zep.md) | DMR and LongMemEval | DMR about 60 messages per conversation | single fact (DMR), LongMemEval types | LongMemEval prompts | none of its own | not stated |
| [Letta filesystem](letta.md) | LoCoMo | as LoCoMo | as LoCoMo | LoCoMo judge | none | 1 |
| [Letta Leaderboard](letta.md) | fictional facts | small | memory read, write, update | GPT-4.1, SimpleQA style | fictional data against contamination | 1 |

## What to take from all of it

These conclusions are ours (inferred), from the pages above.

- Most published numbers come from retrieval plus one fixed answer prompt, not an agent with tools. Agent setups with
  a call budget are rare.
- The answer key and the judge are the weakest parts. LoCoMo's key is about 6% wrong, and a lenient judge accepts most
  vague wrong answers. A strict judge rejects good answers. Test the judge in both directions with planted answers.
- Every public fight between memory vendors is about how a rival was configured. Run each rival as it ships, publish
  the config, and ask its maintainers before the run.
- A set that fits in the context window does not test memory. Full context beat Mem0 on Mem0's own LoCoMo run.
- Report cost (tokens, latency, build time) next to accuracy, and run more than once.
