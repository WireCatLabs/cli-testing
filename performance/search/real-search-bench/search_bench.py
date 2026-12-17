"""Search bench on real data (NEED-90, 2026-12-16): does a tool put every valid message where an agent can reach it?
No agent and no paid model: each contestant gets one query per question, the page is saved, and a script scores it
against keys-v4's accept rule and valid messages. Revised after review 1 (reviews/search-bench/REVIEW-1.md).

  python3 -I search_bench.py gates                       store coverage, export volume, tools present (run calls it)
  python3 -I search_bench.py queries                     → reviews/search-bench/queries.json (frozen; no key access)
  python3 -I search_bench.py run <contestant> [q,q,…]    pages → reviews/search-bench/<contestant>/<q>.json
  python3 -I search_bench.py score [q,q,…]               → reviews/search-bench/score.json and the tables on stdout

Decision it feeds: where wcat's search fails to return what matches (the owner: wcat must return everything that
matches), to fix those before the smaller agent bench. Primary metric: L1 pass on wcat-main against qmd-query (qmd at
its documented best). A gap of 2 or fewer of the scored questions is a tie. No threshold gates a release.

Contestants (same machine, same data, jail with no network, store and index behind a throwaway overlay):
- wcat-main     the product as it ships on current main: cli-core 574aaba (3.22.7) + wirecat f36a19c (3.15.8), local
                build; `wcat search all "<question>" --compact`, the question as the user typed it (wcat's skill says
                to pass the owner's words as they are). Ranked.
- wcat-pinned   development arm: cli-core bench/w4-core 2d8b113 + wirecat bench/w4-hints-off 6d25aa3 (fix A's base).
- wcat-fixA     development arm: cli-core bench/later-answers 3535e72 on that base. In-sample: fix A was built from
                misses on these questions. Compared with wcat-pinned only, never ranked.
- qmd-query     qmd 2.9.0, its documented default: a structured query (`intent:` and `vec:` = the question, `lex:` = up
                to 3 of the question's stems, see queries()), built by script before any page, no key access. Ranked.
- qmd-search    qmd 2.9.0 BM25: up to 2 of the question's stems, rarest first while they still match 20 documents
                (qmd ANDs every word, so a whole sentence finds nothing), built by script before any page. Ranked.
- overlap       a lexical-overlap reference, not a tool and not a ceiling: how many valid messages share 1 or 2+
                content stems (first 5 letters) with the question. Never ranked; no pass cells.

Reach levels:
- L1, the first page: wcat, a valid message printed as a hit or a `later:` record; qmd, a valid message whose start
  (its first 40 characters) shows in a returned snippet.
- L2, the page plus the reads it offers, run or read by script: wcat, every `# next:` command the page prints; qmd,
  the top 3 returned chat-day documents read whole (`qmd get`), about what an agent opens. L2 tokens are counted.

Scoring (accept rule; none/unclear questions excluded and counted apart):
- one / any / explanations>=1: at least one valid message reached;
- list>=N%: items reached ÷ items >= N%, an item reached when any of its messages is (ITEMS below, from the key's
  accept_items, written before any page);
- latest: the newest valid message (by date, then id) reached (the key allows an older value next to it).
Two scorings: the valid list both key opinions agreed (primary), and valid plus the one-opinion extras still pending
the owner (`pending_refs`). Tables split owner_review questions. Units: wcat ranks count every top-level hit line;
qmd ranks count documents.
"""
import concurrent.futures
import hashlib
import json
import os
import re
import shlex
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import find1_measure as f1  # noqa: E402
import idea6  # noqa: E402
import w4_pages  # noqa: E402

# SB_KEYS=v5 scores keys-v5 (94 questions, 2026-12-16) into reviews/search-bench-v5; the default is the v4 run.
KEY_SET = os.environ.get("SB_KEYS", "v4")
# v5.1 (owner ruling on question 6, 2026-12-17) changed no question text, so it reads and writes v5's pages.
OUT = ROOT / "reviews" / ("search-bench" if KEY_SET == "v4" else f"search-bench-{KEY_SET.split('.')[0]}")
KEYS = ROOT / f"keys-{KEY_SET}.json"
# Extra wcat builds under test, as name=prefix pairs (SB_WCAT="wcat-cand1=wcat-sv-…,…"); never ranked.
EXTRA_WCAT = dict(p.split("=", 1) for p in os.environ.get("SB_WCAT", "").split(",") if p)
# Their bench switches, as JSON {contestant: {VAR: value}} (SB_WCAT_ENV); the candidate builds read WCAT_BENCH_*.
WCAT_ENV = json.loads(os.environ.get("SB_WCAT_ENV", "{}"))
TOOLS = ROOT / "tools"
WCAT = {"wcat-main": "wcat-sv-574aaba-f36a19c", "wcat-pinned": "wcat-w4-2d8b113-6d25aa3",
        "wcat-fixA": "wcat-w4-3535e72-6d25aa3", **EXTRA_WCAT}
QMD = ("qmd-query", "qmd-search")
RANKED = ("wcat-main", "qmd-query", "qmd-search")
QMD_PREFIX = TOOLS / "r3-more" / "qmd-2.9.0"
QMD_MODELS = TOOLS / "r3-more" / "qmd-cache"
QMD_STORE = ROOT / "stores" / "full" / "qmd-md-session"
RECORDS = ROOT / "data" / "full" / "records.jsonl"
MD = ROOT / "data" / "full" / "md"
TOKENIZER = TOOLS / "gpt-tokenizer-4.1.0" / "node_modules" / "gpt-tokenizer"
REF = re.compile(r"msg:telegram/\d+/(-?\d+)/(\d+)")
QMD_DOC = re.compile(r"qmd://archive/(\d+)/(\d{4}-\d\d-\d\d)\.md")
QMD_L2_DOCS = 3
FLOOR = 20  # documents a qmd query must still match: one page (-n 20)
WORKERS = 3
HARNESS_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16]  # the code this process loaded
# list>=N% questions: the key's accept_items, item index → its message ids (written from the keys, before any page;
# private, next to the keys).
ITEMS = json.loads((ROOT / ("items.json" if KEY_SET == "v4" else f"items-{KEY_SET}.json")).read_text())
# keys-v5's new latest questions list the current value's messages as valid and the superseded ones as `older`, so
# reaching any valid message passes; question 5 (from v4) lists every value as valid, so it needs the newest one.
LATEST_CURRENT_ONLY = {q for q, v in json.loads(KEYS.read_text()).items() if "older" in v}
STOP = set("что как кто где когда это был была было были есть или для про его она они мне меня там тут вот так уже еще "
           "ещё может можно который которая которые если чтобы тоже какой какая какие какую вроде кто-то писал "
           "the and for with that this what who how when from".split())


def sha(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def raw_chat(chat: str) -> str:
  """The export's chat id for a store chat id: -100<id> (supergroups, channels) and -<id> (basic groups) → <id>."""
  return chat[4:] if chat.startswith("-100") else chat.lstrip("-")


def questions(only: str | None = None) -> dict:
  keys = json.loads(KEYS.read_text())
  picked = {q: v for q, v in keys.items() if v["accept"] not in ("none", "unclear")}
  return {q: picked[q] for q in only.split(",")} if only else picked


def words(text: str) -> list[str]:
  return [w for w in re.findall(r"[a-zа-яё0-9]+", text.lower()) if len(w) >= 4 and w not in STOP]


def stems(text: str) -> set:
  return {w[:5] for w in words(text)}


# ---------------------------------------------------------------- gates and queries


def gates() -> None:
  """Setup gates (runbook): every valid message of the scored questions is in the store copy and the export, the
  export and the store hold the same number of messages, and the tokenizer is present."""
  qs = questions()
  refs = {(v["chat"], v["message_id"]) for item in qs.values() for v in item["valid"]}
  con = sqlite3.connect(f"file:{idea6.STORE_DB}?mode=ro&immutable=1", uri=True)
  missing = [r for r in refs if not con.execute(
    "select 1 from messages m join chats c on c.id = m.chat_id where c.external_id = ? and m.external_id = ? "
    "and m.deleted_at is null", r).fetchone()]
  store_n = con.execute("select count(*) from messages").fetchone()[0]
  export_n = sum(1 for _ in RECORDS.open())
  problems = []
  if missing:
    problems.append(f"{len(missing)} of {len(refs)} valid messages not in the store copy: {sorted(missing)[:5]}")
  if store_n != export_n:
    problems.append(f"store {store_n} messages, export {export_n}")
  if not (TOKENIZER / "esm/encoding/o200k_base.js").exists():
    problems.append(f"tokenizer missing at {TOKENIZER}")
  if problems:
    sys.exit("gates failed: " + "; ".join(problems))
  print(f"gates passed: {len(refs)} valid messages in the store copy; {store_n} messages in store and export")


def fts_count(con: sqlite3.Connection, ws: list[str]) -> int:
  """Documents qmd's own BM25 search would return for these words (its query form: every word `"w"*`, ANDed)."""
  match = " AND ".join(f'"{w}"*' for w in ws)
  return con.execute("select count(*) from documents_fts where documents_fts match ?", (match,)).fetchone()[0]


def queries() -> None:
  """qmd's queries, from the question text and qmd's own index only (no key, no page).
  Amendment 2 (2026-12-16, after the amended pilot): qmd ANDs every word and its porter stemmer stems English only,
  so whole Russian words miss their other forms, and rarest-first words narrowed each query to 1 document (median).
  Now the words are the question's 5-letter stems (qmd prefix-matches each), added rarest first only while the AND
  still matches at least FLOOR documents (one full page); with none that reaches FLOOR, the single stem matching the
  most documents under it. qmd search gets at most 2 stems, qmd query's lex: line at most 3.
  Kept: queries.v1.json (whole question words, every word ANDed), queries.v2.json (rarest co-occurring words)."""
  path = OUT / "queries.json"
  if (OUT / "queries.v2.json").exists() and path.exists():
    sys.exit(f"{path} exists (frozen, amendment 2)")
  if path.exists():
    path.rename(OUT / "queries.v2.json")
  con = sqlite3.connect(f"file:{QMD_STORE / 'index.sqlite'}?mode=ro&immutable=1", uri=True)
  out = {}
  for q, v in questions().items():
    ss = list(dict.fromkeys(w[:5] for w in words(v["question"])))
    df = {s: fts_count(con, [s]) for s in ss}
    ranked = sorted([s for s in ss if df[s] >= FLOOR], key=lambda s: df[s])
    picked: list[str] = []
    for s in ranked:
      if len(picked) == 3:
        break
      if fts_count(con, [*picked, s]) >= FLOOR:
        picked.append(s)
    if not picked and any(df.values()):
      picked = [max(ss, key=lambda s: df[s])]
    out[q] = {"qmd-search": " ".join(picked[:2]),
              "qmd-query": f"intent: {v['question']}\nlex: {' '.join(picked)}\nvec: {v['question']}",
              "docs": {"search": fts_count(con, picked[:2]) if picked else 0,
                       "lex": fts_count(con, picked) if picked else 0}}
  OUT.mkdir(parents=True, exist_ok=True)
  path.write_text(json.dumps(out, ensure_ascii=False, indent=1))
  docs = sorted(o["docs"]["search"] for o in out.values())
  lex = sorted(o["docs"]["lex"] for o in out.values())
  print(f"{len(out)} questions → {path}; documents per query, qmd search: min {docs[0]}, median "
        f"{docs[len(docs) // 2]}, under {FLOOR}: {sum(d < FLOOR for d in docs)}; lex: line: min {lex[0]}, median "
        f"{lex[len(lex) // 2]}, under {FLOOR}: {sum(d < FLOOR for d in lex)}")


# ---------------------------------------------------------------- running


def wcat_jail(prefix: str, argv: list[str], env: dict | None = None) -> list[str]:
  path = TOOLS / prefix
  idea6.BUILDS[prefix] = {"prefix": path, "bin": path / "node_modules/.bin", "env": env or {}}
  cmd = idea6.jail(prefix, False, argv)
  extra = ["--ro-bind", str(w4_pages.MMARCO), f"{idea6.INSIDE_MODELS}/text/mmarco"]
  for name in ("@wirecat", "@huggingface"):
    extra += ["--ro-bind", str(w4_pages.ENGINES / name), f"{idea6.INSIDE_MODELS}/../engines/{name}"]
  extra += ["--ro-bind", str(w4_pages.RUNTIME), f"{idea6.INSIDE_MODELS}/runtime/{w4_pages.RUNTIME.name}"]
  i = cmd.index("--chdir")
  return [*cmd[:i], *extra, *cmd[i:]]


def qmd_jail(argv: list[str]) -> list[str]:
  args = ["bwrap", "--die-with-parent", "--new-session", "--unshare-all"]
  for p in f1.SYSTEM_RO:
    if Path(p).exists():
      args += ["--ro-bind", p, p]
  for target, link in (("usr/bin", "/bin"), ("usr/lib", "/lib"), ("usr/lib64", "/lib64")):
    args += ["--symlink", target, link]
  args += ["--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp", "--dir", f1.INSIDE_HOME]
  for d in f1.GPU:
    args += ["--dev-bind-try", d, d]
  for p in f1.GPU_INFO:
    args += ["--ro-bind-try", p, p]
  args += ["--ro-bind", str(f1.NODE), "/opt/node/bin/node", "--ro-bind", str(QMD_PREFIX), "/opt/qmd"]
  args += ["--overlay-src", str(QMD_STORE), "--tmp-overlay", "/opt/qmd-store"]
  args += ["--overlay-src", str(QMD_MODELS), "--tmp-overlay", "/opt/qmd-cache", "--clearenv"]
  env = {"PATH": "/opt/node/bin:/usr/bin:/bin", "HOME": f1.INSIDE_HOME, "TMPDIR": "/tmp", "LANG": "C.UTF-8",
         "TZ": "Europe/London", "DBUS_SESSION_BUS_ADDRESS": "disabled:",
         "XDG_CONFIG_HOME": "/opt/qmd-store/home/.config", "XDG_CACHE_HOME": "/opt/qmd-cache",
         "INDEX_PATH": "/opt/qmd-store/index.sqlite", "NO_COLOR": "1", "ORT_DISABLE_TELEMETRY": "1",
         "HF_HUB_DISABLE_TELEMETRY": "1"}
  for k, v in env.items():
    args += ["--setenv", k, v]
  return [*args, "--chdir", f1.INSIDE_HOME, "--", "/opt/node/bin/node", "/opt/qmd/node_modules/.bin/qmd", *argv]


def execute(cmd: list[str], timeout: int = 900) -> dict:
  started = time.time()
  proc = subprocess.run(cmd, text=True, capture_output=True, timeout=timeout)
  return {"stdout": proc.stdout, "exit": proc.returncode, "seconds": round(time.time() - started, 2),
          "stderr_tail": "\n".join(proc.stderr.strip().splitlines()[-3:])}


def next_commands(stdout: str) -> list[list[str]]:
  out = []
  for line in stdout.splitlines():
    if line.startswith("# next:") and "wcat " in line:
      argv = shlex.split(line[line.index("wcat "):])
      if argv[1:2] in (["messages"], ["search"]):
        out.append(argv)
  return out


def stamp(contestant: str, text: str, query: str) -> dict:
  build = (TOOLS / WCAT[contestant] / "manifest.json") if contestant in WCAT else (QMD_STORE / "session.json")
  return {"harness_sha": HARNESS_SHA, "keys_sha": sha(KEYS), "build_sha": sha(build),
          "question_sha": hashlib.sha256(text.encode()).hexdigest()[:16], "query": query}


def run_one(contestant: str, q: str, text: str, query: str) -> None:
  path = OUT / contestant / f"{q}.json"
  if path.exists():
    return
  if contestant in WCAT:
    argv = ["wcat", "search", "all", query, "--compact"]
    env = WCAT_ENV.get(contestant, {})
    page = execute(wcat_jail(WCAT[contestant], argv, env)) | {"argv": argv, "env": env}
    page["next"] = [execute(wcat_jail(WCAT[contestant], nxt, env)) | {"argv": nxt}
                    for nxt in next_commands(page["stdout"])]
  else:
    argv = [contestant.split("-")[1], query, "-n", "20"]
    page = execute(qmd_jail(argv)) | {"argv": ["qmd", *argv]}
  path.write_text(json.dumps(page | stamp(contestant, text, query), ensure_ascii=False, indent=1))


def run(contestant: str, only: str | None) -> None:
  if contestant not in WCAT and contestant not in QMD:
    sys.exit(f"contestant: {[*WCAT, *QMD]} (overlap is computed in score)")
  gates()
  qs = questions(only)
  frozen = json.loads((OUT / "queries.json").read_text()) if contestant in QMD else {}
  (OUT / contestant).mkdir(parents=True, exist_ok=True)
  store = idea6.STORE_DB.stat()
  before = (store.st_size, store.st_mtime_ns)
  # One at a time for wcat and qmd query: a wcat run copies the 10 GB store into its RAM overlay when it fills the
  # vector index (3 at once ran out of memory, exit 137, pilot 2026-12-16); qmd query loads three local models.
  workers = WORKERS if contestant == "qmd-search" else 1
  with concurrent.futures.ThreadPoolExecutor(workers) as pool:
    jobs = [pool.submit(run_one, contestant, q, v["question"], frozen[q][contestant] if frozen else v["question"])
            for q, v in qs.items()]
    for job in jobs:
      job.result()
  store = idea6.STORE_DB.stat()
  pages = [json.loads((OUT / contestant / f"{q}.json").read_text()) for q in qs]
  failed = sum(p["exit"] != 0 for p in pages)
  empty = sum(not p["stdout"].strip() or p["stdout"].strip() == "No results found." for p in pages)
  print(f"{contestant}: {len(qs)} questions; exit≠0 {failed}; empty {empty}; store "
        f"{'unchanged' if before == (store.st_size, store.st_mtime_ns) else 'CHANGED'}")
  if failed or empty == len(pages) or (contestant in RANKED and empty > len(pages) / 10):
    sys.exit(f"{contestant}: setup error (a failed page is never a miss; more than 10% empty pages in a ranked row "
             "means its queries, not the tool, failed)")


# ---------------------------------------------------------------- reach


def wcat_reach(page: dict) -> tuple[list[set], set]:
  """Per hit rank, the refs that hit shows (itself and its later: records); and L2's extra refs."""
  ranks: list[set] = []
  chat = None  # a page whose hits are all in one chat prints `# ref: msg:telegram/<acct>/<chat>/<id>` once, then `#<id> · …`
  for line in page["stdout"].splitlines():
    if not line.strip():
      continue
    if m := re.match(r"^# ref: msg:telegram/\d+/(-?\d+)/<id>", line):
      chat = m[1]
      continue
    short = re.match(r"^\s*(?:later: )?#(\d+) · ", line)
    if line.startswith("#") and not short:
      continue
    m = REF.search(line)
    ref = f"{m[1]}/{m[2]}" if m else (f"{chat}/{short[1]}" if short and chat else None)
    if not line.startswith(" "):
      # Every top-level line is one hit (a message, a person, a chat…): ranks count what the reader scans.
      ranks.append({ref} if ref and (line.startswith("msg:") or short) else set())
    elif ref and ranks:
      ranks[-1].add(ref)
  extra: set = set()
  for nxt in page.get("next", []):
    chat = None
    for line in nxt["stdout"].splitlines():
      if m := re.match(r"^# ref: msg:telegram/\d+/(-?\d+)/<id>", line):
        chat = m[1]
      elif chat and (m := re.match(r"^#(\d+) · ", line)):
        extra.add(f"{chat}/{m[1]}")
      for m in REF.finditer(line):
        extra.add(f"{m[1]}/{m[2]}")
  return ranks, extra


def qmd_docs(page: dict) -> list[tuple[tuple[str, str], str]]:
  out = []
  for block in re.split(r"(?=qmd://archive/)", page["stdout"]):
    if m := QMD_DOC.match(block):
      out.append(((m[1], m[2]), " ".join(block.split())))
  return out


def qmd_reach(page: dict, refs: dict, where: dict) -> tuple[list[set], set]:
  """L1: per returned document, the valid messages whose start shows in its snippet. L2: every valid message in the
  top QMD_L2_DOCS documents."""
  ranks: list[set] = []
  extra: set = set()
  for i, (doc, flat) in enumerate(qmd_docs(page)):
    shown = set()
    for ref, text in refs.items():
      if where.get(ref) == doc:
        if i < QMD_L2_DOCS:
          extra.add(ref)
        start = " ".join(text.split())[:40]
        if start and start in flat:
          shown.add(ref)
    ranks.append(shown)
  return ranks, extra


def overlap(qs: dict, extras: dict) -> dict:
  """Per question: export messages sharing a content stem with the question, and per valid message its shared stems."""
  want = {q: stems(v["question"]) for q, v in qs.items()}
  valid = {q: {f"{raw_chat(c)}/{m}" for c, m in (r.split("/") for r in extras[q])} for q in qs}
  matches = dict.fromkeys(qs, 0)
  shared: dict = {q: {} for q in qs}
  with RECORDS.open() as handle:
    for line in handle:
      r = json.loads(line)
      ws = stems(r.get("text") or "")
      if not ws:
        continue
      ref = f"{r['chat']}/{r['id']}"
      for q, s in want.items():
        n = len(s & ws)
        if n:
          matches[q] += 1
          if ref in valid[q]:
            shared[q][ref] = n
  return {q: {"matches": matches[q], "valid": len(valid[q]), "share1": len(shared[q]),
              "share2": sum(n >= 2 for n in shared[q].values())} for q in qs}


# ---------------------------------------------------------------- scoring


def rule_pass(q: str, rule: str, valid: list[dict], reached: set) -> bool:
  refs = [f"{v['chat']}/{v['message_id']}" for v in valid]
  if rule.startswith("list"):
    n = int(re.search(r"(\d+)%", rule)[1])
    items = ITEMS[q]
    ref_of = {v["message_id"]: f"{v['chat']}/{v['message_id']}" for v in valid}
    got = sum(any(ref_of.get(m) in reached for m in item) for item in items)
    return got / len(items) * 100 >= n
  if rule == "latest" and q in LATEST_CURRENT_ONLY:
    # keys-v5's new latest questions list only messages carrying the current value; older ones sit in "older".
    return any(r in reached for r in refs)
  if rule == "latest":
    newest = max(valid, key=lambda v: (v["date"], int(v["message_id"])))
    return f"{newest['chat']}/{newest['message_id']}" in reached
  return any(r in reached for r in refs)


def tokens(texts: dict) -> dict:
  """o200k_base tokens per text, through gpt-tokenizer 4.1.0 in node (one call)."""
  if not TOKENIZER.exists():
    sys.exit(f"tokenizer missing at {TOKENIZER}")
  script = ("const {encode}=await import(process.argv[1]+'/esm/encoding/o200k_base.js');let d='';"
            "for await (const c of process.stdin) d+=c;const o={};for (const [k,v] of Object.entries(JSON.parse(d)))"
            " o[k]=encode(v).length;process.stdout.write(JSON.stringify(o))")
  proc = subprocess.run([str(f1.NODE), "--input-type=module", "-e", script, str(TOKENIZER)], text=True,
                        input=json.dumps(texts), capture_output=True, check=True)
  return json.loads(proc.stdout)


def where_index(refs: set) -> tuple[dict, dict]:
  """ref → its qmd chat-day document (export chat id, local date), and ref → its export text."""
  wanted = {(raw_chat(r.split("/")[0]), r.split("/")[1]): r for r in refs}
  doc, text = {}, {}
  with RECORDS.open() as handle:
    for line in handle:
      r = json.loads(line)
      ref = wanted.get((str(r["chat"]), str(r["id"])))
      if ref:
        doc[ref] = (str(r["chat"]), r["date"][:10])
        text[ref] = r.get("text") or ""
  return doc, text


def score(only: str | None) -> None:
  qs = questions(only)
  pending = {q: [*v["pending_refs"]["mine only"], *v["pending_refs"]["second only"]] for q, v in qs.items()}
  all_refs = {f"{v['chat']}/{v['message_id']}" for item in qs.values() for v in item["valid"]}
  all_refs |= {r for refs in pending.values() for r in refs}
  where, texts = where_index(all_refs)
  frozen = json.loads((OUT / "queries.json").read_text())
  rows: dict = {}
  for contestant in [*WCAT, *QMD]:
    pages = {}
    for q in qs:
      path = OUT / contestant / f"{q}.json"
      if path.exists():
        page = json.loads(path.read_text())
        if page.get("question_sha") != hashlib.sha256(qs[q]["question"].encode()).hexdigest()[:16]:
          sys.exit(f"{path}: made for another question text")
        # A page depends on the build, the question text and (qmd) the frozen query, not on the keys.
        if page.get("build_sha") != stamp(contestant, qs[q]["question"], page["query"])["build_sha"]:
          sys.exit(f"{path}: build_sha differs from the current build")
        if contestant in QMD and page["query"] != frozen[q][contestant]:
          sys.exit(f"{path}: query differs from the frozen queries.json")
        if page["exit"] != 0:
          sys.exit(f"{path}: exit {page['exit']}: a setup error, not a miss")
        pages[q] = page
    l2_texts = {}
    for q, page in pages.items():
      if contestant in WCAT:
        l2_texts[q] = "".join(n["stdout"] for n in page.get("next", []))
      else:
        l2_texts[q] = "".join((MD / chat / f"{day}.md").read_text() for (chat, day), _ in qmd_docs(page)[:QMD_L2_DOCS]
                              if (MD / chat / f"{day}.md").exists())
    tok = tokens({f"1:{q}": p["stdout"] for q, p in pages.items()} | {f"2:{q}": t for q, t in l2_texts.items()})
    for q, page in pages.items():
      item = qs[q]
      valid = item["valid"]
      refs = [f"{v['chat']}/{v['message_id']}" for v in valid]
      if contestant in WCAT:
        ranks, extra = wcat_reach(page)
      else:
        ranks, extra = qmd_reach(page, {r: texts.get(r, "") for r in [*refs, *pending[q]]}, where)
      l1 = set().union(*ranks) if ranks else set()
      l2 = l1 | extra
      ref_of = {v["message_id"]: f"{v['chat']}/{v['message_id']}" for v in valid}
      with_pending = valid + [{"chat": r.split("/")[0], "message_id": r.split("/")[1], "date": ""}
                              for r in pending[q]]
      rows.setdefault(contestant, {})[q] = {
        "rule": item["accept"], "valid": len(refs), "owner_review": item.get("owner_review", False),
        "held_out": item.get("set") == "new17",
        "L1": rule_pass(q, item["accept"], valid, l1), "L2": rule_pass(q, item["accept"], valid, l2),
        "L1+pending": rule_pass(q, item["accept"], with_pending, l1) if item["accept"] != "latest" else None,
        "first_rank": next((i + 1 for i, s in enumerate(ranks) if s & set(refs)), None),
        "recall@20": round(len(set().union(*ranks[:20]) & set(refs)) / len(refs), 3) if ranks else 0.0,
        "reached_L1": len(set(refs) & l1), "reached_L2": len(set(refs) & l2),
        "tokens_L1": tok.get(f"1:{q}", 0), "tokens_L2": tok.get(f"2:{q}", 0), "next_reads": len(page.get("next", [])),
        "empty": not page["stdout"].strip() or page["stdout"].strip() == "No results found.",
        # list questions: items with at least one message reached at L2, and the item count.
        "items_L2": [sum(any(ref_of.get(m) in l2 for m in item) for item in ITEMS[q]), len(ITEMS[q])]
                    if q in ITEMS else None,
        # qmd only: rank of the first returned chat-day document that holds a valid message (shown or not).
        "first_doc_rank": None if contestant in WCAT else next(
          (i + 1 for i, (doc, _) in enumerate(qmd_docs(page)) if doc in {where.get(r) for r in refs}), None)}
  rows["overlap"] = overlap(qs, {q: [f"{v['chat']}/{v['message_id']}" for v in item["valid"]]
                                 for q, item in qs.items()})
  OUT.mkdir(parents=True, exist_ok=True)
  (OUT / "score.json").write_text(json.dumps(rows, indent=1))
  table(rows, qs)


def kind(rule: str) -> str:
  return rule.split(">=")[0]


def table(rows: dict, qs: dict) -> None:
  print("| contestant | questions | L1 pass | L2 pass | L1, valid + pending | first valid at rank 1 | in top 10 | "
        "mean recall@20 | tokens L1, mean | tokens L1+L2, mean | empty pages |\n|---|---:|---:|---:|---:|---:|---:|---:|"
        "---:|---:|---:|")
  for c in [*WCAT, *QMD]:
    cells = rows.get(c, {})
    n = len(cells)
    if not n:
      continue
    v = cells.values()
    print(f"| {c}{'' if c in RANKED else ' (dev arm)'} | {n} | {sum(x['L1'] for x in v)} | {sum(x['L2'] for x in v)} | "
          f"{sum(bool(x['L1+pending']) for x in v if x['L1+pending'] is not None)} | "
          f"{sum(x['first_rank'] == 1 for x in v)} | {sum(bool(x['first_rank']) and x['first_rank'] <= 10 for x in v)} | "
          f"{sum(x['recall@20'] for x in v) / n:.2f} | {sum(x['tokens_L1'] for x in v) / n:,.0f} | "
          f"{sum(x['tokens_L1'] + x['tokens_L2'] for x in v) / n:,.0f} | {sum(x['empty'] for x in v)} |")
  kinds = sorted({kind(v["accept"]) for v in qs.values()})
  print("\nL1 / L2 pass by accept rule (questions); then owner_review false / true:\n")
  print("| contestant | " + " | ".join(f"{k} ({sum(kind(v['accept']) == k for v in qs.values())})" for k in kinds)
        + " | settled keys | keys under review |\n|---|" + "---:|" * (len(kinds) + 2))
  for c in [*WCAT, *QMD]:
    cells = rows.get(c, {})
    if not cells:
      continue
    parts = []
    for k in kinds:
      sub = [x for x in cells.values() if kind(x["rule"]) == k]
      parts.append(f"{sum(x['L1'] for x in sub)} / {sum(x['L2'] for x in sub)}")
    for flag in (False, True):
      sub = [x for x in cells.values() if x["owner_review"] == flag]
      parts.append(f"{sum(x['L1'] for x in sub)} of {len(sub)}")
    print(f"| {c} | " + " | ".join(parts) + " |")
  if any(x.get("held_out") for cells in rows.values() for x in cells.values() if isinstance(x, dict)):
    print("\nDevelopment set / held-out set (new17), L1 and L2 pass, list items reached at L2, tokens L1+L2 mean:\n")
    print("| contestant | dev L1 | dev L2 | held-out L1 | held-out L2 | dev items | held-out items | dev tokens | "
          "held-out tokens |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for c in [*WCAT, *QMD]:
      cells = rows.get(c, {})
      if not cells:
        continue
      parts = []
      for flag in (False, True):
        sub = [x for x in cells.values() if x["held_out"] == flag]
        parts += [f"{sum(x['L1'] for x in sub)} of {len(sub)}", f"{sum(x['L2'] for x in sub)} of {len(sub)}"]
      parts = [parts[0], parts[1], parts[2], parts[3]]
      for flag in (False, True):
        it = [x["items_L2"] for x in cells.values() if x["held_out"] == flag and x["items_L2"]]
        parts.append(f"{sum(a for a, _ in it)} of {sum(b for _, b in it)}")
      for flag in (False, True):
        sub = [x for x in cells.values() if x["held_out"] == flag]
        parts.append(f"{sum(x['tokens_L1'] + x['tokens_L2'] for x in sub) / max(len(sub), 1):,.0f}")
      print(f"| {c} | " + " | ".join(parts) + " |")
  for c in QMD:
    cells = rows.get(c, {})
    if cells:
      got = [x["first_doc_rank"] for x in cells.values() if x["first_doc_rank"]]
      print(f"\n{c}: a chat-day document holding a valid message returned (any of 20) for {len(got)} of {len(cells)}"
            f" questions, in the top 3 for {sum(r <= 3 for r in got)}")
  ov = rows["overlap"]
  print(f"\noverlap reference: valid messages sharing ≥1 content stem with the question "
        f"{sum(x['share1'] for x in ov.values())} of {sum(x['valid'] for x in ov.values())}, ≥2 "
        f"{sum(x['share2'] for x in ov.values())}; export messages sharing ≥1, median per question "
        f"{sorted(x['matches'] for x in ov.values())[len(ov) // 2]:,}")


if __name__ == "__main__":
  cmd = sys.argv[1] if len(sys.argv) > 1 else ""
  arg = sys.argv[3] if len(sys.argv) > 3 else None
  if cmd == "gates":
    gates()
  elif cmd == "queries":
    queries()
  elif cmd == "run":
    run(sys.argv[2], arg)
  elif cmd == "score":
    score(sys.argv[2] if len(sys.argv) > 2 else None)
  else:
    sys.exit(__doc__)
