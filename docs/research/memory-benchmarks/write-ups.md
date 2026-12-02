# How benchmark write-ups are structured

Ten well-known benchmark posts, read on 2026-12-02. For each we give how it opens, its order, how it handles caveats,
and one idea worth copying. Openings are quoted from the page text, shortened to the first one or two sentences. Use
this page when you write the post for a result page under `performance/`.

## The posts

| Post | Opens with | Order | Caveats | Worth copying |
|---|---|---|---|---|
| [OpenAI, Introducing SWE-bench Verified](https://openai.com/index/introducing-swe-bench-verified/) (2024-08-13) | the problem: "As part of our Preparedness Framework, OpenAI develops a range of metrics to track, evaluate, and forecast models' abilities to act autonomously." | background, approach, annotation results, performance by difficulty, limitations, data | inline and a "Discussion & Limitations" section | split the score by difficulty to show the gain is not an artifact |
| [Letta, Is a Filesystem All You Need?](https://www.letta.com/blog/benchmarking-ai-agent-memory) (2025-08-12) | a brief box with the number: "Letta agents running on gpt-4o-mini achieve 74.0% accuracy on LoCoMo by simply storing conversation histories in files…" | memory for agents, earlier attempts, the run, why it works, how to evaluate properly | light, scattered | the dumb strong baseline in the headline |
| [Letta Leaderboard](https://www.letta.com/blog/letta-leaderboard) (2025-05-29) | an announcement of what it evaluates | one section per memory operation, results, takeaways | almost none | one example question per task |
| [Zep, Is Mem0 Really SOTA?](https://www.getzep.com/blog/lies-damn-lies-statistics-is-mem0-really-sota-in-agent-memory/) (2025-05-06, updated 2026-06-03) | the dispute: "Mem0 recently published research claiming to be the State-of-the-Art in Agent Memory, besting Zep." | result, flaws of the benchmark, flaws of the rival's setup, preferred benchmark | ± per number, a latency note, a correction box | caption who measured each number, and correct in the open |
| [Mem0 research page](https://mem0.ai/research) (no date) | claims and stat tiles | tiles, tabs, FAQ | none | a counterexample: with no setup or caveats it reads as marketing |
| [LongMemEval project page](https://xiaowu0162.github.io/long-mem-eval/) (2024-10) | "We introduce LongMemEval, a comprehensive, challenging, and scalable benchmark for testing the long-term memory of chat assistants." | highlights, construction, "it is challenging", four numbered findings | in the paper | example questions before results; one finding, one number, one chart |
| [Anthropic, Raising the bar on SWE-bench Verified](https://www.anthropic.com/research/swe-bench-sonnet) (2025-01-06) | the number: "Our latest model, the upgraded Claude 3.5 Sonnet, achieved 49% on SWE-bench Verified…" | the agent (full prompt and tools), results table, an annotated transcript, challenges | a "Challenges" section | print the exact prompt and walk through one session |
| [METR, Measuring AI Ability to Complete Long Tasks](https://metr.org/blog/2025-03-19-measuring-ai-ability-to-complete-long-tasks/) (2025-03-19) | method, result, meaning: "We propose measuring AI performance in terms of the length of tasks AI agents can complete. We show that this metric has been consistently exponentially increasing…" | a story, each step with its chart | given in numbers ("off by a factor of 10x … around 2 years"), a 95% interval in the first caption | say how wrong we could be, in numbers |
| [Carlini, My benchmark for large language models](https://nicholas.carlini.com/writing/2024/my-benchmark-for-large-language-models.html) (2024-02-19) | "I've just released a new benchmark for large language models on my GitHub." | intro, "Just The Results", motivation, design, examples | early, plainly: "This is not an academic benchmark." | every result cell links to its transcript |
| [Aider, polyglot leaderboard](https://aider.chat/2024/12/21/polyglot.html) (2024-12-21) | the winner: "OpenAI's new o1 model with "high" reasoning effort gets the top score on the new aider polyglot leaderboard…" | chart, benchmark, motivation, design, results | "a snapshot of results at the time of publication" | a reproduce command in every results row |

## What the good ones share

- **The opening makes three moves, and a number appears within the first screen.** METR does it best: what is
  measured, the result with its number, what it means.
- **Scope comes early:** which benchmark, which model, how big, and that it is a snapshot.
- **The usual order:**
  1. headline;
  2. why existing measures fall short;
  3. what was run;
  4. setup detailed enough to rerun;
  5. results;
  6. one breakdown by slice;
  7. an example session;
  8. limitations;
  9. links.
- **Cost or latency sits next to accuracy.** Letta Leaderboard, Aider, Zep and Mem0 all do this.
- **Error bars are rare.** Only METR and Zep show them, so a post that shows them stands out.
- **Caveats come in two layers.** Short notes sit next to the number they qualify, and a named section near the end
  holds the rest. Posts without caveats read as marketing.
- **Vendor posts about memory are adversarial.** A post that runs rivals must say how each was configured, against its
  own docs, and what is not at its best.

## A template for a WireCat benchmark post

1. **Two or three sentences of framing.** Why compare these tools, and the one question the test answers, with its
   budget and scope.
2. **The key results as bullets.** Each has its number and spread, and an inline caveat where one belongs.
3. **What was compared.** Each contestant with its version and setup, the ceiling row and the controls, and the
   prompt quoted in full.
4. **How an answer is scored.**
5. **The data,** with one example question per type.
6. **How the test itself was checked:** data checks, controls, judges, calibration, reviews and runs.
7. **Setup table:** build time, cost, size, where models run.
8. **Results table, a cost and accuracy chart, and one paired comparison or standard error.**
9. **Results by question type.**
10. **One session walked through.**
11. **How the systems differ.**
12. **Conclusions and what was not measured.**
13. **Links:** the result page, the transcripts and a command to rerun.

Posts follow the voice rules in cli-private's `community/VOICE.md`, and the result page they repeat follows the
[runbook](../../dev/BENCHMARK-RUNBOOK.md#4-before-a-number-leaves-the-run-folder).
