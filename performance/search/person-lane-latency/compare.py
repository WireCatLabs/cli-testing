"""Compares the hits of two runs' pages, query by query: same refs in the same order, or what moved.

usage: python3 -I compare.py <label a> <label b>
"""

import os
import re
import sys

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "pages")
REF = re.compile(r"^(\S+:\S+) · ")


def refs(label, name):
    with open(f"{OUT}/{label}/{name}", encoding="utf-8") as page:
        return [m.group(1) for line in page if (m := REF.match(line))]


a, b = sys.argv[1], sys.argv[2]
same = 0
for name in sorted(os.listdir(f"{OUT}/{a}"), key=lambda n: (n[0], int(n[1:-4]))):
    first, second = refs(a, name), refs(b, name)
    if first == second:
        same += 1
        continue
    added = [ref for ref in second if ref not in first]
    lost = [ref for ref in first if ref not in second]
    telegram = sum(ref.startswith("msg:telegram/") for ref in second[:3])
    print(f"{name[:-4]}: {len(first)} -> {len(second)} hits; new {len(added)}, gone {len(lost)}; telegram in top 3: {telegram}")
    for ref in added[:3]:
        print(f"   + {ref}")
    for ref in lost[:3]:
        print(f"   - {ref}")
print(f"identical pages: {same}")
