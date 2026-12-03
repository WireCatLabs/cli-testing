"""pairs.py <size> <query> [k]: replays the query as an OR of every k-word group of its words (k=2 by default)."""
import itertools
import os
import subprocess
import sys

size, query = sys.argv[1], sys.argv[2]
k = int(sys.argv[3]) if len(sys.argv) > 3 else 2
words = [w.strip("?,.!«»") for w in query.split() if len(w.strip("?,.!«»")) > 2]
text = " OR ".join("(" + " ".join(group) + ")" for group in itertools.combinations(words, k))
print(len(words), "words,", text.count("(") , "groups")
subprocess.run(["/var/tmp/wcat-gap2/h/rank.sh", size, text, "100"], env={**os.environ, "SHOW": os.environ.get("SHOW", "3")})
