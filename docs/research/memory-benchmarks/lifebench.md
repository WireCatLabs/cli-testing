# LifeBench

Checked 2026-11-29. Everything here is verified unless a line says otherwise.

- Paper: [arXiv 2603.03781](https://arxiv.org/html/2603.03781) (2026-03)
- Data: linked from the paper.

## What it measures

Memory over one synthetic year of a person's phone. It is the public set closest to a personal archive of chats,
mail and records, which is why it matters for WireCat.

## Data

- **10 users, one year each.**
- **Per user:**
  - 5,149 events;
  - about 8,046 phone and health records: 1,040 calls, 1,813 SMS, 234 calendar entries, 689 agent chats, 1,233 photos,
    363 notes, 2,350 push notifications and 301 fitness records;
  - 3.66M tokens.
- **The population is Chinese.** The text is not Russian or English chat.
- **How it was generated.** DeepSeek-R1 runs in five modules:
  - persona, built from survey data, PersonaHub and a social graph of 20 to 30 people;
  - year outline;
  - daily simulation, where a "proposer" agent and a "feasibility checker" agent work together;
  - phone data;
  - questions and answers.
  Real map data was used for places.

## Questions

There are 2,003 questions:

- extraction 718;
- multi-hop 597;
- temporal and knowledge update 229;
- non-declarative 429;
- unanswerable 30.

The data is converted to LoCoMo format. GPT-5.1-mini answers after the memory system's retrieval, and an LLM judges.

Examples from the paper's error analysis (read on 2026-12-02):

- "Where did Feng Haoran mainly work in January?" The standard answer names his employer, Huatai Securities. A memory
  system answered with a city and an office instead.
- "In July, when Ma Xiulan asked her neighbor for advice on aphid control, what two homemade remedies did the
  neighbor recommend?" The standard answer is tobacco water and laundry detergent water. MemOS answered tobacco water
  and chili-garlic water, which is half right.

## How it checks itself

- A feasibility checker agent reviews each simulated day for time, travel and place.
- Answers are planned from the event tree before the text is written.
- We found no published human audit of the gold answers and no reruns.

## What we took from it

- Plan first, then write. A persona and an event ledger come before any text, and the questions are picked from the
  ledger. Our synthetic archives follow this.
- A second agent checks that the plan is feasible.
- The record counts per kind gave us a realistic mix of rare kinds, such as payments and calendar entries.
