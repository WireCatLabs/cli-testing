# Running a benchmark round

The order of work for any benchmark or comparison of agents, memory systems or search: what to settle before data,
how to scale, what to check before a number leaves the run folder. [AGENT-TESTS.md](AGENT-TESTS.md) covers how to
write questions and data for an agent test. This page covers how to run the round. Read both before you design one.
The public benchmarks these rules learn from, and how each checks itself, are in
[docs/research/memory-benchmarks](../research/memory-benchmarks/README.md).

Tick the lists in [BENCHMARK-CHECKLISTS.md](BENCHMARK-CHECKLISTS.md) at each step, and follow its
[deviation procedure](BENCHMARK-CHECKLISTS.md#when-a-gate-or-an-expectation-trips) when a check trips. Brief
every agent of the round from [BENCHMARK-PROMPTS.md](BENCHMARK-PROMPTS.md). What other benchmarks do to check themselves, and
what we adopted, is in [practices from other benchmarks](BENCHMARK-CHECKLISTS.md#practices-from-other-benchmarks-adopted-for-10x-or-rejected).

## Before you start a round

Tick every line before the first session. Each links to the rule and its reason.

- [ ] The order is design, independent review, show the owner, then run. Nothing is built over pilot size before
  that ([stages](#3-pilot-then-review-then-scale)).
- [ ] Each contestant is the current product, not deprecated, pinned and frozen from stage 1
  ([as it ships](#1-before-any-data)).
- [ ] The contestant's output, skill and help are audited, and the tool is fixed first ([audit](#1-before-any-data)).
- [ ] The shared prompt is the task plus one line on the memory. No search procedure ([prompt](#1-before-any-data)).
- [ ] Each contestant sees only its own store, with fresh state per session ([environment](#1-before-any-data)).
- [ ] The archive size is known in records and tokens, against the agent's context
  ([size](AGENT-TESTS.md#data)).
- [ ] The data checks run as code and pass ([data checks](AGENT-TESTS.md#data)).
- [ ] Memory calls are counted from the transcript, and a canary session tried every bypass
  ([counting](AGENT-TESTS.md#scoring), [canary](#3-pilot-then-review-then-scale)).
- [ ] The pilot transcript shows the skill reached the agent ([skill](#3-pilot-then-review-then-scale)).
- [ ] Every contestant's store passed coverage and volume, and its pilot passed its checks and has a GO review
  ([setup gates](#setup-gates-a-broken-setup-is-never-scored)).
- [ ] Spend is counted from the agent's usage without counting the cache twice ([spend](#2-price-and-place-it)).

## Why this page exists

The full-use round of the memory trials (2026-11-28) ran 150+ sessions at 1×, built 10× and 100× stores and spent about
$12 before an independent review found that the test favoured WireCat memo and handicapped its rivals. Everything at 1×
had to be rerun. The earlier rules-trial round measured memo on a non-default embedding model and with the wrong binary.
The design of the next round (2026-11-29) and its review found more: a search procedure in the prompt, an archive
small enough to read whole, a call count that a pipe could escape and a skill that never reached the agent. Each rule
below names the mistake it prevents.

## 1. Before any data

- **Write the decision the round feeds and the smallest design that answers it.** One size, the real rivals, one agent.
  More sizes, a second agent, more contestants come after the first result, each as its own stage with its own
  question. (The full-use round planned 6 contestants × 3 sizes × 2 agents at once.)
- **Rivals are tools people use.** For agent memory: facts kept in Markdown (Memory Bank, the agent's own notes),
  embedding memories (Mem0, OpenViking, Hindsight, Honcho), other CLIs and MCP servers. A raw export searched with
  grep or rg is the **ceiling row**: label it "ceiling, not a tool people use", never rank it, and never call a gap to
  it a loss.
- **Each contestant as it ships.** Check against its own docs and code, and write it into the round config:
  - The current product: run `npm view <package> deprecated` before you pick it (memo was deprecated in favour of
    wcat, so a round on memo measured a product nobody should install).
  - The product's default model for the version under test (memo ran on e5-small while its default was
    EmbeddingGemma).
  - The pinned install, never a binary from `PATH` (a global memo 0.156.0 built a store that 0.154.0 could not read).
    The versions are frozen from stage 1. A later release is a new row and an amendment, never a silent swap,
    because a tool tuned during the round is tuned to its questions.
  - Its documented retrieval: reranker, browse and read commands, filters (OpenViking first got only top-k search).
  - Its native ingestion: memo reads chats, mail, meetings and documents as their own kinds, linked to projects.
    Feeding everything as notes in one folder tests one feature, not the product.
  - Records fed in date order, as the user's data arrives. Do not expect a memory to settle conflicts when a record
    is added: Mem0's add is "ADD-only; memories accumulate", hosted and open source
    ([Mem0 docs, Add memory](https://docs.mem0.ai/core-concepts/memory-operations/add), read 2026-11-30).
- **Audit each contestant's output, skill and help before the round, and fix the tool first.** Measure the size of
  one search result, repeated lines, junk fields and hints that push the agent to more calls. wcat printed
  `# more: raise --limit` after every search, so agents asked for `--limit` 50 and 100 and read pages they did not
  need. The skill is small and gives details step by step, and `--help` does not print every command at once. Write
  pass or fail thresholds, and fill the same table for every rival. A flaw found here is fixed and released before
  stage 1, not explained after the result.
- **The shared prompt is the task, with no search procedure.** It holds the task and one line on which memory exists
  and where its own instructions are. No "search each value separately", no "one search is not enough", no "verify
  with another search". The full-use round put a six-step procedure in the prompt, and agents made 15 to 27 tool
  calls per session ([full-use round](../../performance/agents/full-use-round/README.md#cost-and-retrieval)). That
  measures the procedure, not the memory. A heavy procedure is a separate test with its own label, never ranked with
  the normal one.
- **The same environment for everyone.** Diff the environment, mounts and prompt per contestant and justify every
  difference in the round config:
  - One `TZ` for all (memo-full got `Europe/Moscow`, which was a key answer, and memo printed it in every search).
  - A contestant sees only its own store. No raw export or source folder, and only the ceiling row gets the raw
    export (memo-full could read the revoked folder, so it could answer from files no memory held).
  - A fresh copy of the agent's home, state and cache for every session, so one session cannot learn from another
    (Hermes shared terminal logs across contestants).
  - The store's database read-only, so a session cannot change what the next one finds.
  - No generator ids in any identifier a contestant can see: file names, message ids, Message-IDs.
- **Freeze the judge before data.** Commit the judge prompt, one source rule for every contestant, masked tool
  references in the sheets, and a second judge from another model family. (The first judge invented a "kind of place"
  rule mid-scoring and applied it unevenly.)
- **Pre-register** hypotheses with a numerator, a denominator and a threshold that can fail, the gates, the primary
  metric and the decision for each outcome. A change after data is an amendment in the round config, written and
  committed before the rerun it allows.

## 2. Price and place it

- **Estimate cost and time per stage before it starts**, from a measured session where one exists. Tell the owner the
  total before the first paid call. A stage over $10, or a total over the round's cap, needs the owner's yes.
- **Count spend from the agent's own usage, and count the cache once.** Hermes `input_tokens` already includes cache
  reads and writes. Never add the cache to it again. Price only the uncached part at the uncached rate. An earlier
  version of the full-use page added the cache twice
  ([measurement changes](../../performance/agents/full-use-round/README.md#measurement-changes-after-the-data-came-in)).
- **Never pay for a stage whose data may still change.** Paid builds wait for the free stages in
  [section 3](#3-pilot-then-review-then-scale). (A $9 OpenViking ingest at 10× was thrown away when the review changed
  the noise.)
- **Subscriptions are shared with the owner.** A benchmark on the owner's Codex or Claude subscription uses up his
  own limit. Ask him which subscription or API key a stage may use. Plan for a refusal: Codex first, with a hand-over
  to the API on HTTP 429. Record the provider on every row, and compare wall time only within one provider.
- **Disk.** Every output under `/home`. Check `df -h / /home` before a build. The scheduler pauses when `/` is under
  2 GB (`/` reached 0 B twice in one day: commands lose their output and sessions fail).

## 3. Pilot, then review, then scale

1. **Design, independent review, show the owner, then run.** No store is built over pilot size and no full run starts
   before the owner has seen the reviewed design. A design flaw found after the runs costs the whole round.
2. **Admission gates by score, not only mechanics.** An answer-key agent must score full marks, a no-memory agent must
   score low. The scheduler checks the scores, not just "the session completed".
3. **Input parity before the first session.** A script compares, record by record, what each contestant's store
   holds against the dataset, and hashes the system prompt and tool list each contestant's agent receives. The only
   allowed differences are the tool line and the product's own skill or instruction block. In the full-use round a
   store without document authors and a curation prompt that covered one project of three went unnoticed until a
   review after the full run, and the run was thrown away.
4. **Prove the skill reaches the agent.** In a pilot transcript of the "with skill" variant the skill must be listed or
   loaded. For Hermes this means its skills tools are on. If it is not there, the "with skill" and "no skill" variants
   are the same test.
5. **A canary session before stage 1.** A scripted session tries every way around the memory-call count on every row
   and asserts each is counted as the rules say: a shell builtin read, an absolute path, two commands on one line, a
   loop, a pipe into `head` or `awk`, `sqlite3` on the store, and a launcher that starts another binary. The counting
   rule is in [AGENT-TESTS.md](AGENT-TESTS.md#scoring).
6. **Stages of 2, 5 and 15 questions, on the free rows first.** Stage 1, the pilot, is 2 questions per contestant.
   Pick the hard ones: a question about who wrote something and when, and a rule with an old or cancelled version.
   Easy sessions pass on a broken setup. Each stage has go and no-go checks written before it runs, and the next stage
   starts only when a review file says go. Rivals that cost money to build join only after the free rows pass all
   three stages and the data is frozen.
7. **Provider limits before the stage.** Check the subscription's remaining quota and its reset time before a stage
   starts, and price the API fallback. An agent may cache "quota exhausted" in its own sign-in file and stop calling
   the provider even after the plan changes (Hermes `auth.json`, `last_status`).
8. **Independent review** by an agent that did not build the round, given the code and the data, not a summary:
   - the harness diff since the last reviewed commit;
   - the environment, mount and prompt diff per contestant;
   - the pilot transcripts: tools used, refused commands, empty results, anything the contestant should not have seen;
   - leakage: answer keys, hidden tests, generator ids.
9. **A trip stops the batch.** A gate or an expectation out of its band follows the
   [deviation procedure](BENCHMARK-CHECKLISTS.md#when-a-gate-or-an-expectation-trips) before anything else runs.
10. **Fix, rerun the pilot, review the fix.** Only then run the full stage. A harness fix later means rerunning the
   contestants it touches, with both rows kept.

## Setup gates: a broken setup is never scored

Hard rules, enforced by the harness (wcatbench `pipeline/setup_gates.py`). A review or a person cannot wave them
through. In memory-r2 the Memory Bank store held 0 of 31 answer values. Its go review predicted about 0, and still
93 sessions ran and were published as 1.3 of 31.

1. **Store coverage before any session.** For each answerable key, the values its evidence records hold must be in
   what the contestant stores, read from the store itself: its database, files, memories list or graph, never what
   the build sent. The bar is 90% of the answerable keys unless the round sets another. Below it, the stage stops.
   The raw export must score 100% and a store known to be empty must score 0, or the check itself is broken.
2. **Volume.** The stored text is compared with the corpus, in a range set per contestant. An empty or tiny store
   stops the stage.
3. **Pilot checks before the full stage.** The pilot (2 questions per contestant) must not answer every answerable
   question "not found", must get at least one right, and must stay within bounds on refused calls, one error
   repeated in a session, sessions with tool errors, sessions over the stop, help reads that outnumber memory calls,
   and memory calls that print nothing.
4. **A pilot review per contestant.** `PILOT-REVIEW.md` beside the pilot names its reviewer, cites the pilot's run id
   and says `GO` for each contestant. A contestant whose automatic checks failed needs `GO exception: <reason>`.
5. **Waivers are written, never implied.** A waiver names the gate and its reason in the round's gate file, and the
   stage report repeats it. Control rows (no memory, the answer key) are waived this way.
6. **Held-out sets show totals only.** The check runs inside the harness and prints counts, never which key missed.

## 4. Before a number leaves the run folder

- Tick [Report and publication](BENCHMARK-CHECKLISTS.md#6-report-and-publication): each number carries a stamp
  with its run id, and the provenance check passes.
- Recount every table with a committed script from the per-check rows, and have the reviewer recompute 3 headline
  numbers by hand.
- Read 2 transcripts per contestant after blind scoring, against the scores.
- Every number names its size, its denominator, its agent and provider, and one run or many. A difference of 1 or 2
  items is a tie unless the pre-registered noise rule says otherwise.
- Every deviation from "each at its best" is named on the page.
- A post repeats only what the page states. Harness mistakes and set-aside sessions go into the page's technical
  notes, not into its headline tables or the post, unless they change a result.

## 5. Reporting to the owner

- Lead with the result and its scope, then the cost and time spent and left.
- One decision per question, with a price and a time for each option.
- Say what went wrong in plain words, at the moment it is found.
