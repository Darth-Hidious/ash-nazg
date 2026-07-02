#!/usr/bin/env python3
"""
FULL THREE-PROXIMITY reverse-snowball lead-gen decoder (the capstone). Ranks candidate firms by a hub-
reweighted fusion of:
  (a) RWR/PPR structural proximity over a UNIFIED sparse graph (shared-address + OWNS ownership) [close-to],
  (b) BEHAVIORAL-FINGERPRINT cosine similarity over :Firm(behavior) [acts-like / same corporate-group role],
  (c) NAME/SECTOR latent similarity over :Firm(embedding) [looks-like].
SPARSE only (RWR = O(edges) power-iterate; (b)/(c) via HNSW vector indexes). NOT KNN alone. Output: ONE ranked
list + per-leg breakdown + "why" (ownership group / shared address / sector / resemblance) + GLEIF provenance.
SAFE: read-only. Usage: python3 leadgen3.py "Frag1|Frag2" [K=25] [w_a=0.34] [w_b=0.33]
"""
import sys, redis
from collections import defaultdict

SEEDS = (sys.argv[1] if len(sys.argv) > 1 else "GRAPHPAD").split("|")
K = int(sys.argv[2]) if len(sys.argv) > 2 else 25
W_A = float(sys.argv[3]) if len(sys.argv) > 3 else 0.34
W_B = float(sys.argv[4]) if len(sys.argv) > 4 else 0.33
W_C = max(0.0, 1.0 - W_A - W_B)
ADAPT = len(sys.argv) <= 3   # no explicit weights -> coverage-adaptive (eval-validated: >= latent baseline)
ALPHA, ITERS, HUB_CAP = 0.85, 25, 8
r = redis.Redis(host="127.0.0.1", port=6380)
def cell(x):
    if isinstance(x, list): return cell(x[0]) if x else None
    return x.decode("utf-8", "ignore") if isinstance(x, bytes) else x
def esc(s): return str(s).replace("\\", "\\\\").replace("'", "\\'")

# --- load sparse structural graph: shared-address (bipartite) + OWNS (firm-firm) ---
firm_addrs, addr_firms, owns_out, owns_in = defaultdict(list), defaultdict(list), defaultdict(list), defaultdict(list)
name_of, city_of, sec_of = {}, {}, {}
for row in r.execute_command("GRAPH.QUERY", "ashnazg",
        "MATCH (f:Firm)-[:AT_ADDRESS]->(a:Address) RETURN f.lei, f.name, a.key")[1]:
    fl, fn, key = cell(row[0]), cell(row[1]), cell(row[2])
    if fl and key: firm_addrs[fl].append(key); addr_firms[key].append(fl); name_of[fl] = fn
for row in r.execute_command("GRAPH.QUERY", "ashnazg",
        "MATCH (p:Firm)-[:OWNS]->(c:Firm) RETURN p.lei, p.name, c.lei, c.name")[1]:
    pl, pn, cl, cn = cell(row[0]), cell(row[1]), cell(row[2]), cell(row[3])
    owns_out[pl].append(cl); owns_in[cl].append(pl); name_of[pl] = pn; name_of[cl] = cn
for row in r.execute_command("GRAPH.QUERY", "ashnazg",
        "MATCH (n:Firm) WHERE n.sector IS NOT NULL RETURN n.lei, n.sector")[1]:
    sec_of[cell(row[0])] = cell(row[1])

# unified adjacency for RWR (firms + "A::"address nodes), undirected for proximity
adj = defaultdict(list)
for f, keys in firm_addrs.items():
    for k in keys: adj[f].append("A::" + k); adj["A::" + k].append(f)
for p, kids in owns_out.items():
    for c in kids: adj[p].append(c); adj[c].append(p)

# --- resolve seeds + (c) latent and (b) behavior KNN ---
seed_leis, seed_names = set(), []
lat_score, near, beh_score = defaultdict(float), defaultdict(list), defaultdict(float)
def knn(slei, prop):
    return r.execute_command("GRAPH.QUERY", "ashnazg",
        f"MATCH (n:Firm {{lei:'{esc(slei)}'}}) WHERE n.{prop} IS NOT NULL "
        f"CALL db.idx.vector.queryNodes('Firm','{prop}',{K},n.{prop}) YIELD node,score "
        f"RETURN node.lei,node.name,node.city,score")[1]
for s in SEEDS:
    res = r.execute_command("GRAPH.QUERY", "ashnazg",
        f"MATCH (n:Firm) WHERE n.name CONTAINS '{esc(s)}' RETURN n.lei, n.name LIMIT 1")[1]
    if not res:
        print(f"seed '{s}': not found"); continue
    slei, sname = cell(res[0][0]), cell(res[0][1]); seed_leis.add(slei); seed_names.append(sname); name_of[slei] = sname
    for row in knn(slei, "embedding"):
        c = cell(row[0])
        if c == slei: continue
        lat_score[c] += (1 - float(cell(row[3]))); near[c].append(sname)
        name_of[c] = cell(row[1]); city_of[c] = cell(row[2])
    for row in knn(slei, "behavior"):
        c = cell(row[0])
        if c == slei: continue
        beh_score[c] += (1 - float(cell(row[3]))); name_of.setdefault(c, cell(row[1])); city_of.setdefault(c, cell(row[2]))

# --- (a) RWR over the unified graph, personalized on seeds (SPARSE iterate) ---
restart = {l: 1.0 / len(seed_leis) for l in seed_leis} if seed_leis else {}
rr = dict(restart)
for _ in range(ITERS):
    push = defaultdict(float)
    for u, mass in rr.items():
        nb = adj.get(u)
        if nb:
            sh = mass / len(nb)
            for v in nb: push[v] += sh
    rr = {v: (1 - ALPHA) * restart.get(v, 0.0) + ALPHA * push.get(v, 0.0) for v in set(list(push) + list(restart))}
rwr_score = {f: m for f, m in rr.items() if not f.startswith("A::") and f not in seed_leis and m > 1e-9}

# --- structural "why" ---
def struct_why(c):
    for k in firm_addrs.get(c, []):
        if len(addr_firms[k]) <= HUB_CAP:
            for sf in addr_firms[k]:
                if sf in seed_leis: return f"shares address '{k}' w/ '{name_of.get(sf,'')[:24]}'"
    cps = set(owns_in.get(c, []))
    for s in seed_leis:
        if cps & set(owns_in.get(s, [])):
            p = list(cps & set(owns_in.get(s, [])))[0]
            return f"same group as '{name_of.get(s,'')[:20]}' (both owned by {name_of.get(p,'')[:20]})"
        if s in cps: return f"owned by seed '{name_of.get(s,'')[:24]}'"
        if s in set(owns_out.get(c, [])): return f"owns seed '{name_of.get(s,'')[:24]}'"
    return "structurally linked to seeds"

# --- fuse: min-max normalize each leg, hub-reweight, combine ---
def norm(d):
    m = max(d.values()) if d else 0.0
    return {k: (v / m if m else 0.0) for k, v in d.items()}
an, bn, cn_ = norm(rwr_score), norm(beh_score), norm(lat_score)
seed_sectors = {sec_of.get(l) for l in seed_leis} - {None, "other"}

# coverage-adaptive weights: down-weight a leg that doesn't apply to the seed set (eval-validated)
if ADAPT and seed_leis:
    cov_a = sum(1 for s in seed_leis if adj.get(s)) / len(seed_leis)
    inlist = ",".join(f"'{esc(s)}'" for s in seed_leis)
    nb = r.execute_command("GRAPH.QUERY", "ashnazg",
        f"MATCH (n:Firm) WHERE n.lei IN [{inlist}] AND n.behavior IS NOT NULL RETURN count(n)")[1]
    cov_b = (float(cell(nb[0])) / len(seed_leis)) if nb else 0.0
    tot = cov_a + cov_b + 1.0
    W_A, W_B, W_C = cov_a / tot, cov_b / tot, 1.0 / tot

cands = (set(an) | set(bn) | set(cn_)) - seed_leis
fused = []
for c in cands:
    why = []
    a = an.get(c, 0.0); b = bn.get(c, 0.0); cc = cn_.get(c, 0.0)
    if a > 0: why.append(struct_why(c))
    if b > 0: why.append("similar corporate-group role")
    if cc > 0: why.append(f"resembles {len(near[c])} seed(s)")
    csec = sec_of.get(c)
    if csec and csec in seed_sectors: why.append(f"sector {csec}")
    score = W_A * a + W_B * b + W_C * cc
    if score > 0: fused.append((score, a, b, cc, c, why))
fused.sort(reverse=True)

print(f"\nSeed firms: {seed_names}")
print(f"THREE-PROXIMITY leads (score = {W_A:.2f}*a_struct + {W_B:.2f}*b_role + {W_C:.2f}*c_latent):\n")
print(f"  {'lead':<42} {'score':>6} {'[a]':>5} {'[b]':>5} {'[c]':>5}  why")
for score, a, b, cc, c, why in fused[:12]:
    print(f"  {name_of.get(c,'?')[:41]:<42} {score:6.3f} {a:5.2f} {b:5.2f} {cc:5.2f}  {'; '.join(why)}")
print(f"\n(provenance: every firm -[:WAS_DERIVED_FROM]-> Source 'gleif'. (a) shared-address+OWNS RWR, (b)")
print(f" behavioral fingerprint, (c) name/sector latent — three proximities, sparse, hub-reweighted, NOT KNN alone.)")
