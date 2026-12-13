"""Is the L6 export faithful? PyTorch fp32 logits of nreimers' L6 against the quantized ONNX, on synthetic pairs.

  venv/bin/python -I l6_check.py
"""
import numpy as np
import onnxruntime as ort
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

MODELS = "/var/tmp/claude/claude-1000/s/110858546077/scratchpad/rr2/models"
pairs = [
  ("кто советовал врача в Валенсии", "Мне очень помог доктор Гарсия в клинике на Колон, рекомендую"),
  ("кто советовал врача в Валенсии", "Завтра будет дождь, возьмите зонт"),
  ("where to buy a cheap microphone", "I got a Fifine mic on Amazon for 30 euros, works great for calls"),
  ("where to buy a cheap microphone", "The meeting is moved to Thursday"),
]
for name in ("l6-hf", "l12-hf"):
  tok = AutoTokenizer.from_pretrained(f"{MODELS}/{name}")
  model = AutoModelForSequenceClassification.from_pretrained(f"{MODELS}/{name}").eval()
  with torch.no_grad():
    batch = tok([q for q, _ in pairs], [p for _, p in pairs], padding=True, return_tensors="pt")
    print(name, "torch fp32", [round(x, 2) for x in model(**batch).logits.squeeze(-1).tolist()])
sess = ort.InferenceSession(f"{MODELS}/l6-avx2/model_quantized.onnx")
tok = AutoTokenizer.from_pretrained(f"{MODELS}/l6-hf")
out = []
for q, p in pairs:
  enc = tok(q, p, return_tensors="np")
  feeds = {k: v.astype(np.int64) for k, v in enc.items() if k in {i.name for i in sess.get_inputs()}}
  out.append(round(float(sess.run(None, feeds)[0][0][0]), 2))
print("l6 onnx int8", out)
