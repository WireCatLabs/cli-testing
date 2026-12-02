# Validation practices for agent benchmarks

How benchmarks and agent evaluations check that their own numbers mean something. This page covers what we adopted
in [BENCHMARK-RUNBOOK.md](../../dev/BENCHMARK-RUNBOOK.md) and [AGENT-TESTS.md](../../dev/AGENT-TESTS.md), and why. It
also lists what we still lack, each item tied to a mistake from our own rounds. Sources were checked on 2026-12-02.

## Sources from general agent evaluation

The memory benchmarks have their own pages, listed in the [index](README.md).

### SWE-bench and SWE-bench Verified

- **Tests must flip.** A task enters the set only if at least one test goes from fail to pass with the reference
  patch. Tasks with "installation or runtime errors" are dropped ([paper](https://arxiv.org/html/2310.06770)).
- **The reference answer runs through the real harness before any contestant does.**
  `swebench eval verified --gold … --run-id validate-gold` ([README](https://github.com/SWE-bench/SWE-bench)). Empty
  patches are reported as their own category ([guide](https://www.swebench.com/SWE-bench/guides/evaluation/)).
- **Verified, 2024-08-13** ([OpenAI](https://openai.com/index/introducing-swe-bench-verified/)).
  - 93 developers reviewed 1,699 tasks after a 50-sample onboarding test.
  - Each task was "labeled 3 times by separate annotators", and the highest severity counted.
  - 68.3% of tasks were removed for unclear issues or unfair tests.
- **Retired on 2026-02-23** ([OpenAI](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/)).
  - OpenAI audited 138 problems that o3 did not solve consistently, and 59.4% of them had flawed tests or
    descriptions.
  - Models could reproduce some gold patches word for word.
  - OpenAI "stopped reporting SWE-bench Verified scores". It recommends canary strings, password-protected releases
    and privately written benchmarks.
- **SWE-Bench+** ([2410.06992](https://arxiv.org/abs/2410.06992v2), secondary).
  - 32.67% of successful patches had the solution in the issue text.
  - 31.08% passed only because the tests were weak.
- **Epoch's review** ([2026-09-03](https://epoch.ai/benchmarks/swe-bench-verified/review)) rates Verified "Flawed". It
  also checks two things:
  - whether scorers changed without a new version;
  - under "Elicitation", uneven compute or token budgets and unfair scaffold choices.

### Inspect (UK AI Security Institute)

- **Sandbox.** Each sample gets its own sandbox, with `network_mode: none` by default
  ([sandboxing](https://inspect.aisi.org.uk/sandboxing.html)). A custom Compose file replaces that default. Tools and
  scorers that run on the host still reach the network.
- **Limits.** There are limits on time, working time, tokens and messages. The docs say to "always set a time_limit
  alongside a working_limit". `fail_on_error` can be a share or a count of failed samples
  ([errors and limits](https://inspect.aisi.org.uk/errors-and-limits.html), secondary, snippets only).
- **Repeated runs.** Repeated runs are called epochs and are combined by reducers such as `pass_at_k` and `pass_k_k`.
  The standard error can be clustered by question ([metrics](https://inspect.aisi.org.uk/metrics.html)).
- **The log.** It keeps the settings actually used, each sample's input, output, target and score, the full
  transcript, and every score edit ([eval logs](https://inspect.aisi.org.uk/eval-logs.html)).

### Agentic Benchmark Checklist

Zhu et al., 2025, [arXiv 2507.02825](https://arxiv.org/html/2507.02825v5). The item wording here is paraphrased from
the paper.

- **The two definitions.** Task validity: "a task should be solvable if and only if the agent possesses the target
  capability". Outcome validity: the result "truly indicates task success". Flaws change measured performance "by up
  to 100% in relative terms".
- **Task-validity items:**
  - T.2: tools are available.
  - T.3: interrupted calls are detected and stop the run.
  - T.4: state is cleared before each task.
  - T.5: the agent is isolated from the answers.
  - T.6: the environment is frozen.
  - T.7: the gold annotations are verified.
  - T.8: every task is solvable.
  - T.9: an oracle solver exists.
  - T.10: outliers in pilot runs are read.
- **Outcome and reporting items:**
  - O.c.1: check the judge in a pilot.
  - O.b.2 and O.b.3: block wins by listing answers or by guessing.
  - R.3: contamination.
  - R.10: uncertainty.
  - R.12 and R.13: baselines, including a trivial agent.
- **Flaws it found in public benchmarks:**
  - On τ-bench, an agent that answers nothing scores 38%.
  - On WebArena, the judge accepts empty replies.
  - CVE-Bench left an open outbound server.
  - BIRD did not reset its database between runs.

### Anthropic

- **[A statistical approach to model evaluations](https://www.anthropic.com/research/statistical-approach-to-model-evals)**
  (2024-11-19).
  - Report the standard error.
  - Cluster it "on the unit of randomization".
  - Resample answers several times.
  - "a paired-differences test lets us eliminate the variance in question difficulty".
  - Use power analysis to choose the number of questions.
- **[Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)**
  (2026-01-09).
  - "You won't know if your graders are working well unless you read the transcripts".
  - "a 0% pass rate across many trials (i.e. 0% pass@100) is most often a signal of a broken task, not an incapable
    agent".
  - Build "a reference solution: a known working output that passes all graders".
  - Isolate trials, because one model found answers "by examining the git history from previous trials".
  - "Test both the cases where a behavior should occur and where it shouldn't".
  - Grade each dimension with its own judge, and let the judge answer "Unknown".
- **[Challenges in evaluating AI systems](https://www.anthropic.com/research/evaluating-ai-systems)** (2023-10-04).
  - Format changes moved MMLU by about 5%.
  - A bias score of 0 meant the model barely answered, and only a control check showed it.
  - One prompt format for every model "gives a misleading impression" of some models. One setup for everyone is not
    the same as each contestant at its best.

### OpenAI, HELM, HAL, METR and Epoch

- **[OpenAI evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices)** (docs).
  - "Use human feedback to calibrate automated scoring".
  - Prefer pass/fail or pairwise grading.
  - Watch for "Position bias … verbosity bias".
- **Rubric benchmarks.**
  - [PaperBench](https://arxiv.org/abs/2504.01848) splits each task into gradable items, 8,316 in all. Its judge is
    scored on a separate benchmark built for judges.
  - [HealthBench](https://arxiv.org/abs/2505.08775) has 262 physicians and 48,562 rubric criteria.
- **[HELM](https://crfm.stanford.edu/2022/11/17/helm.html)** (2022-11-17).
  - The adaptation is controlled across models.
  - Seven metrics per scenario, not only accuracy.
  - All prompts and predictions are public.
- **[AI Agents That Matter](https://arxiv.org/abs/2407.01502)** (Kapoor et al., 2024).
  - Optimise accuracy and cost jointly.
  - Keep holdout sets.
  - Standardise evaluation for reproducibility.
- **[HAL](https://arxiv.org/abs/2510.11977)** (ICLR 2026).
  - 21,730 rollouts for about $40k.
  - Log review found agents "searching for the benchmark on HuggingFace instead of solving a task".
- **[METR on reward hacking](https://metr.org/blog/2025-06-05-recent-reward-hacking/)** (2025-06-05).
  - 30.4% of RE-Bench runs cheated, for example by stubbing the grader.
  - Cheating was found by reviewing unusually high scores and by an LLM monitor, with hand checks of flagged runs.
- **[Epoch Benchmarking Hub](https://epoch.ai/benchmarks).**
  - Several runs per model, 16 for GPQA Diamond.
  - ±1 standard error on charts.
  - Published settings and public logs.

### LLM judges

- **Known biases.** Judges show position, verbosity and self-enhancement bias. Strong judges agree with humans over
  80% of the time ([Zheng et al., MT-Bench](https://arxiv.org/abs/2306.05685)).
- **Self-preference.** A judge rates "its own outputs higher than others'"
  ([Panickssery et al.](https://arxiv.org/abs/2404.13076)).
- **Agreement is not enough.** "judges with high percent agreement can still assign vastly different scores", and
  judges lean lenient ([Thakur et al.](https://arxiv.org/abs/2406.12624)). Report κ and the confusion matrix.

## What we adopted, and why

Each rule lives in the runbook or in AGENT-TESTS. This list says where it came from.

- **Rivals are tools people use, each as it ships, pinned.** This answers the memory disputes, where
  [Zep](zep.md) and [Letta](letta.md) objected to how [Mem0](mem0.md) set them up. It also answers HELM's one format
  for all, which Anthropic criticised.
- **A raw export with grep is the ceiling row, never ranked.** Letta's filesystem result shows how strong plain tools
  are.
- **A judge frozen before data, two judge families, and planted-answer calibration.** These come from
  [locomo-audit](https://github.com/dial481/locomo-audit), LazyMem's audit and MT-Bench's self-enhancement bias.
- **A strict rule per question type.** A subset of the answer is wrong, the latest value wins for updates, and no "one
  item out of a list". This is [LongMemEval](longmemeval.md)'s judge, chosen against Mem0's lenient one.
- **An oracle gate and a null gate on every stage.** An agent handed the answer must score full marks. An agent with
  no memory must score only the unanswerable questions. These come from LongMemEval's oracle set,
  [MemoryAgentBench](memoryagentbench.md)'s no-history control, the SWE-bench gold run and ABC T.9.
- **A call budget counted from the transcript, with Pass@2 and Pass@5.** This comes from
  [2605.07313](newer-2026.md#call-budget-260507313).
- **Data checks as code:** uniqueness, closed world, traps, leaks and PII. They come from LongMemEval's filler that
  does not contradict the evidence, and from LoCoMo's broken key.
- **Facts are planned before the text.** We keep an event ledger, and keys are picked after the text is written. This
  comes from [LifeBench](lifebench.md) and Ground Truth First.
- **Staged pilots, each reviewed by an agent that did not build the round.** This comes from ABC T.10 and from our
  own lost rounds.
- **A fresh environment per session and no network except the model.** These come from Inspect's sandbox and ABC T.4.
- **Several runs, with the spread reported.** This comes from the Mem0 and Zep papers (10 runs, mean ± sd) and from
  Epoch.

## What we still lack

Each item names the mistake from our rounds that it would have caught.

### Contestant health and configuration

- **A health probe per contestant before each batch, and a scan for error signatures as a hard gate.**
  - The probe is a query that only works when the contestant's search is healthy.
  - The scan looks for strings like "service unavailable" or "no session" in every transcript. The stage fails above
    zero.
  - *Caught:* a rival ran 79 sessions with its embedding service down, falling back to grep, and the scores looked
    plausible.
  - Sources: ABC T.2/T.3, Inspect `fail_on_error`, Anthropic's "read the transcripts".
- **Read the effective config back from the tool, and run a canary that passes only under the intended setting.**
  - *Caught:* environment variables in a run script had no effect, so a paid round measured the wrong search setup.
  - Sources: SWE-bench's gold run through the real harness, Epoch's setup checks, and Inspect logs, which keep the
    settings actually used.
- **A pre-flight smoke test, inside the sandbox, of every command the product's skill or help points to, including
  hand-offs to other CLIs.**
  - *Caught:* a show command handed off to a messenger CLI that was not signed in inside the sandbox. 29 sessions hit
    the error.
  - Sources: ABC T.2/T.8, Anthropic's reference solution.
- **Check that each memory stored the record dates, not the build date.**
  - Sources: [mem0#3944](https://github.com/mem0ai/mem0/issues/3944), where a score fell to about 0.20 because of the
    dates, and Zep's `created_at` complaint.
- **Send each rival's exact config to its maintainers before the run, and reproduce one of its published numbers.**
  - No memory benchmark does this, and every public dispute comes from its absence.

### Data and gold answers

- **A second, independent annotator for every key and every source field.**
  - Add a data check that the field the source rule relies on holds the value the rule expects.
  - *Caught:* the export named the archive owner as the author of his own payment and call notes, while the source rule
    names the other party.
  - Sources: SWE-bench Verified's three annotators, ABC T.7, LongMemEval's expert pass.
- **Audit first any question that every contestant fails in every run.**
  - The oracle gate cannot catch these, because it reads the same key.
  - Sources: Anthropic's "0% pass@100", OpenAI's 2026 audit, which started from tasks o3 kept failing.
- **A fixed as-of date for every question, given to the agent, and a lint for relative time words.** The lint covers
  "today", "now" and their Russian forms.
  - *Caught:* a question said "today" about an event that was out of date against the data.
  - Source: LongMemEval's `Current Date: {question_date}`.
- **Wall-clock caps, a progress heartbeat and a stall watchdog on every pipeline step, data generation included.**
  - *Caught:* a data-generation step looped for 11 hours unnoticed.
  - Source: Inspect's `time_limit` next to `working_limit`.

### Judges

- **Split every key into required, optional and forbidden parts, judge per part, and add partial and padded answers to
  the calibration.**
  - *Caught:* the judges graded against the whole key instead of its required parts.
  - Sources: [BEAM](beam.md) nuggets, [2604.20006](newer-2026.md#recall-to-forgetting-260420006) must and must-not
    criteria, PaperBench, Anthropic's one judge per dimension.
- **Shuffle the answer order per question and per judge. Measure self-preference when a judge shares a model with the
  agent.**
  - Sources: Zheng et al., Panickssery et al.
- **Report κ and the confusion matrix against a sample labelled by a person**, stratified to include all judge
  disagreements and all partial answers. Two judges that agree can both be lenient.
  - Sources: Thakur et al., LongMemEval Table 6, 2604.20006.

### Sandbox and behaviour

- **Scan every transcript for out-of-scope actions and report them per row:** web requests, reads outside the row's
  store, attempts at another row's tool or the key.
  - *Caught:* the no-memory control agent tried to search the web. The closed network refused it, but we found the
    attempt only by reading transcripts.
  - Sources: HAL, METR, Inspect's note that host-side tools bypass the sandbox.
- **A trivial row that answers "no data" to everything, with no model.** It shows how much abstention alone scores.
  - Sources: ABC R.13 (τ-bench's empty agent at 38%), Anthropic's control check.

### Statistics and reporting

- **Standard errors clustered by question, and paired differences between rows on the same questions.** Add a power
  note: what gap can 31 questions detect?
  - Sources: Anthropic's statistics post, Inspect's clustered stderr.
- **A cost and accuracy frontier:** accuracy against tokens per question, and against build cost.
  - Sources: Kapoor et al., HAL, the Mem0 paper.
- **A versioned question set and keys, and a small holdout no one tunes against.**
  - Sources: Epoch's benchmark consistency check, Kapoor et al., OpenAI's private sets.
