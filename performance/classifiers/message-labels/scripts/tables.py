"""Render results/*.json into Markdown tables (results/TABLES.md) for RESULT.md. Totals only."""
import csv
import json
import statistics
from pathlib import Path

ROOT = Path("/home/leemour/.cache/wcat-bench2/classifiers")
RES = ROOT / "results"
OUT = RES / "TABLES.md"
SHORT = RES / "TABLES-short.md"
CORE = ["rules (mail score >= 3)", "rules (is_bot flag)", "meta only", "tfidf", "tfidf+meta stacked", "fasttext",
        "fasttext+meta", "e5", "e5+meta stacked", "gemma", "gemma+meta stacked", "gemma+meta stacked +chat prior",
        "potion", "potion+meta stacked", "blink", "blink+meta stacked", "gemma zero-shot", "e5 zero-shot"]

cv = json.loads((RES / "synthetic_cv.json").read_text())
alt = json.loads((RES / "altgnome.json").read_text())
real = json.loads((RES / "real22_totals.json").read_text())
net = list(csv.DictReader((RES / "netcheck.csv").open()))


def speed(model):
  runs = [json.loads(p.read_text()) for p in sorted(RES.glob(f"speed_{model}_run*.json"))]
  return {"rate": statistics.median(r["msgs_per_s"] for r in runs), "load": statistics.median(r["load_s"] for r in runs),
          "size": runs[0]["size_bytes"], "dims": runs[0]["dims"]}


def mb(n):
  return f"{n / 1e6:.0f} MB" if n >= 1e6 else f"{n / 1e3:.0f} KB"


NET_KEY = {"e5": "e5_python_ort1.32", "gemma": "gemma_python_ort1.32", "potion": "potion_model2vec",
           "blink": "blink_model2vec", "tfidf": "tfidf_fasttext", "fasttext": "tfidf_fasttext"}


def network(family):
  key = NET_KEY.get(family)
  if key is None:
    return "n/a (no library)"
  runs = [r for r in net if r["contestant"] in (key, key + "_long")]
  hit = [r for r in runs if int(r["dns_attempts"]) or int(r["inet_connects"])]
  if not hit:
    return f"silent (0 of {len(runs)} runs)"
  return f"**attempts** in {len(hit)} of {len(runs)} runs"


def family(name):
  for f in ["tfidf", "fasttext", "e5", "gemma", "potion", "blink"]:
    if name.startswith(f):
      return f
  return None


def speed_cols(name):
  fam = family(name)
  if fam in ("e5", "gemma", "potion", "blink"):
    s = speed(fam)
    return f"{s['rate']:,.0f}", mb(s["size"]), f"{s['load']:.1f} s"
  t = json.loads((RES / "timing_light.json").read_text())
  if fam == "tfidf":
    return f"{t['tfidf+meta']['msgs_per_s']:,}", mb(t["tfidf+meta"]["size_bytes"]), f"{t['tfidf+meta']['load_s']:.2f} s"
  if fam == "fasttext":
    return (f"{t['fasttext+meta']['msgs_per_s']:,}", mb(t["fasttext+meta"]["size_bytes"]),
            f"{t['fasttext+meta']['load_s']:.2f} s")
  return "—", "—", "—"


lines = []
short = []
for task, title in [("spam", "Spam / promo"), ("bot", "Automated / bot"),
                    ("remember", "Worth remembering (1-1, small groups, mail, service DMs)"),
                    ("content", "Content type in large groups and channels (5 classes)")]:
  lines += [f"### {title}", "", "| Contestant | Macro-F1 [95% CI] | PR-AUC | msgs/s (4 threads) | Size | Load | Network |",
            "|---|---|---|---|---|---|---|"]
  rows = sorted(cv[task].items(), key=lambda kv: -kv[1]["f1"])
  short.append(f"**{title}**\n\n| Contestant | Macro-F1 [95% CI] | PR-AUC | msgs/s | Size | Network |\n|---|---|---|---|---|---|")
  for name, r in rows:
    if name in CORE:
      rate, size, load = speed_cols(name)
      fam = family(name)
      short.append(f"| {name} | {r['f1']} [{r['ci'][0]}–{r['ci'][1]}] | {r['pr_auc']} | {rate} | {size} | "
                   f"{network(fam) if fam else 'n/a'} |")
    else:
      continue
  short.append("")
  for name, r in rows:
    rate, size, load = speed_cols(name)
    fam = family(name)
    lines.append(f"| {name} | {r['f1']} [{r['ci'][0]}–{r['ci'][1]}] | {r['pr_auc']} | {rate} | {size} | {load} | "
                 f"{network(fam) if fam else 'n/a (no library)'} |")
  lines.append("")

lines += ["### Useful messages a spam filter would drop (spam threshold at precision 0.95, out-of-fold)", "",
          "| Contestant | Spam recall at P≥0.95 | Remember=1 messages dropped |", "|---|---|---|"]
for name, r in sorted(cv["useful_dropped_at_spam_p95"].items(),
                      key=lambda kv: -(kv[1]["spam_recall"] if kv[1] else -1)):
  if r is None:
    lines.append(f"| {name} | never reaches 0.95 | — |")
  else:
    lines.append(f"| {name} | {r['spam_recall']:.2f} | {r['dropped']} of {r['of']} ({100 * r['dropped_share']:.1f}%) |")
lines.append("")

lines += ["### alt-gnome/telegram-spam (4,000-message stratified sample, text only)", "",
          "| Contestant | Train synthetic → test alt-gnome: macro-F1 [CI] | PR-AUC | 5-fold within alt-gnome: macro-F1 [CI] | PR-AUC |",
          "|---|---|---|---|---|"]
for name in sorted(alt["within"], key=lambda n: -alt["within"][n]["f1"]):
  a, b = alt["transfer"][name], alt["within"][name]
  lines.append(f"| {name} | {a['f1']} [{a['ci'][0]}–{a['ci'][1]}] | {a['pr_auc']} | {b['f1']} [{b['ci'][0]}–{b['ci'][1]}] |"
               f" {b['pr_auc']} |")
lines.append("")

lines += ["### Owner's 22 real messages (smoke check; trained on all synthetic, frozen)", "",
          "| Contestant | Spam: correct of 22 (TP/FP/FN) | Bot: correct of 22 (FP) | Remember: correct of 15 (TP/FP/FN) | Remember F1 (positive class) |",
          "|---|---|---|---|---|"]
def cell(x, full=True):
  if x is None:
    return "—"
  return f"{x['correct']} ({x['tp']}/{x['fp']}/{x['fn']})" if full else f"{x['correct']} ({x['fp']})"


meta_missing = ("meta", "rules")
for name, r in sorted(real.items(), key=lambda kv: -kv[1].get("remember", {"correct": -1})["correct"]):
  m = r.get("remember")
  label = f"{name} (meta mostly missing)" if any(k in name for k in meta_missing) else name
  lines.append(f"| {label} | {cell(r.get('spam'))} | {cell(r.get('bot'), False)} | {cell(m)} | "
               f"{m['f1_pos'] if m else '—'} |")
lines.append("")

lines += ["### Network check (no-network sandbox, strace, 5 runs each, synthetic data)", "",
          "| Library run | Runs with attempts | DNS queries per attempting run | Unix sockets reached |", "|---|---|---|---|"]
for key in dict.fromkeys(r["contestant"] for r in net):
  runs = [r for r in net if r["contestant"] == key]
  hit = [int(r["dns_attempts"]) for r in runs if int(r["dns_attempts"]) or int(r["inet_connects"])]
  lines.append(f"| {key} | {len(hit)} of {len(runs)} | {', '.join(map(str, hit)) or '—'} | "
               f"{sum(int(r['unix_connects_ok']) for r in runs)} |")
OUT.write_text("\n".join(lines) + "\n")
SHORT.write_text("\n".join(short) + "\n")
print(OUT)
