"""Train and score every contestant on the frozen synthetic split, alt-gnome and the private real set.

Run with no network (bwrap --unshare-net) under strace. Reads cached vectors from emb/ (and private/ for the real
set). Writes results/*.json; the real set's per-row output goes to private/ only and only totals are printed.
"""
import os

for _v in ["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"]:
  os.environ[_v] = "4"

import json  # noqa: E402
import pickle  # noqa: E402
import re  # noqa: E402
import tempfile  # noqa: E402
import time  # noqa: E402
from pathlib import Path

import numpy as np
from scipy import sparse
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from sklearn.metrics import average_precision_score, f1_score
from sklearn.preprocessing import StandardScaler

import fasttext  # noqa: E402

ROOT = Path("/home/leemour/.cache/wcat-bench2/classifiers")
PRIVATE = Path("/home/leemour/.cache/wcat-bench2/private/classifiers")
SYN = ROOT / "data/synthetic.jsonl"
FOLDS = ROOT / "data/folds.json"
ALT = ROOT / "data/altgnome_sample.jsonl"
REAL = Path("/home/leemour/.cache/wcat-bench2/private/real-labels.jsonl")
EMB = ROOT / "emb"
RESULTS = Path(os.environ.get("WCB_RESULTS", ROOT / "results"))
TMP = ROOT / "tmp"
EMB_MODELS = os.environ.get("WCB_MODELS", "e5,gemma,potion,blink").split(",")
CHAT_TYPES = ["dm", "small_group", "mail", "service", "large_group", "channel"]
CONTENT = ["event", "fact", "qa", "ad", "chatter"]
MAIL_FLAGS = ["bulk", "replied", "opened", "dkim", "spamfolder", "replyto", "spoof"]
REAL_TYPE = {"1-1": "dm", "small group": "small_group", "large group or channel": "large_group"}
REAL_SIZE = {"dm": 2, "small_group": 6, "large_group": 1000}
BOOT = int(os.environ.get("WCB_BOOT", "1000"))
LINK = re.compile(r"https?://|\b[\w-]+\.(example|top|xyz|ru|com|org|test)\b|t\.me/|youtu\.be|@\w+\.\w+", re.I)
RNG = np.random.default_rng(0)
TMP.mkdir(exist_ok=True)


def load(path):
  return [json.loads(line) for line in path.open()]


def meta(rows):
  out = []
  for r in rows:
    h = r.get("hour", 12)
    out.append([r.get("sender_is_me", 0), r.get("sender_is_bot", 0), *[r["chat_type"] == t for t in CHAT_TYPES],
                np.log1p(r.get("chat_size", 2)), r.get("forwarded", 0), r.get("has_link", 0),
                np.log1p(r.get("length", len(r["text"]))), np.sin(h / 24 * 2 * np.pi), np.cos(h / 24 * 2 * np.pi),
                r.get("is_reply", 0), np.log1p(r.get("sender_hist", 50)),
                *[r.get(f"mail_{k}", 0) for k in MAIL_FLAGS]])
  return np.array(out, dtype=np.float64)


def meta_tokens(r):
  m = meta([r])[0]
  names = ["me", "bot", *CHAT_TYPES, None, "fwd", "link", None, None, None, "reply", None,
           *[f"mail_{k}" for k in MAIL_FLAGS]]
  toks = [f"__m_{n}" for n, v in zip(names, m) if n and v]
  toks.append(f"__m_len{min(int(np.log2(1 + len(r['text']))), 9)}")
  toks.append(f"__m_hist{min(int(np.log2(1 + r.get('sender_hist', 50))), 12)}")
  return " ".join(toks)


def mail_score(r):
  if r["chat_type"] != "mail":
    return 0
  return (4 * r["mail_spamfolder"] + 2 * (1 - r["mail_opened"]) + 2 * (1 - r["mail_dkim"]) + r["mail_replyto"]
          + 3 * r["mail_spoof"] + (r["mail_bulk"] and not r["mail_replied"]) - 5 * r["mail_replied"])


# ---------- models: each returns fit(train_idx) -> predict(idx) giving scores (n,) or (n, k) ----------

class LR:
  def __init__(self, blocks, multiclass=False):
    self.blocks = blocks
    self.multiclass = multiclass

  def features(self, idx, fit):
    parts = []
    for kind, data in self.blocks:
      if kind == "dense":
        if fit:
          self.scaler = StandardScaler().fit(data[idx])
        parts.append(sparse.csr_matrix(self.scaler.transform(data[idx])))
      elif kind == "emb":
        parts.append(sparse.csr_matrix(data[idx]))
      elif kind == "tfidf":
        if fit:
          self.vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True, min_df=1,
                                     max_features=200_000, lowercase=True)
          self.vec.fit([data[i] for i in idx])
        parts.append(self.vec.transform([data[i] for i in idx]))
    return sparse.hstack(parts).tocsr()

  def fit(self, idx, y):
    self.model = LogisticRegression(C=1.0, class_weight="balanced", max_iter=3000)
    self.model.fit(self.features(idx, True), y)
    return self

  def predict(self, idx):
    p = self.model.predict_proba(self.features(idx, False))
    if not self.multiclass:
      return p[:, 1]
    full = np.zeros((len(idx), len(CONTENT)))
    full[:, self.model.classes_] = p
    return full


class FastText:
  def __init__(self, texts, rows, with_meta, multiclass=False):
    self.docs = [(meta_tokens(r) + " " if with_meta else "") + t.replace("\n", " ") for t, r in zip(texts, rows)]
    self.multiclass = multiclass

  def fit(self, idx, y):
    with tempfile.NamedTemporaryFile("w", dir=TMP, suffix=".txt", delete=False) as f:
      for i, label in zip(idx, y):
        f.write(f"__label__{label} {self.docs[i]}\n")
    self.labels = sorted(set(y))
    self.model = fasttext.train_supervised(f.name, epoch=50, lr=0.5, wordNgrams=2, minn=2, maxn=5, dim=50,
                                           loss="softmax", thread=4, seed=0, verbose=0)
    os.unlink(f.name)
    return self

  def predict(self, idx):
    out = np.zeros((len(idx), len(CONTENT) if self.multiclass else 2))
    for n, i in enumerate(idx):
      labs, probs = self.model.predict(self.docs[i], k=-1)
      for lab, p in zip(labs, probs):
        out[n, int(lab.replace("__label__", ""))] = p
    return out if self.multiclass else out[:, 1]


class Stacked:
  """Added after the first look (see RESULT.md): the text model's out-of-fold score (inner 3-fold by chat) plus
  the metadata go into a small logistic regression, so wide text features cannot drown or be drowned by metadata."""

  def __init__(self, make_text, M, groups, multiclass=False):
    self.make_text = make_text
    self.M = M
    self.groups = groups
    self.multiclass = multiclass

  def text_feature(self, s):
    s = np.clip(s, 1e-4, 1 - 1e-4)
    return np.log(s) if self.multiclass else np.log(s / (1 - s))[:, None]

  def fit(self, idx, y):
    inner = np.zeros((len(idx), len(CONTENT))) if self.multiclass else np.zeros(len(idx))
    for tr, te in GroupKFold(3).split(idx, y, self.groups[idx]):
      inner[te] = self.make_text().fit(idx[tr], y[tr]).predict(idx[te])
    self.text = self.make_text().fit(idx, y)
    self.scaler = StandardScaler().fit(self.M[idx])
    X = np.hstack([self.text_feature(inner), self.scaler.transform(self.M[idx])])
    self.model = LogisticRegression(C=1.0, class_weight="balanced", max_iter=3000).fit(X, y)
    return self

  def predict(self, idx):
    X = np.hstack([self.text_feature(self.text.predict(idx)), self.scaler.transform(self.M[idx])])
    p = self.model.predict_proba(X)
    if not self.multiclass:
      return p[:, 1]
    full = np.zeros((len(idx), len(CONTENT)))
    full[:, self.model.classes_] = p
    return full


class ZeroShot:
  def __init__(self, vecs, label_vecs, label_names, task):
    self.vecs = vecs
    lv = dict(zip(label_names, label_vecs))
    if task == "content":
      self.dirs = np.stack([lv[f"content.{c}"] for c in CONTENT])
    else:
      self.pos, self.neg = lv[f"{task}.pos"], lv[f"{task}.neg"]
    self.task = task

  def fit(self, idx, y):
    return self

  def predict(self, idx):
    if self.task == "content":
      logits = self.vecs[idx] @ self.dirs.T * 20
      e = np.exp(logits - logits.max(1, keepdims=True))
      return e / e.sum(1, keepdims=True)
    return self.vecs[idx] @ self.pos - self.vecs[idx] @ self.neg


class Rule:
  def __init__(self, scores):
    self.scores = np.asarray(scores, dtype=float)

  def fit(self, idx, y):
    return self

  def predict(self, idx):
    return self.scores[idx]


# ---------- metrics ----------

def bin_f1(y, pred):
  tp = np.sum((pred == 1) & (y == 1))
  fp = np.sum((pred == 1) & (y == 0))
  fn = np.sum((pred == 0) & (y == 1))
  tn = np.sum((pred == 0) & (y == 0))
  f_pos = 2 * tp / max(2 * tp + fp + fn, 1)
  f_neg = 2 * tn / max(2 * tn + fn + fp, 1)
  return (f_pos + f_neg) / 2


def best_threshold(y, s):
  cands = np.unique(s)
  if len(cands) > 200:
    cands = np.quantile(s, np.linspace(0, 1, 201))
  return max(cands, key=lambda t: bin_f1(y, (s >= t).astype(int)))


def resamples(groups):
  """Cluster bootstrap: resample whole chats (or rows, when every row is its own group)."""
  chats, inverse = np.unique(groups, return_inverse=True)
  if len(chats) == len(groups):
    return [RNG.integers(0, len(groups), len(groups)) for _ in range(BOOT)]
  where = [np.where(inverse == c)[0] for c in range(len(chats))]
  return [np.concatenate([where[c] for c in RNG.integers(0, len(chats), len(chats))]) for _ in range(BOOT)]


def score_binary(y, s, thr, groups):
  pred = (s >= thr).astype(int)
  f1 = bin_f1(y, pred)
  ap = average_precision_score(y, s) if 0 < y.sum() < len(y) else float("nan")
  boots = [bin_f1(y[pick], pred[pick]) for pick in resamples(groups)]
  lo, hi = np.percentile(boots, [2.5, 97.5])
  return {"f1": round(100 * f1, 1), "ci": [round(100 * lo, 1), round(100 * hi, 1)], "pr_auc": round(ap, 3)}


def score_multi(y, p, groups):
  pred = p.argmax(1)
  f1 = f1_score(y, pred, average="macro", labels=range(len(CONTENT)))
  ap = np.mean([average_precision_score(y == k, p[:, k]) for k in range(len(CONTENT))])
  boots = [f1_score(y[pick], pred[pick], average="macro", labels=range(len(CONTENT)), zero_division=0)
           for pick in resamples(groups)]
  lo, hi = np.percentile(boots, [2.5, 97.5])
  return {"f1": round(100 * f1, 1), "ci": [round(100 * lo, 1), round(100 * hi, 1)], "pr_auc": round(ap, 3)}


def chat_prior(scores, groups):
  out = scores.copy()
  for g in np.unique(groups):
    m = np.where(groups == g)[0]
    if len(m) > 1:
      others = (scores[m].sum(0) - scores[m]) / (len(m) - 1)
      out[m] = 0.5 * scores[m] + 0.5 * others
  return out


# ---------- contestants ----------

def contestants(task, rows, texts, M, vec, labels, groups):
  multi = task == "content"
  c = {}
  if task == "spam":
    c["rules (mail score >= 3)"] = (lambda: Rule([mail_score(r) for r in rows]), 3)
  if task == "bot":
    c["rules (is_bot flag)"] = (lambda: Rule([r.get("sender_is_bot", 0) for r in rows]), 1)
  c["meta only"] = (lambda: LR([("dense", M)], multi), None)
  c["tfidf"] = (lambda: LR([("tfidf", texts)], multi), None)
  c["tfidf+meta"] = (lambda: LR([("tfidf", texts), ("dense", M)], multi), None)
  c["fasttext"] = (lambda: FastText(texts, rows, False, multi), None)
  c["fasttext+meta"] = (lambda: FastText(texts, rows, True, multi), None)
  c["tfidf+meta stacked"] = (lambda: Stacked(lambda: LR([("tfidf", texts)], multi), M, groups, multi), None)
  c["fasttext+meta stacked"] = (lambda: Stacked(lambda: FastText(texts, rows, False, multi), M, groups, multi), None)
  for m in EMB_MODELS:
    c[f"{m}"] = (lambda m=m: LR([("emb", vec[m])], multi), None)
    c[f"{m}+meta"] = (lambda m=m: LR([("emb", vec[m]), ("dense", M)], multi), None)
    c[f"{m}+meta stacked"] = (lambda m=m: Stacked(lambda: LR([("emb", vec[m])], multi), M, groups, multi), None)
    if labels:
      c[f"{m} zero-shot"] = (lambda m=m: ZeroShot(vec[m], *labels[m], task), "fold")
      if task != "content":
        c[f"{m} zero-shot, margin>0"] = (lambda m=m: ZeroShot(vec[m], *labels[m], task), 0.0)
  return c


def target(task, rows):
  if task == "content":
    keep = [i for i, r in enumerate(rows) if r["content"]]
    return np.array(keep), np.array([CONTENT.index(rows[i]["content"]) for i in keep])
  if task == "remember":
    keep = [i for i, r in enumerate(rows) if r["remember"] is not None]
    return np.array(keep), np.array([rows[i]["remember"] for i in keep])
  return np.arange(len(rows)), np.array([r[task] for r in rows])


def run_cv(task, rows, texts, M, vec, labels, folds, groups):
  keep, y = target(task, rows)
  fold = folds[keep]
  out, oof = {}, {}
  for name, (make, thr) in contestants(task, rows, texts, M, vec, labels, groups).items():
    multi = task == "content"
    s = np.zeros((len(keep), len(CONTENT))) if multi else np.zeros(len(keep))
    th = np.zeros(len(keep))
    t0 = time.perf_counter()
    for k in range(5):
      tr, te = keep[fold != k], keep[fold == k]
      model = make().fit(tr, y[fold != k])
      s[fold == k] = model.predict(te)
      if thr == "fold" and not multi:
        th[fold == k] = best_threshold(y[fold != k], model.predict(tr))
    elapsed = time.perf_counter() - t0
    if multi:
      out[name] = score_multi(y, s, groups[keep])
    else:
      cut = th if thr == "fold" else (0.5 if thr is None else thr)
      out[name] = score_binary(y, s, cut, groups[keep])
      if thr is None and ("+meta" in name or name == "meta only"):
        prior = chat_prior(s, groups[keep])
        out[f"{name} +chat prior"] = score_binary(y, prior, 0.5, groups[keep])
        oof[f"{name} +chat prior"] = (keep, prior, 0.5)
    if multi and ("+meta" in name or name == "meta only"):
      out[f"{name} +chat prior"] = score_multi(y, chat_prior(s, groups[keep]), groups[keep])
    out[name]["cv_s"] = round(elapsed, 2)
    oof[name] = (keep, s, cut if not multi else None)
  return out, oof


def useful_dropped(rows, spam_oof):
  y_spam = np.array([r["spam"] for r in rows])
  rem = np.array([r["remember"] == 1 for r in rows])
  out = {}
  for name, (keep, s, _) in spam_oof.items():
    full = np.full(len(rows), -np.inf)
    full[keep] = s
    order = np.unique(full)
    thr = next((t for t in order if (y_spam[full >= t]).mean() >= 0.95), None)
    if thr is None:
      out[name] = None
      continue
    out[name] = {"dropped_share": round(float((full[rem] >= thr).mean()), 3),
                 "dropped": int((full[rem] >= thr).sum()), "of": int(rem.sum()),
                 "spam_recall": round(float((full[y_spam == 1] >= thr).mean()), 3)}
  return out


def timing(rows, texts, M, y):
  """Inference msgs/s of the trained text heads on the synthetic set (vectors precomputed for encoders)."""
  idx = np.arange(len(rows))
  out = {}
  for name, make in [("tfidf+meta", lambda: LR([("tfidf", texts), ("dense", M)])),
                     ("fasttext+meta", lambda: FastText(texts, rows, True))]:
    model = make().fit(idx, y)
    t0 = time.perf_counter()
    for _ in range(10):
      model.predict(idx)
    rate = 10 * len(idx) / (time.perf_counter() - t0)
    path = TMP / f"{name}.bin"
    if isinstance(model, FastText):
      model.model.save_model(str(path))
      t1 = time.perf_counter()
      fasttext.load_model(str(path))
    else:
      path.write_bytes(pickle.dumps((model.vec, model.scaler, model.model)))
      t1 = time.perf_counter()
      pickle.loads(path.read_bytes())
    out[name] = {"msgs_per_s": round(rate), "size_bytes": path.stat().st_size,
                 "load_s": round(time.perf_counter() - t1, 3)}
  return out


def alt_eval(rows, texts, vec, labels):
  alt = load(ALT)
  at = [r["text"] for r in alt]
  y_alt = np.array([r["spam"] for r in alt])
  y_syn = np.array([r["spam"] for r in rows])
  fold = np.array([r["fold"] for r in alt])
  groups = np.array([r["id"] for r in alt])
  avec = {m: np.load(EMB / f"{m}_alt.npy") for m in EMB_MODELS}
  n, out = len(rows), {"transfer": {}, "within": {}}
  joint_text = texts + at
  joint_rows = rows + [{"text": t, "chat_type": "large_group"} for t in at]
  makers = {
    "tfidf": lambda: LR([("tfidf", joint_text)]),
    "fasttext": lambda: FastText(joint_text, joint_rows, False),
  }
  for m in EMB_MODELS:
    makers[m] = lambda m=m: LR([("emb", np.vstack([vec[m], avec[m]]))])
    makers[f"{m} zero-shot"] = lambda m=m: ZeroShot(np.vstack([vec[m], avec[m]]), *labels[m], "spam")
  test = np.arange(n, n + len(alt))
  for name, make in makers.items():
    model = make().fit(np.arange(n), y_syn)
    s = model.predict(test)
    thr = best_threshold(y_syn, model.predict(np.arange(n))) if "zero-shot" in name else 0.5
    out["transfer"][name] = score_binary(y_alt, s, thr, groups)
    s_cv = np.zeros(len(alt))
    th = np.zeros(len(alt))
    for k in range(5):
      tr, te = test[fold != k], test[fold == k]
      model = make().fit(tr, y_alt[fold != k])
      s_cv[fold == k] = model.predict(te)
      th[fold == k] = best_threshold(y_alt[fold != k], model.predict(tr)) if "zero-shot" in name else 0.5
    out["within"][name] = score_binary(y_alt, s_cv, th, groups)
  return out


def real_eval(rows, texts, M, vec, labels):
  """Train on all synthetic, score the owner's 22 labelled messages. Only totals leave this function."""
  real = load(REAL)
  for r in real:
    r["chat_type"] = REAL_TYPE[r["type"]]
    r["chat_size"] = REAL_SIZE[r["chat_type"]]
    r["has_link"] = int(bool(LINK.search(r["text"])))
    r["length"] = len(r["text"])
    if isinstance(r.get("at"), str) and "T" in r["at"]:
      r["hour"] = int(r["at"].split("T")[1][:2])
  rt = [r["text"] for r in real]
  rvec = {m: np.load(PRIVATE / f"{m}_real.npy") for m in EMB_MODELS}
  n = len(rows)
  joint_rows = rows + real
  joint_text = texts + rt
  JM = np.vstack([M, meta(real)])
  jvec = {m: np.vstack([vec[m], rvec[m]]) for m in EMB_MODELS}
  jgroups = np.array([r["chat_id"] for r in rows] + [f"real{n}" for n in range(len(real))])
  totals, per_row = {}, {}
  for task in ["spam", "bot", "remember"]:
    keep, y = target(task, rows)
    test = np.arange(n, n + len(real))
    if task == "remember":
      test = np.array([n + i for i, r in enumerate(real) if r["chat_type"] != "large_group"])
    gold = np.array([int(task in real[i - n]["labels"]) for i in test])
    for name, (make, thr) in contestants(task, joint_rows, joint_text, JM, jvec, labels, jgroups).items():
      model = make().fit(keep, y)
      s = model.predict(test)
      if thr == "fold":
        thr = best_threshold(y, model.predict(keep))
      pred = (s >= (0.5 if thr is None else thr)).astype(int)
      tp = int(((pred == 1) & (gold == 1)).sum())
      fp = int(((pred == 1) & (gold == 0)).sum())
      fn = int(((pred == 0) & (gold == 1)).sum())
      totals.setdefault(name, {})[task] = {"n": len(test), "positives": int(gold.sum()), "correct": int((pred == gold).sum()),
                                           "tp": tp, "fp": fp, "fn": fn,
                                           "f1_pos": round(2 * tp / max(2 * tp + fp + fn, 1), 2)}
      per_row.setdefault(name, {})[task] = {str(real[i - n]["i"]): int(p) for i, p in zip(test, pred)}
  (PRIVATE / "real_predictions.json").write_text(json.dumps(per_row))
  return totals


def main():
  rows = load(SYN)
  if os.environ.get("WCB_ONLY_TIMING"):
    texts = [r["text"] for r in rows]
    runs = [timing(rows, texts, meta(rows), np.array([r["spam"] for r in rows])) for _ in range(3)]
    best = {k: {**runs[0][k], "msgs_per_s": int(np.median([r[k]["msgs_per_s"] for r in runs])),
                "load_s": round(float(np.median([r[k]["load_s"] for r in runs])), 3)} for k in runs[0]}
    (RESULTS / "timing_light.json").write_text(json.dumps(best))
    print(best)
    return
  texts = [r["text"] for r in rows]
  folds_map = json.loads(FOLDS.read_text())
  folds = np.array([folds_map[r["id"]] for r in rows])
  groups = np.array([r["chat_id"] for r in rows])
  M = meta(rows)
  vec = {m: np.load(EMB / f"{m}_synthetic.npy") for m in EMB_MODELS}
  labels = {m: (np.load(EMB / f"{m}_labels.npy"), json.loads((EMB / f"{m}_labels.json").read_text()))
            for m in EMB_MODELS}
  cv, oofs = {}, {}
  for task in ["spam", "bot", "remember", "content"]:
    cv[task], oofs[task] = run_cv(task, rows, texts, M, vec, labels, folds, groups)
    print(task, "done", flush=True)
  cv["useful_dropped_at_spam_p95"] = useful_dropped(rows, oofs["spam"])
  cv["timing"] = timing(rows, texts, M, np.array([r["spam"] for r in rows]))
  (RESULTS / "synthetic_cv.json").write_text(json.dumps(cv, indent=1, ensure_ascii=False))
  print("alt...", flush=True)
  (RESULTS / "altgnome.json").write_text(json.dumps(alt_eval(rows, texts, vec, labels), indent=1))
  print("real...", flush=True)
  (RESULTS / "real22_totals.json").write_text(json.dumps(real_eval(rows, texts, M, vec, labels), indent=1))
  print("done", flush=True)


main()
