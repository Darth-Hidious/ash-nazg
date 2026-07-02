#!/usr/bin/env python3
"""
Two-proximity reverse-snowball lead-gen. Combines:
  (a) STRUCTURAL proximity via RWR/PPR over the shared-address bipartite graph [close-to], and
  (c) LATENT similarity via the firm-embedding HNSW KNN [looks/acts-like].
SPARSE: RWR is an O(edges) power iterate over the (firm<->address) edge list (NEVER a dense N*N matrix);
similarity via the vector index. NOT KNN alone. (b) behavioral-fingerprint leg pending officer/sector edges
(noted, not faked). Output: ranked leads + the "why" (shared-address path AND/OR resemblance) + provenance.
SAFE: read-only. Usage: python3 leadgen_rwr.py "Frag1|Frag2" [K=25]
"""
import sys, redis
from collections import defaultdict

SEEDS = (sys.argv[1] if len(sys.argv) > 1 else "Ludgerus").split("|")
K = int(sys.argv[2]) if len(sys.argv) > 2 else 25
ALPHA, ITERS = 0.85, 25
r = redis.Redis(host="127.0.0.1", port=6380)

def cell(x):
    if isinstance(x, list): return cell(x[0]) if x else None
    return x.decode("utf-8", "ignore") if isinstance(x, bytes) else x
def esc(s): return str(s).replace("\\", "\\\\").replace("'", "\\'")

# --- load the sparse shared-address bipartite graph (bounded: ~5000 edges) ---
rows = r.execute_command("GRAPH.QUERY", "ashnazg",
    "MATCH (f:Firm)-[:AT_ADDRESS]->(a:Address) RETURN f.lei, f.name, a.key")[1]
firm_addrs, addr_firms, name_of = defaultdict(list), defaultdict(list), {}
for row in rows:
    lei, name, key = cell(row[0]), cell(row[1]), cell(row[2])
    if not lei or not key: continue
    firm_addrs[lei].append(key); addr_firms[key].append(lei); name_of[lei] = name

# --- resolve seeds (embedding-optional) + latent KNN per embedded seed ---
seed_leis, seed_names = set(), []
latent = defaultdict(lambda: {"sim": 0.0, "near": [], "name": "", "city": ""})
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
        a = latent[clei]; a["name"] = cname; a["city"] = ccity; a["sim"] += (1 - score); a["near"].append(sname)

# --- (a) RWR/PPR over the bipartite firm<->address graph, personalized on seeds (SPARSE iterate) ---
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

struct = sorted([(f, m) for f, m in r_firm.items() if f not in seed_leis and m > 1e-9],
                key=lambda x: x[1], reverse=True)

def shared_addr_with_seed(clei):
    for a in firm_addrs.get(clei, []):
        for sf in addr_firms[a]:
            if sf in seed_leis: return a, name_of.get(sf, "")
    return None, None

print(f"\nSeed firms: {seed_names}")
print(f"\n[a] STRUCTURAL leads (RWR over shared registered address):")
if not struct:
    print("  (none — seeds have no shared-address neighbours; structural leg empty for this set, falls back to latent)")
for clei, m in struct[:8]:
    key, via = shared_addr_with_seed(clei)
    why = f"shares address '{key}' with seed '{via}'" if key else "address-connected to seeds (transitive)"
    print(f"  {name_of.get(clei,'?'):<46} | RWR {m:.4f} | {why}")

lat = sorted([(clei, a) for clei, a in latent.items() if clei not in seed_leis],
             key=lambda x: (len(x[1]["near"]), x[1]["sim"]), reverse=True)
print(f"\n[c] LATENT leads (firm-embedding resemblance):")
for clei, a in lat[:8]:
    print(f"  {a['name']:<46} | {a['city']:<14} | resembles {len(a['near'])} seed(s) | sim {a['sim']:.2f}")
print(f"\n(provenance: every firm -[:WAS_DERIVED_FROM]-> Source 'gleif'. (b) behavioral-fingerprint leg pending")
print(f" officer/sector edges. This is the (a)+(c) two-proximity — structural + latent, NOT KNN alone.)")
