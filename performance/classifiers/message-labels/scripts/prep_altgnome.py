"""Dedupe alt-gnome/telegram-spam on exact text and take one fixed stratified sample of 4000 for every contestant."""
import json
from pathlib import Path

import pandas as pd
from sklearn.model_selection import StratifiedKFold, train_test_split

PARQUET = Path("/home/leemour/.cache/wcat-bench2/classifiers/hf/hub/datasets--alt-gnome--telegram-spam/snapshots/"
               "af298cd351ce1d257ae789571f649d4d94d2cdd6/data/train-00000-of-00001.parquet")
OUT = Path("/home/leemour/.cache/wcat-bench2/classifiers/data/altgnome_sample.jsonl")
SIZE = 4000

df = pd.read_parquet(PARQUET)
df["text"] = df["text"].astype(str).str.strip()
df = df[df["text"] != ""]
before = len(df)
df = df.drop_duplicates("text")
df = df[df.groupby("text")["label"].transform("nunique") == 1]
sample, _ = train_test_split(df, train_size=SIZE, stratify=df["label"], random_state=0)
sample = sample.reset_index(drop=True)
folds = [0] * len(sample)
for k, (_, test) in enumerate(StratifiedKFold(5, shuffle=True, random_state=0).split(sample, sample["label"])):
  for i in test:
    folds[i] = k
with OUT.open("w") as f:
  for i, r in sample.iterrows():
    f.write(json.dumps({"id": f"a{i:04d}", "text": r["text"], "spam": int(r["label"]), "fold": folds[i]},
                       ensure_ascii=False) + "\n")
print("rows", before, "after dedupe", len(df), "sample", len(sample), "spam", int(sample["label"].sum()))
