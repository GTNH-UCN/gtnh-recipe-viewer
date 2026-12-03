#!/usr/bin/env python3
"""Generate Chinese fluid name map for RecEx unlocalized fluids.

Runs on Deck where the GTNH translation repo lives.
Inputs: fluids-distinct.json {fluid_id: lN}
Output: fluid-map.json {fluid_id: chinese_name} + stats printed.
Strategies in priority order:
  A1 direct fluid.* entry (exact id match, from all zh_CN.lang)
  A2 direct fluid.* entry (case-insensitive / normalized match)
  A3 reversed old-style fluid.<mat>.molten entry for new molten.<mat>
  B1 Material.* dict: molten.<mat> -> 熔融<zh>
  B2 Material.* dict: plasma.<mat> -> <zh>等离子体
  B3 Material.* dict: plain <mat> -> <zh>
  C1 cell item names: item.*.cell.<key>.name / *.cell.<key>.name stripping 单元
"""
import json, re, sys, glob, os
from collections import Counter

REPO = os.path.expanduser("~/dev/translation-of-gtnh")
FLUIDS = sys.argv[1] if len(sys.argv) > 1 else "/tmp/fluids-distinct.json"
OUT = sys.argv[2] if len(sys.argv) > 2 else "/tmp/fluid-map.json"

def norm(s):
    return "".join(ch for ch in s.lower() if ch.isalnum())

def parse_lang_file(path):
    d = {}
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                d[k.strip()] = v.strip()
    except OSError:
        pass
    return d

def parse_gregtech_cfg(path):
    # format: S:Material.xxx=Name  or S:"Material.xxx,yyy"=Name, indented, inside braces
    d = {}
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line.startswith("S:"):
                continue
            body = line[2:]
            if "=" not in body:
                continue
            k, v = body.split("=", 1)
            k = k.strip().strip('"')
            d[k] = v.strip()
    return d

# --- load all zh_CN.lang fluid entries ---
fluid_exact = {}   # key after fluid. -> zh
fluid_ci = {}
fluid_norm = {}
cell_norm = {}     # norm(key) -> zh name without 单元
all_files = glob.glob(os.path.join(REPO, "resources/**/*.lang"), recursive=True) + \
            glob.glob(os.path.join(REPO, "config/**/*.lang"), recursive=True)
def add_fluid(fk, v):
    fluid_exact.setdefault(fk, v)
    fluid_ci.setdefault(fk.lower(), v)
    fluid_norm.setdefault(norm(fk), v)

for path in all_files:
    d = parse_lang_file(path)
    for k, v in d.items():
        if k.startswith("fluid."):
            add_fluid(k[len("fluid."):], v)
        elif ".fluid." in k:
            add_fluid(k.split(".fluid.", 1)[1], v)
        # cell / unit names: any item.<key>.name = X单元
        m = re.match(r".*\.cell\.([^.]+)\.name$", k)
        if m and v.endswith("单元"):
            cell_norm.setdefault(norm(m.group(1)), v[:-2])
        m2 = re.match(r"item\.(.+)\.name$", k)
        if m2 and v.endswith("单元"):
            cell_norm.setdefault(norm(m2.group(1)), v[:-2])

# --- root cfg-style lang files (S:fluid.* / S:Material.*) ---
mat_cfg_extra = {}
for cfg_name in ("GregTech.lang", "zh_CN_GT5.09.32pre6.lang"):
    p = os.path.join(REPO, cfg_name)
    if os.path.exists(p):
        cfg = parse_gregtech_cfg(p)
        for k, v in cfg.items():
            if k.startswith("fluid."):
                add_fluid(k[len("fluid."):], v)
            if k.startswith("Material."):
                mat_cfg_extra[k] = v
            m2 = re.match(r"item\.(.+)\.name$", k)
            if m2 and v.endswith("单元"):
                cell_norm.setdefault(norm(m2.group(1)), v[:-2])

# --- Material dict (zh) ---
mat_cfg = parse_gregtech_cfg(os.path.join(REPO, "GregTech.lang"))
mat_norm = {}
mat_exact = {}
for k, v in list(mat_cfg.items()) + list(mat_cfg_extra.items()):
    if k.startswith("Material.") and not k.endswith(".ChemicalFormula") and ".tooltip" not in k:
        mk = k[len("Material."):]
        mat_exact[mk] = v
        mat_norm.setdefault(norm(mk), v)

# manual verified additions (evidence noted in chat report)
MANUAL = {
    "molten.axonium": "熔融焕律璨金",   # wiki: gt.blockmachines.wire.axonium = 焕律璨金导线
    "plasma.axonium": "焕律璨金等离子体",
    "potion.vinegar": "醋",             # gt.item.bottle.vinegar / item.vinegarItem = 醋
    "mcguffium": "麦高芬",              # gt.item.mcguffium_239 = 麦高芬239
}
CRACK_PREFIX = [
    ("lightlyhydrocracked", "轻度加氢裂化"), ("lightlysteamcracked", "轻度蒸汽裂化"),
    ("moderatelyhydrocracked", "中度加氢裂化"), ("moderatelysteamcracked", "中度蒸汽裂化"),
    ("severelyhydrocracked", "重度加氢裂化"), ("severelysteamcracked", "重度蒸汽裂化"),
]

print(f"fluid entries: exact={len(fluid_exact)} norm={len(fluid_norm)}; materials={len(mat_norm)}; cells={len(cell_norm)}; lang files={len(all_files)}")

with open(FLUIDS, encoding="utf-8") as f:
    fluids = json.load(f)

result = {}
stats = Counter()
unmatched = []
for fid, ln in fluids.items():
    if not ln or not ln.startswith("fluid."):
        continue  # only unlocalized
    name = None; how = None
    # A1 exact
    if fid in fluid_exact:
        name, how = fluid_exact[fid], "A1_direct_exact"
    # A2 ci / norm
    elif fid.lower() in fluid_ci:
        name, how = fluid_ci[fid.lower()], "A2_direct_ci"
    elif norm(fid) in fluid_norm:
        name, how = fluid_norm[norm(fid)], "A2_direct_norm"
    # A3 reversed molten: fluid.<mat>.molten exists?
    elif fid.startswith("molten."):
        matpart = fid[len("molten."):]
        rev_key = f"{matpart}.molten"
        if rev_key in fluid_exact:
            name, how = fluid_exact[rev_key], "A3_reversed_molten"
        elif norm(rev_key) in fluid_norm:
            name, how = fluid_norm[norm(rev_key)], "A3_reversed_molten_norm"
        elif norm(matpart) in mat_norm:
            name, how = "熔融" + mat_norm[norm(matpart)], "B1_material_molten"
        elif norm(matpart) in cell_norm:
            name, how = "熔融" + cell_norm[norm(matpart)], "C1_cell_molten"
    elif fid.startswith("plasma."):
        matpart = fid[len("plasma."):]
        if norm(matpart) in mat_norm:
            name, how = mat_norm[norm(matpart)] + "等离子体", "B2_material_plasma"
        elif norm(matpart) in fluid_norm:
            base = fluid_norm[norm(matpart)]
            name, how = base + "等离子体", "B2_fluid_plasma"
        elif norm(matpart) in cell_norm:
            name, how = cell_norm[norm(matpart)] + "等离子体", "C1_cell_plasma"
    # B3 plain material
    if name is None and norm(fid) in mat_norm:
        name, how = mat_norm[norm(fid)], "B3_material_plain"
    # C1 cell plain
    if name is None and norm(fid) in cell_norm:
        name, how = cell_norm[norm(fid)], "C1_cell_plain"
    # D cracked pattern: <prefix>.<base>
    if name is None and "." in fid:
        pre, base = fid.split(".", 1)
        for cp, czh in CRACK_PREFIX:
            if norm(pre) == cp:
                base_zh = mat_norm.get(norm(base)) or fluid_norm.get(norm(base)) or cell_norm.get(norm(base))
                if base_zh:
                    name, how = czh + base_zh, "D_cracked_pattern"
                break
    # E manual
    if name is None and fid in MANUAL:
        name, how = MANUAL[fid], "E_manual_verified"
    if name is None:
        # last try: strip common prefixes
        for pre in ("fluid.",):
            pass
        unmatched.append(fid)
        stats["unmatched"] += 1
    else:
        # sanity: name should contain CJK or be a known latin abbreviation; skip if name == key-ish english
        result[fid] = name
        stats[how] += 1

print("stats:", dict(stats))
print(f"matched {len(result)} / {sum(1 for v in fluids.values() if v and v.startswith('fluid.'))} unlocalized")
print("unmatched sample:", unmatched[:120])
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, indent=1, sort_keys=True)
with open(OUT + ".unmatched.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(sorted(unmatched)))
print("written", OUT)
