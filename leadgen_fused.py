#!/usr/bin/env python3
"""
Reverse-snowball lead-gen — FUSED single hub-reweighted score (the spec's "rank by combo", one list).
Combines (a) STRUCTURAL RWR/PPR over the shared-address graph [close-to] + (c) LATENT firm-embedding KNN
[looks/acts-like] into ONE min-max-normalized, hub-reweighted score. (b) behavioral-fingerprint leg pending
officer/sector edges (flagged, not faked). SPARSE only (RWR O(edges); KNN via vector index). NOT KNN alone.
Output: ONE ranked lead list + combined "why" (shared-address path AND/OR business resemblance) + provenance.
SAFE: read-only. Usage: python3 leadgen_fused.py "Frag1|Frag2" [K=25] [w_a=0.5]
"""
import sys, redis
from collections import defaultdict

SEEDS = (sys.argv[1] if len(sys.argv) > 1 else "Willms|Haensel|MajTax").split("|")
K = int(sys.argv[2]) if len(sys.argv) > 2 else 25
W_A = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5
W_C = 1.0 - W_A
SECTOR_FILTER = (len(sys.argv) > 4 and sys.argv[4] == "1")   # restrict leads to the seeds' sector(s)
ALPHA, ITERS, HUB_CAP = 0.85, 25, 8
r = redis.Redis(host="127.0.0.1", port=6380)

def cell(x):
    if isinstance(x, list): return cell(x[0]) if x else None
    return x.decode("utf-8", "ignore") if isinstance(x, bytes) else x
def esc(s): return str(s).replace("\\", "\\\\").replace("'", "\\'")

# --- sparse shared-address bipartite graph ---
rows = r.execute_command("GRAPH.QUERY", "ashnazg",
    "MATCH (f:Firm)-[:AT_ADDRESS]->(a:Address) RETURN f.lei, f.name, a.key")[1]
firm_addrs, addr_firms, name_of, city_of = defaultdict(list), defaultdict(list), {}, {}
for row in rows:
    lei, name, key = cell(row[0]), cell(row[1]), cell(row[2])
    if not lei or not key: continue
    firm_addrs[lei].append(key); addr_firms[key].append(lei); name_of[lei] = name

# --- sector tags (name-inferred; metadata for "why" + scope, NOT a score leg — would double-count name) ---
sec_of = {}
for row in r.execute_command("GRAPH.QUERY", "ashnazg",
        "MATCH (n:Firm) WHERE n.sector IS NOT NULL RETURN n.lei, n.sector")[1]:
    sec_of[cell(row[0])] = cell(row[1])

# --- resolve seeds + (c) latent KNN ---
seed_leis, seed_names = set(), []
lat_score, near = defaultdict(float), defaultdict(list)
for s in SEEDS:
    res = r.execute_command("GRAPH.QUERY", "ashnazg",
        f"MATCH (n:Firm) WHERE n.name CONTAINS '{esc(s)}' RETURN n.lei, n.name LIMIT 1")[1]
    if not res:
        print(f"seed '{s}': not found"); continue
    slei, sname = cell(res[0][0]), cell(res[0][1]); seed_leis.add(slei); seed_names.append(sname)
    kn = r.execute_command("GRAPH.QUERY", "ashnazg",
        f"MATCH (n:Firm {{lei:'{esc(slei)}'}}) WHERE n.embedding IS NOT NULL "
        f"CALL db.idx.vector.queryNodes('Firm','embedding',{K},n.embedding) YIELD node,score "
        f"RETURN node.lei,node.name,node.city,score")[1]
    for row in kn:
        clei, cname, ccity, score = cell(row[0]), cell(row[1]), cell(row[2]), float(cell(row[3]))
        if clei == slei: continue
        lat_score[clei] += (1 - score); near[clei].append(sname)
        name_of[clei] = cname; city_of[clei] = ccity

seed_sectors = {sec_of.get(l) for l in seed_leis} - {None, "other"}

# --- (a) RWR/PPR over the bipartite graph, personalized on seeds (SPARSE iterate) ---
restart = {lei: 1.0 / len(seed_leis) for lei in seed_leis} if seed_leis else {}
r_firm = dict(restart)
for _ in range(ITERS):
    r_addr = defaultdict(float)
    for f, mass in r_firm.items():
        d = len(firm_addrs.get(f, []))
        if d:
            for a in firm_addrs[f]: r_addr[a] += mass / d
    new = defaultdict(float)
    for a, mass in r_addr.items():
        fs = addr_firms[a]
        for f in fs: new[f] += mass / len(fs)
    r_firm = {f: (1 - ALPHA) * restart.get(f, 0.0) + ALPHA * new.get(f, 0.0)
              for f in set(list(new) + list(restart))}
rwr_score = {f: m for f, m in r_firm.items() if f not in seed_leis and m > 1e-9}

def shared_addr_with_seed(clei):
    for a in firm_addrs.get(clei, []):
        if len(addr_firms[a]) > HUB_CAP:        # hub-reweight: drop mass-registration addresses
            continue
        for sf in addr_firms[a]:
            if sf in seed_leis: return a, name_of.get(sf, "")
    return None, None

# --- fuse: min-max normalize each leg over the candidate union, hub-reweight, combine ---
def norm(d):
    m = max(d.values()) if d else 0.0
    return {k: (v / m if m else 0.0) for k, v in d.items()}
ln, rn = norm(lat_score), norm(rwr_score)
cands = set(ln) | set(rn)
fused = []
for c in cands:
    if c in seed_leis: continue
    why = []
    a_part = rn.get(c, 0.0)
    if a_part > 0:
        key, via = shared_addr_with_seed(c)
        if key: why.append(f"shares address '{key}' w/ seed '{via}'")
        else: a_part = 0.0                       # only count structural if a real (non-hub) path exists
    c_part = ln.get(c, 0.0)
    if c_part > 0:
        why.append(f"resembles {len(near[c])} seed(s)")
    csec = sec_of.get(c)
    if csec and csec in seed_sectors:
        why.append(f"same sector: {csec}")
    if SECTOR_FILTER and seed_sectors and csec not in seed_sectors:
        continue
    score = W_A * a_part + W_C * c_part
    if score > 0:
        fused.append((score, a_part, c_part, c, why))
fused.sort(reverse=True)

print(f"\nSeed firms: {seed_names}")
print(f"FUSED leads (score = {W_A:.1f}*structural + {W_C:.1f}*latent, hub-reweighted):\n")
print(f"  {'lead':<46} {'city':<14} {'score':>6} {'[a]':>5} {'[c]':>5}  why")
for score, a_part, c_part, c, why in fused[:12]:
    print(f"  {name_of.get(c,'?')[:45]:<46} {(city_of.get(c,'') or '')[:13]:<14} {score:6.3f} {a_part:5.2f} {c_part:5.2f}  {'; '.join(why)}")
print(f"\n(provenance: every firm -[:WAS_DERIVED_FROM]-> Source 'gleif'. (b) behavioral-fingerprint leg pending")
print(f" officer/sector edges. Fused (a)+(c) — structural + latent in ONE ranked score, NOT KNN alone.)")
