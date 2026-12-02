# MemoryAgentBench

Checked 2026-11-29 and 2026-12-02. Everything here is verified unless a line says otherwise.

- Paper: Yuanzhe Hu, Yu Wang, Julian McAuley, "Evaluating Memory in LLM Agents via Incremental Multi-Turn
  Interactions", [arXiv 2507.05257](https://arxiv.org/html/2507.05257) (v4, 2026-06-28). The ICLR 2026 venue comes
  from a search summary and was not checked.
- Code: [HUST-AI-HYZ/MemoryAgentBench](https://github.com/HUST-AI-HYZ/MemoryAgentBench)
- Data: [ai-hyz/MemoryAgentBench on Hugging Face](https://huggingface.co/datasets/ai-hyz/MemoryAgentBench)

## What it measures

Four competencies of a memory agent:

- accurate retrieval;
- test-time learning, which means learning a task from examples given in the history;
- long-range understanding, such as a summary of a whole book;
- conflict resolution, called "selective forgetting" in v1. A later fact overrides an earlier one.

## Data

- Existing long-context sets are cut into chunks, plus two new sets: EventQA and FactConsolidation. Contexts run from
  103k to 1.44M tokens. LongMemEval S\* is 355k and EventQA is 534k.
- **Delivery.** The agent gets chunks of 512 or 4,096 tokens, one by one, as chat turns, each with an instruction to
  memorize it. The questions come at the end.

## Example items

The first row of each split in the Hugging Face dataset, read through the
[dataset viewer API](https://datasets-server.huggingface.co/rows?dataset=ai-hyz%2FMemoryAgentBench&config=default&split=Accurate_Retrieval&offset=0&length=1)
on 2026-12-02. Change `split=` to see the others.

| Split | Question | Answer | Source set |
|---|---|---|---|
| Accurate_Retrieval | In what country is Normandy located? | France | `ruler_qa1_197K` |
| Test_Time_Learning | a movie-recommendation dialogue ("User: Hello How are you? What is your favorite movie? …") | `7008`, a movie id | `recsys_redial_full` |
| Long_Range_Understanding | Write a summary of about 1000 to 1200 words. Only write about the plot and characters of the story. | a reference summary of a novel | book summaries |
| Conflict_Resolution | What is the country of citizenship of the spouse of the author of Our Mutual Friend? | Belgium | `factconsolidation_mh_6k` |

The Conflict_Resolution answer is not the real-world one. FactConsolidation plants edited facts in the history, and
the agent must use the latest version.

## Scoring and judges

- Each dataset has its own metric: accuracy, F1 or recall@5.
- GPT-4o judges the LongMemEval questions and the summaries. The paper borrows LongMemEval's 98% human agreement
  instead of measuring its own. For summaries it relies on other work for the claim that GPT-4o agrees with human
  ratings.

## How it checks itself

- **No-history control** (App. H.2). Models that get no history score "near-chance performance in the zero-shot
  setting, with average accuracy below 4%". GPT-4o-mini with the full history scores 48.6. This shows that the
  questions need the history.
- **Solvability.** FactConsolidation was checked solvable in a short context with o4-mini. EventQA was built by "a
  fully automated pipeline", and no human check is described.
- **Fairness.** It uses "standardized prompt templates across all agents within each evaluation category". Chunk
  sizes are fixed per task (512 or 4,096, with an ablation from 512 to 4,096), and top-k is 10. Some agents were
  skipped "Due to budget constraints".
- **Cost.** App. I gives dollars per task at OpenAI prices as of November 2025. For example, MIRIX costs $0.016
  against $0.043 for long-context GPT-4.1-mini. App. E.5 gives latency and memory build time. Mem0 needs 10,804 s to
  build on one set and Cognee 11,890 s.
- **Not reported:** reruns and error bars.

## Results worth knowing

- **Long context beats every memory agent overall.** GPT-5-mini with long context scores 60.6 and GPT-4o 48.8. The
  best memory agent, MIRIX on GPT-4.1-mini, scores 37.7. Zep scores 24.0.
- **Memory build time can be extreme.** Building takes hours per set for Mem0 and Cognee.

## What we took from it

- A no-memory control on every stage. Our "no memory" gate does this job.
- Report memory build time and cost separately from answer time and cost.
