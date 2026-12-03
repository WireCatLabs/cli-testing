import collections
import json
import sqlite3
import sys

DB, WORLD = sys.argv[1], sys.argv[2]
data = json.load(open(WORLD))
world = data["people"] + [data["owner"]]
by_name = {p["name"]: p["key"] for p in world}
keys = {p["key"] for p in world}
disagree = []


def truth(provider, external_id, name):
    key = by_name.get(name, f"?{provider}:{name}")
    if provider == "email":
        spelled = external_id.split("@")[0].replace(".", "_").replace("-", "_")
        if spelled in keys and spelled != key:
            disagree.append((external_id, name))
    return key


db = sqlite3.connect(DB)
rows = db.execute(
    "SELECT l.person_id, i.provider, i.external_id, i.name FROM identities i "
    "JOIN identity_links l ON l.identity_id = i.id"
).fetchall()
persons = collections.defaultdict(list)
for person, provider, external_id, name in rows:
    persons[person].append((provider, truth(provider, external_id, name or "")))

multi = {p: ids for p, ids in persons.items() if len({prov for prov, _ in ids}) > 1}
wrong = {p: ids for p, ids in multi.items() if len({key for _, key in ids}) > 1}
by_truth = collections.defaultdict(set)
for p, ids in persons.items():
    for _, key in ids:
        by_truth[key].add(p)
split = {k: ps for k, ps in by_truth.items() if len(ps) > 1}
print(f"persons {len(persons)}; joined across sources {len(multi)}; wrong joins {len(wrong)}; real people still split {len(split)}")
print(f"mail addresses whose spelling names another world person than their name: {disagree}")
for p, ids in wrong.items():
    print("WRONG", p, ids)
for k, ps in split.items():
    print("SPLIT", k, sorted(ps))
