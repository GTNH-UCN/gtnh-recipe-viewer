#!/usr/bin/env python3
"""Convert RecEx 1.1.6 (GTNewHorizons fork) export -> konradmoesch gtnh-recipe-lib schema.

New item:  {"a": n, "id": "gregtech:gt.metaitem.01", "m": 30640, "lN": "...", "nbt": ...}
Old item:  {"a": n, "uN": "...", "lN": "..."}
New fluid: {"a": n, "id": "biomass", "lN": "..."}
Old fluid: {"a": n, "uN": "...", "lN": "..."}

uN is synthesized as "<id>:<meta>" for items (unique + searchable; the lib only
uses uN for fuzzy search and as a display fallback). Fluids keep their id as uN.
Optionally patches fluid lN from a lang-derived map when lN is still an
unlocalized key (contains a dot / starts with "fluid.").
"""
import json
import sys


def conv_item(e, fluid_map=None):
    out = {"a": e.get("a", 1)}
    iid = e.get("id")
    if iid:
        out["uN"] = f"{iid}:{e.get('m', 0)}"
    elif e.get("lN"):
        out["uN"] = e["lN"]
    if e.get("lN"):
        out["lN"] = e["lN"]
    return out


def conv_fluid(e, fluid_map):
    out = {"a": e.get("a", 0)}
    fid = e.get("id", "")
    out["uN"] = fid
    ln = e.get("lN")
    if ln:
        if fluid_map and (ln.startswith("fluid.") or "." in ln) and fid in fluid_map:
            ln = fluid_map[fid]
        out["lN"] = ln
    return out


def main():
    src_path, dst_path = sys.argv[1], sys.argv[2]
    fluid_map = {}
    if len(sys.argv) > 3:
        with open(sys.argv[3], encoding="utf-8") as f:
            fluid_map = json.load(f)
    with open(src_path, encoding="utf-8") as f:
        data = json.load(f)

    out_sources = []
    for s in data["sources"]:
        ns = {"type": s.get("type", "unknown")}
        if "machines" in s:
            machines = []
            for m in s["machines"]:
                recs = []
                for r in m["recs"]:
                    recs.append({
                        "en": r.get("en", True),
                        "dur": max(r.get("dur", 0), 0),
                        "eut": max(r.get("eut", 0), 0),
                        "iI": [conv_item(e) for e in r.get("iI", [])],
                        "iO": [conv_item(e) for e in r.get("iO", [])],
                        "fI": [conv_fluid(e, fluid_map) for e in r.get("fI", [])],
                        "fO": [conv_fluid(e, fluid_map) for e in r.get("fO", [])],
                    })
                machines.append({"n": m["n"], "recs": recs})
            ns["machines"] = machines
        if "recipes" in s:
            ns["recipes"] = s["recipes"]
        out_sources.append(ns)

    with open(dst_path, "w", encoding="utf-8") as f:
        json.dump({"sources": out_sources}, f, ensure_ascii=False, separators=(",", ":"))
    print("written", dst_path)


if __name__ == "__main__":
    main()
