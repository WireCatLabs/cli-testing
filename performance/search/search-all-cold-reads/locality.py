"""How contiguous each table's pages are on disk, from pagemap.csv (see analyze.py)."""
import csv
from collections import defaultdict
seq = defaultdict(list)
for row in csv.reader(open("pagemap.csv")):
  seq[row[1]].append(int(row[0]))
for name in ["vector_index_int8_2_vector_chunks00", "vector_index_int8_1_vector_chunks00", "embeddings", "sqlite_autoindex_embeddings_1", "messages", "documents", "chunks", "messages_fts_data", "message_words_data", "emails"]:
  pages = seq[name]
  walk = sum(1 for a, b in zip(pages, pages[1:]) if b == a + 1) / max(1, len(pages) - 1)
  s = sorted(pages)
  runs = 1 + sum(1 for a, b in zip(s, s[1:]) if b != a + 1)
  span = (s[-1] - s[0] + 1) * 4096 / 1e9
  print(f"{name:40s} {len(pages)*4096/1e6:8.0f} MB  next-in-order-is-next-page {walk*100:5.1f}%  sorted runs {runs:7d} mean run {len(pages)/runs:6.1f} pages  spread over {span:5.1f} GB")
