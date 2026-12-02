# BEAM

Checked 2026-11-29 and 2026-12-02. Everything here is verified unless a line says otherwise.

- Paper: "Beyond a Million Tokens: Benchmarking and Enhancing Long-Term Memory in LLMs", ICLR 2026,
  [arXiv 2510.27246](https://arxiv.org/html/2510.27246)
- Data and code: linked from the paper. We found no canonical repository by search on 2026-12-02. A mirror inside
  another project's data bundle exists, but we do not link it as the source.

## What it measures

It tests ten memory abilities over very long conversations:

- abstention;
- contradiction resolution;
- event ordering;
- extraction;
- instruction following;
- knowledge update;
- multi-hop;
- preference following;
- summarization;
- temporal reasoning.

## Data

- **Size.** 100 conversations at 128k, 500k, 1M and 10M tokens, with 2,000 questions. Each conversation has two
  questions per ability.
- **How it was generated.**
  - GPT-4.1 plans the topics.
  - Llama 3.3 70B role-plays both sides from a chronological plan.
  - GPT-4.1-mini drafts the probing questions, and humans select or fix them.

## Example items

These are the paper's own examples, from one conversation about property investment (appendix, read on 2026-12-02).

| Ability | Question | Ideal answer |
|---|---|---|
| abstention | What specific advice did Manuel give about property management companies during the March 5 Investors Meetup? | there is no information about it in the chat |
| contradiction resolution | Have I ever attended any real estate webinars or investor meetups? | point out that the user said both "never" and that they attended one |
| knowledge update | How much initial capital have I allocated for real estate investing? | $60,000. An earlier turn said $50,000. |
| temporal | How many days are there between my first property viewing with Mehmet Yilmaz and the last one I scheduled? | 2 days, from March 25 to March 27 |

## Scoring and judges

- **Nuggets.** Annotators "decompose the ideal reference answer into minimal semantic units". Each nugget is "an
  atomic, self-contained criterion", scored 0, 0.5 or 1. The question score is the mean of its nugget scores.
- **Event ordering** is scored with Kendall tau-b, a rank-order correlation. An LLM matches the answer's events to the
  nuggets.
- The judge model is not named, and no judge-versus-human agreement is reported.
- **The setup under test.** Long context gets the largest recent piece that fits. RAG uses FAISS with
  bge-small-en-v1.5 at top-5, and K = 15 was best in their test. Temperature is 0.

## How it checks itself

- "a human evaluator reviews the generated candidates and selects those that are valid". Every probe is "manually
  validated: invalid or unsupported questions are discarded".
- Two annotators rated conversation quality from 1 to 5 on 20 conversations. Cohen's κ was 0.70 to 0.78 (App. B.2).
  This measures the realism of the conversations, not the correctness of the answers.
- **Not reported:** gold error rates, reruns and cost.

## What we took from it

- **Nugget scoring is the cleanest answer to partial answers.** Split each answer into required atomic parts, and
  score the parts. Our judges first graded against the whole key. Splitting keys into required parts is on our list
  ([validation practices](validation-practices.md#judges)).
- **Grow the noise and keep the evidence.** Scale is tested by keeping the questions fixed and adding noise, as
  LongMemEval S to M does.
