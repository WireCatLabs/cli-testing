import os, sqlite3, sys, json

db, row, q = sys.argv[1], sys.argv[2], sys.argv[3]
R = os.environ["WCAT_REAL_R1_DIR"]
k2 = json.load(open(R + "/keys-v2.json"))
un = json.load(open(R + "/unans.json"))
print("KEY:", json.dumps(k2.get(q) or un.get(q), ensure_ascii=False)[:1500])
r = json.load(open(f"{R}/runs/full/full-run/trials/{row}/{q}/result.json"))
print("ANSWER:", r["answer"][:2000])
c = sqlite3.connect(db)
cols = [x[1] for x in c.execute("pragma table_info(messages)")]
for role, content, tc in c.execute("select role, content, tool_calls from messages order by rowid"):
    content = content or ""
    if role == "system":
        continue
    lim = 1500 if role == "tool" else 800
    print(f"--- {role}: {content[:lim]}")
    if tc:
        print("    CALL:", tc[:300])
