"""Fine-tuning cost on this CPU (2026-12-13): seconds per training step of the mMARCO cross-encoder (L12 or L6) on
synthetic pairs (random Cyrillic words, no real data), batch 16, BCE loss, AdamW. Prints timings only.

  venv/bin/python -I ft_speed.py <model folder> [steps] [threads] [max_length]
"""
import random
import sys
import time

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

folder = sys.argv[1]
steps = int(sys.argv[2]) if len(sys.argv) > 2 else 8
threads = int(sys.argv[3]) if len(sys.argv) > 3 else 8
max_length = int(sys.argv[4]) if len(sys.argv) > 4 else 256
torch.set_num_threads(threads)
random.seed(1)
alphabet = "абвгдеёжзийклмнопрстуфхцчшщыэюя"


def words(n: int) -> str:
  return " ".join("".join(random.choice(alphabet) for _ in range(random.randint(3, 9))) for _ in range(n))


tokenizer = AutoTokenizer.from_pretrained(folder)
model = AutoModelForSequenceClassification.from_pretrained(folder)
model.train()
optimizer = torch.optim.AdamW(model.parameters(), lr=2e-5)
loss_fn = torch.nn.BCEWithLogitsLoss()
times = []
for step in range(steps):
  queries = [words(8) for _ in range(16)]
  passages = [words(random.choice([15, 40, 120])) for _ in range(16)]
  batch = tokenizer(queries, passages, truncation="only_second", max_length=max_length, padding=True,
                    return_tensors="pt")
  labels = torch.tensor([float(i % 2) for i in range(16)])
  t = time.perf_counter()
  logits = model(**batch).logits.squeeze(-1)
  loss = loss_fn(logits, labels)
  loss.backward()
  optimizer.step()
  optimizer.zero_grad()
  times.append(time.perf_counter() - t)
warm = sorted(times[2:])
print({"model": folder.rsplit("/", 1)[-1], "threads": threads, "max_length": max_length, "batch": 16,
       "step_s_median": round(warm[len(warm) // 2], 2), "tokens_per_batch": int(batch["input_ids"].numel())})
