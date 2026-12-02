# Supermemory MemoryBench and other vendor harnesses

Checked 2026-11-29 and 2026-12-02. Verified on the repositories unless a line says otherwise.

## Supermemory MemoryBench

[supermemoryai/memorybench](https://github.com/supermemoryai/memorybench)

- **What it is.** A harness that runs several memory providers on the same sets, with retrieval followed by an answer
  model.
- **Stages.** Each stage is saved: "Each phase checkpoints independently. Failed runs resume from last successful
  point."
- **Judge.** It can be swapped, for example gpt-4o, sonnet-4 or gemini. There are no per-type judge prompts.
- **Metrics.** "MemScore" is kept as a triple of accuracy, latency in ms and context tokens. Tokens are "counted
  client-side".
- **Missing.** It does not check that ingested data arrived, and it has no vendor review of configs.
- **What we took.** Resumable stages with a status file, and accuracy, latency and tokens reported together.

## Hindsight

[vectorize-io/hindsight-benchmarks](https://github.com/vectorize-io/hindsight-benchmarks)

- **Judge.** Gemini 3.1 Flash Lite, with two passes. The judge prompts are not published.
- **Cost.** Tokens are priced at OpenRouter list rates.
- **Not checked.** The paper ([2512.12818](https://arxiv.org/abs/2512.12818)) and its judge.

## MemOS and Memobase

- MemOS reports its own results in its paper and in a
  [Hugging Face results repository](https://huggingface.co/datasets/MemTensor/MemOS_eval_result).
- We found no public reproduction dispute for either, as of 2026-12-02.
