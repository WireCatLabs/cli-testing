"""Compare two `next build` exports of cli-docs: python3 compare-export.py <old out> <new out>

Agent files and the search index must match byte for byte. HTML is compared with <script> blocks and hashed asset
paths removed, because the client chunks get new names whenever the module graph changes. The sitemap is compared as
a set of <url> entries and in order.
"""

import filecmp
import re
import sys
from pathlib import Path

old, new = Path(sys.argv[1]), Path(sys.argv[2])


def files(root: Path) -> set[str]:
    return {str(p.relative_to(root)) for p in root.rglob("*") if p.is_file()}


def html(path: Path) -> str:
    text = re.sub(r"<script\b.*?</script>", "", path.read_text(errors="replace"), flags=re.S)
    return re.sub(r"/_next/static/[^\"' )]*", "NEXT", text)


def urls(path: Path) -> list[str]:
    return re.findall(r"<url>.*?</url>", path.read_text(), flags=re.S)


a, b = files(old), files(new)
print(f"files: old {len(a)}, new {len(b)}, only old {len(a - b)}, only new {len(b - a)}")

agent = sorted(f for f in a & b if f in ("llms.txt", "llms-full.txt") or f.startswith(("llms.mdx/docs/", "api/search/")))
agent_diff = [f for f in agent if not filecmp.cmp(old / f, new / f, shallow=False)]
print(f"agent files and search index: {len(agent)} compared, {len(agent_diff)} differ {agent_diff[:5]}")

pages = sorted(f for f in a & b if f.endswith(".html"))
raw = [f for f in pages if not filecmp.cmp(old / f, new / f, shallow=False)]
visible = [f for f in raw if html(old / f) != html(new / f)]
print(f"html: {len(pages)} compared, {len(raw)} differ raw, {len(visible)} differ without scripts {visible[:5]}")

so, sn = urls(old / "sitemap.xml"), urls(new / "sitemap.xml")
print(f"sitemap: {len(so)} / {len(sn)} entries, same set {sorted(so) == sorted(sn)}, same order {so == sn}")
