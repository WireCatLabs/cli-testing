# OpenViking's evaluations

Checked 2026-11-29. Verified on the pinned README.

- Repository: [volcengine/OpenViking](https://github.com/volcengine/OpenViking)
- Benchmark README: [benchmark/README.md at 1e21e5396e](https://github.com/volcengine/OpenViking/blob/1e21e5396e/benchmark/README.md)

## What it measures

- **Agent runs, not retrieval with a fixed prompt.** Agents use OpenViking as their context store. The README reports
  accuracy of 80% to 83%, input tokens and latency per agent pipeline.
- **The run is not fully specified.** The README says: "The report does not pin every runtime parameter".

## Judge

- The README says the judge is lenient: it uses "more permissive LLM-judge criteria than routine evaluation ... Scores
  are not directly comparable". This is the clearest self-disclosure of a lenient judge we found. Few vendors write it
  down.

## What we took from it

- **A rival's own numbers come with its own judge, so we do not compare them with ours.** We run rivals in our harness
  with our frozen judge.
- **OpenViking is a context database with its own verbs.** It has find, read, grep, ls and tree, and it builds model
  summaries at ingest. Running it at its best means its documented retrieval and its default embedding model, both
  named in the round config. Any deviation is reported on the result page, for example a smaller embedder or summaries
  in the wrong language.
- **An embedding service that is down must stop the run.** In one of our rounds, OpenViking's search failed with
  "Upstream model service unavailable" and the agent quietly switched to `ov grep`. The scores still looked plausible.
  Only a transcript scan found it, and the affected sessions were rerun. The check that prevents this is in
  [validation practices](validation-practices.md#contestant-health-and-configuration).
