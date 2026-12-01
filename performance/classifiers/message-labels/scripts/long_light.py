"""Keep one light contestant busy for 90 s on synthetic data (network probe for long runs).
usage: long_light.py <potion|blink|tfidf_fasttext>"""
import json
import os
import sys
import tempfile
import time

os.environ["OMP_NUM_THREADS"] = "4"
ROOT = "/home/leemour/.cache/wcat-bench2/classifiers"
SNAP = {
  "potion": ROOT + "/hf/hub/models--minishlab--potion-multilingual-128M/snapshots/73908c3438cf03b6a01bcb9611d62b23d0726f08",
  "blink": ROOT + "/hf/hub/models--minishlab--blink-multilingual-64M/snapshots/be0565fc0d7792f1c12ebcb8f6a3dcf399b95a86",
}
texts = [json.loads(line)["text"] for line in open(ROOT + "/data/synthetic.jsonl")]
end = time.time() + 90
which = sys.argv[1]
if which in SNAP:
  from model2vec import StaticModel
  model = StaticModel.from_pretrained(SNAP[which])
  while time.time() < end:
    model.encode(texts)
else:
  import fasttext
  from sklearn.feature_extraction.text import TfidfVectorizer
  from sklearn.linear_model import LogisticRegression
  y = [json.loads(line)["spam"] for line in open(ROOT + "/data/synthetic.jsonl")]
  vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True)
  lr = LogisticRegression(class_weight="balanced", max_iter=3000).fit(vec.fit_transform(texts), y)
  with tempfile.NamedTemporaryFile("w", dir=ROOT + "/tmp", suffix=".txt", delete=False) as f:
    f.writelines(f"__label__{label} {t.replace(chr(10), ' ')}\n" for t, label in zip(texts, y))
  ft = fasttext.train_supervised(f.name, epoch=50, lr=0.5, wordNgrams=2, minn=2, maxn=5, dim=50, thread=4, verbose=0)
  os.unlink(f.name)
  while time.time() < end:
    lr.predict_proba(vec.transform(texts))
    for t in texts:
      ft.predict(t.replace("\n", " "))
