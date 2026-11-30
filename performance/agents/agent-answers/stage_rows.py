import json, re, statistics, sys
S = re.compile(r"Output has been saved to|Output too large", re.I)
RUNS = "/var/tmp/wcat-lb1/runs"
setup, judge, ids = sys.argv[1], sys.argv[2], sys.argv[3].split(",")
verdict = {x["id"]: x for x in json.load(open(judge))["runs"][setup]["results"]}
def path(run, q):
    ev = [json.loads(l) for l in open(f"{RUNS}/{run}/raw/{q}.stream.jsonl") if l.strip()]
    ts, saved, failed, run_fail, worst, empty = set(), 0, 0, 0, 0, 0
    for e in ev:
        c = (e.get("message") or {}).get("content")
        if not isinstance(c, list): continue
        for x in c:
            if x.get("type") == "tool_use" and x["name"].endswith("tools_search"):
                ts.add(x["id"]); empty += not (x.get("input") or {}).get("query")
            if x.get("type") == "tool_result":
                t = json.dumps(x.get("content"))
                saved += bool(S.search(t))
                if x.get("is_error"): failed += 1; run_fail += 1; worst = max(worst, run_fail)
                else: run_fail = 0
    return saved, failed, worst, empty
old = {"mcp": ("wcat-mcp-before", "wcat-mcp-after2"), "bash": ("wcat-bash-before", "wcat-bash-after")}[setup.split("-")[1]]
calls = []
for q in ids:
    r = json.load(open(f"{RUNS}/{setup}-npm/rows/{q}.json"))
    b = [json.load(open(f"{RUNS}/{o}/rows/{q}.json"))["tool_calls"] for o in old]
    saved, failed, worst, empty = path(f"{setup}-npm", q)
    v = verdict[q]
    calls.append(r["tool_calls"])
    flags = [k for k in ("is_error", "problem", "harness_problem", "answer_key_mentions", "network_calls", "store_bypass", "token_in_transcript") if r.get(k)]
    print(f"{q} correct={v.get('label', v.get('votes'))} calls {b[0]}/{b[1]}/{r['tool_calls']} saved={saved} failed={failed} worst_run={worst} empty_ts={empty} flags={flags} ${r['list_price_usd_estimate']:.4f} model={r['init']['model']}")
print("median calls", statistics.median(calls))
