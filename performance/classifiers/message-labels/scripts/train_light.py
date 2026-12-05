"""Train TF-IDF + logistic regression and fastText on the synthetic spam labels and predict: the network probe for the
two trained-from-scratch contestants (scikit-learn, fasttext). Synthetic data only."""
import json
import os
import tempfile

os.environ["OMP_NUM_THREADS"] = "4"
import fasttext  # noqa: E402
from sklearn.feature_extraction.text import TfidfVectorizer  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402

DATA = "/home/leemour/.cache/wcat-bench2/classifiers/data/synthetic.jsonl"
TMP = "/home/leemour/.cache/wcat-bench2/classifiers/tmp"

rows = [json.loads(line) for line in open(DATA)]
texts = [r["text"] for r in rows]
y = [r["spam"] for r in rows]
vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True)
LogisticRegression(class_weight="balanced", max_iter=3000).fit(vec.fit_transform(texts), y).predict_proba(
  vec.transform(texts))
with tempfile.NamedTemporaryFile("w", dir=TMP, suffix=".txt", delete=False) as f:
  f.writelines(f"__label__{label} {t.replace(chr(10), ' ')}\n" for t, label in zip(texts, y))
model = fasttext.train_supervised(f.name, epoch=50, lr=0.5, wordNgrams=2, minn=2, maxn=5, dim=50, thread=4, verbose=0)
os.unlink(f.name)
for t in texts:
  model.predict(t.replace("\n", " "))
