"""Load e5 int8 in onnxruntime, embed the synthetic set, exit. argv[1] == 'off' calls disable_telemetry_events() first."""
import json, sys
import numpy as np, onnxruntime as ort
from tokenizers import Tokenizer
SNAP = "/home/leemour/.cache/wcat-bench2/classifiers/hf/hub/models--Xenova--multilingual-e5-small/snapshots/761b726dd34fb83930e26aab4e9ac3899aa1fa78"
DATA = "/home/leemour/.cache/wcat-bench2/classifiers/data/synthetic.jsonl"
if sys.argv[1] == "off":
  ort.disable_telemetry_events()
o = ort.SessionOptions(); o.intra_op_num_threads = 4
s = ort.InferenceSession(SNAP + "/onnx/model_quantized.onnx", o, providers=["CPUExecutionProvider"])
t = Tokenizer.from_file(SNAP + "/tokenizer.json"); t.enable_padding(); t.enable_truncation(512)
texts = ["passage: " + json.loads(l)["text"] for l in open(DATA)]
for i in range(0, len(texts), 32):
  e = t.encode_batch(texts[i:i + 32]); ids = np.array([x.ids for x in e]); m = np.array([x.attention_mask for x in e])
  s.run(None, {"input_ids": ids, "attention_mask": m, "token_type_ids": np.zeros_like(ids)})
