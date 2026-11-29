# Running a benchmark round

The order of work for any benchmark or comparison of agents, memory systems or search: what to settle before data,
how to scale, what to check before a number leaves the run folder. [AGENT-TESTS.md](AGENT-TESTS.md) covers how to
write questions and data for an agent test; this page covers how to run the round. Read both before you design one.

## Why this page exists

The full-use round of the memory trials (2026-11-28) ran 150+ sessions at 1×, built 10× and 100× stores and spent about
$12 before an independent review found that the test favoured WireCat memo and handicapped its rivals. Everything at 1×
had to be rerun. The earlier rules-trial round measured memo on a non-default embedding model and with the wrong binary.
Each rule below names the mistake it prevents.

## 1. Before any data

- **Write the decision the round feeds and the smallest design that answers it.** One size, the real rivals, one agent.
  More sizes, a second agent, more contestants come after the first result, each as its own stage with its own
  question. (The full-use round planned 6 contestants × 3 sizes × 2 agents at once.)
- **Rivals are tools people use.** For agent memory: facts kept in Markdown (Memory Bank, the agent's own notes),
  embedding memories (Mem0, OpenViking, Hindsight, Honcho), other CLIs and MCP servers. A raw export searched with
  grep or rg is the **ceiling row**: label it "ceiling, not a tool people use", never rank it, and never call a gap to
  it a loss.
- **Each contestant as it ships.** Check against its own docs and code, and write it into the round config:
  - the product's default model for the version under test (memo ran on e5-small while its default was
    EmbeddingGemma);
  - the pinned install, never a binary from `PATH` (a global memo 0.156.0 built a store that 0.154.0 could not read);
  - its documented retrieval: reranker, browse and read commands, filters (OpenViking first got only top-k search);
  - its native ingestion: memo reads chats, mail, meetings and documents as their own kinds, linked to projects;
    feeding everything as notes in one folder tests one feature, not the product;
  - records fed in date order (Mem0 settles conflicts when a record is added).
- **The same environment for everyone.** Diff the environment, mounts and prompt per contestant and justify every
  difference in the round config:
  - one `TZ` for all (memo-full got `Europe/Moscow`, which was a key answer, and memo printed it in every search);
  - a contestant mounts only its own store, never the raw sources (memo-full could read the revoked folder);
  - a fresh agent cache per session (Hermes shared terminal logs across contestants);
  - no generator ids in any identifier a contestant can see: file names, message ids, Message-IDs.
- **Freeze the judge before data.** Commit the judge prompt, one source rule for every contestant, masked tool
  references in the sheets, and a second judge from another model family. (The first judge invented a "kind of place"
  rule mid-scoring and applied it unevenly.)
- **Pre-register** hypotheses with a numerator, a denominator and a threshold that can fail, the gates, the primary
  metric and the decision for each outcome. A change after data is an amendment in the round config, written and
  committed before the rerun it allows.

## 2. Price and place it

- **Estimate cost and time per stage before it starts**, from a measured session where one exists. Tell the owner the
  total before the first paid call. A stage over $10, or a total over the round's cap, needs the owner's yes.
- **Never pay for a stage whose data may still change.** Build bigger sizes only after the review of the smallest one
  passes. (A $9 OpenViking ingest at 10× was thrown away when the review changed the noise.)
- **Subscriptions are shared with the owner.** A benchmark on the owner's Codex or Claude subscription uses up his
  own limit. Ask him which subscription or API key a stage may use. Plan for a refusal: Codex first, with a hand-over
  to the API on HTTP 429. Record the provider on every row, and compare wall time only within one provider.
- **Disk.** Every output under `/home`. Check `df -h / /home` before a build. The scheduler pauses when `/` is under
  2 GB (`/` reached 0 B twice in one day: commands lose their output and sessions fail).

## 3. Pilot, then review, then scale

1. **Admission gates by score, not only mechanics.** An answer-key agent must score full marks, a no-memory agent must
   score low. The scheduler checks the scores, not just "the session completed".
2. **Input parity before the first session.** A script compares, record by record, what each contestant's store
   holds against the dataset, and hashes the system prompt and tool list each contestant's agent receives. The only
   allowed differences are the tool line and the product's own skill or instruction block. In the full-use round a
   store without document authors and a curation prompt that covered one project of three went unnoticed until a
   review after the full run, and the run was thrown away.
3. **Pilot:** 2 sessions per contestant, one coding task and one question. Pick the hard ones: a question about who
   wrote something and when, and a rule with an old or cancelled version. Easy sessions pass on a broken setup.
4. **Provider limits before the stage.** Check the subscription's remaining quota and its reset time before a stage
   starts, and price the API fallback. An agent may cache "quota exhausted" in its own sign-in file and stop calling
   the provider even after the plan changes (Hermes `auth.json`, `last_status`).
5. **Independent review** by an agent that did not build the round, given the code and the data, not a summary:
   - the harness diff since the last reviewed commit;
   - the environment, mount and prompt diff per contestant;
   - the pilot transcripts: tools used, refused commands, empty results, anything the contestant should not have seen;
   - leakage: answer keys, hidden tests, generator ids.
6. **Fix, rerun the pilot, review the fix.** Only then run the full stage. A harness fix later means rerunning the
   contestants it touches, with both rows kept.

## 4. Before a number leaves the run folder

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
