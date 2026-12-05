"""Embed one text set with one model and save the vectors. Run with no network (bwrap --unshare-net) under strace.

usage: embed.py <e5|gemma|potion|blink> <synthetic|alt|real>
The real set is read from private/ and its vectors are written to private/ only; nothing about its text is printed.
"""
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

THREADS = 4
ROOT = Path("/home/leemour/.cache/wcat-bench2/classifiers")
PRIVATE = Path("/home/leemour/.cache/wcat-bench2/private/classifiers")
HUB = ROOT / "hf/hub"
SETS = {
  "synthetic": ROOT / "data/synthetic.jsonl",
  "alt": ROOT / "data/altgnome_sample.jsonl",
  "real": Path("/home/leemour/.cache/wcat-bench2/private/real-labels.jsonl"),
}
ZERO_SHOT = ROOT / "data/zero_shot_labels.json"
SNAP = {
  "e5": HUB / "models--Xenova--multilingual-e5-small/snapshots/761b726dd34fb83930e26aab4e9ac3899aa1fa78",
  "gemma": HUB / "models--onnx-community--embeddinggemma-300m-ONNX/snapshots/5090578d9565bb06545b4552f76e6bc2c93e4a66",
  "potion": HUB / "models--minishlab--potion-multilingual-128M/snapshots/73908c3438cf03b6a01bcb9611d62b23d0726f08",
  "blink": HUB / "models--minishlab--blink-multilingual-64M/snapshots/be0565fc0d7792f1c12ebcb8f6a3dcf399b95a86",
}
PREFIX = {
  "e5": ("passage: ", "query: "),
  "gemma": ("title: none | text: ", "task: search result | query: "),
  "potion": ("", ""),
  "blink": ("", ""),
}
MODEL_FILES = {
  "e5": ["onnx/model_quantized.onnx", "tokenizer.json"],
  "gemma": ["onnx/model_q4.onnx", "onnx/model_q4.onnx_data", "tokenizer.json"],
  "potion": ["model.safetensors", "tokenizer.json"],
  "blink": ["model.safetensors", "tokenizer.json"],
}
os.environ["OMP_NUM_THREADS"] = str(THREADS)


class Onnx:
  def __init__(self, name):
    import onnxruntime as ort
    from tokenizers import Tokenizer

    opts = ort.SessionOptions()
    opts.intra_op_num_threads = THREADS
    opts.inter_op_num_threads = 1
    onnx = "onnx/model_quantized.onnx" if name == "e5" else "onnx/model_q4.onnx"
    self.session = ort.InferenceSession(str(SNAP[name] / onnx), opts, providers=["CPUExecutionProvider"])
    self.tok = Tokenizer.from_file(str(SNAP[name] / "tokenizer.json"))
    self.tok.enable_truncation(512 if name == "e5" else 2048)
    self.tok.enable_padding()
    self.name = name
    self.inputs = {i.name for i in self.session.get_inputs()}

  def encode(self, texts, batch=32):
    out = []
    for s in range(0, len(texts), batch):
      enc = self.tok.encode_batch(texts[s:s + batch])
      ids = np.array([e.ids for e in enc], dtype=np.int64)
      mask = np.array([e.attention_mask for e in enc], dtype=np.int64)
      feed = {"input_ids": ids, "attention_mask": mask}
      if "token_type_ids" in self.inputs:
        feed["token_type_ids"] = np.zeros_like(ids)
      if self.name == "gemma":
        vec = self.session.run(["sentence_embedding"], feed)[0]
      else:
        hidden = self.session.run(["last_hidden_state"], feed)[0]
        m = mask[..., None].astype(np.float32)
        vec = (hidden * m).sum(1) / m.sum(1)
      out.append(vec / np.linalg.norm(vec, axis=1, keepdims=True))
    return np.vstack(out).astype(np.float32)


class Static:
  def __init__(self, name):
    from model2vec import StaticModel

    self.model = StaticModel.from_pretrained(str(SNAP[name]))

  def encode(self, texts, batch=1024):
    vec = self.model.encode(texts, batch_size=batch)
    return (vec / np.maximum(np.linalg.norm(vec, axis=1, keepdims=True), 1e-9)).astype(np.float32)


def main():
  name, which = sys.argv[1], sys.argv[2]
  rows = [json.loads(line) for line in SETS[which].open()]
  passage, query = PREFIX[name]
  texts = [passage + r["text"] for r in rows]
  t0 = time.perf_counter()
  model = Onnx(name) if name in ("e5", "gemma") else Static(name)
  model.encode(texts[:32])
  load = time.perf_counter() - t0
  t1 = time.perf_counter()
  vecs = model.encode(texts)
  spent = time.perf_counter() - t1
  out_dir = PRIVATE if which == "real" else ROOT / "emb"
  out_dir.mkdir(parents=True, exist_ok=True)
  np.save(out_dir / f"{name}_{which}.npy", vecs)
  if which == "synthetic":
    labels = json.loads(ZERO_SHOT.read_text())
    desc = {f"{task}.{k}": query + v for task, d in labels.items() for k, v in d.items()}
    dvec = model.encode(list(desc.values()))
    np.save(ROOT / f"emb/{name}_labels.npy", dvec)
    (ROOT / f"emb/{name}_labels.json").write_text(json.dumps(list(desc)))
    size = sum((SNAP[name] / f).resolve().stat().st_size for f in MODEL_FILES[name])
    stats = {"model": name, "threads": THREADS, "load_s": round(load, 3), "load_includes": "first encode of 32 messages (warm-up)", "n": len(texts),
             "embed_s": round(spent, 3), "msgs_per_s": round(len(texts) / spent, 1), "size_bytes": size,
             "dims": int(vecs.shape[1])}
    (ROOT / f"results/speed_{name}.json").write_text(json.dumps(stats))
    print(json.dumps(stats))
  else:
    print(json.dumps({"model": name, "set": which, "n": len(texts), "embed_s": round(spent, 1)}))


main()
