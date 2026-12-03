#!/usr/bin/env python3
"""Build the web data file from the full converted recipes JSON.

The viewer UI only displays GregTech machine recipes, so the flat sources
(shaped / shapeless / shapedOreDict / smelting) are dropped: they were more
than half of the file and only slowed down download, parsing and memory use.

Usage: python3 make_site_data.py recipes-converted.json site/recipes.json.gz
"""
import gzip
import json
import sys

src, dst = sys.argv[1], sys.argv[2]
data = json.load(open(src, encoding="utf-8"))
gt = [s for s in data["sources"] if s.get("machines")]
out = json.dumps({"sources": gt}, ensure_ascii=False, separators=(",", ":")).encode()
with open(dst, "wb") as f:
    f.write(gzip.compress(out, 9))
print(f"{src} -> {dst}: {len(out)/1e6:.1f} MB json, GT sources only")
