#!/usr/bin/env python3
"""
Reverse-snowball lead-gen decoder over the German firm latent fabric.
Seed = a SET of "known-good clients" (firm name fragments or LEIs). For each seed, KNN over the latent
fabric; AGGREGATE across the set -> rank candidate leads by CROSS-SEED AGREEMENT (how many of your good
firms it resembles) x similarity. This is reverse-snowball over a set, NOT single-firm KNN.
Output: ranked leads + the "why" + GLEIF provenance.
Honest scope: this is the (c) "looks/acts-like" leg (the workhorse). (a) RWR over ownership + (b) the
structural behavioral fingerprint need ownership/structural edges, which GLEIF lacks for a random sample
(enrichment/news = the deeper fabric). SAFE: read-only.
Usage: python3 leadgen.py "Frag1|Frag2|Frag3" [K=25]
"""
import sys, redis
from collections import defaultdict

SEEDS = (sys.argv[1] if len(sys.argv) > 1 else "Steuerberatung").split("|")
K = int(sys.argv[2]) if len(sys.argv) > 2 else 25
r = redis.Redis(host="127.0.0.1", port=6380)

def cell(x):
    if isinstance(x, list): return cell(x[0]) if x else None
    return x.decode("utf-8", "ignore") if isinstance(x, bytes) else x
def esc(s): return str(s).replace("\\", "\\\\").replace("'", "\\'")

seed_leis, seed_names = set(), []
agg = defaultdict(lambda: {"sim": 0.0, "near": [], "name": "", "city": ""})
for s in SEEDS:
    q = (f"MATCH (n:Firm) WHERE n.name CONTAINS '{esc(s)}' AND n.embedding IS NOT NULL WITH n LIMIT 1 "
         f"CALL db.idx.vector.queryNodes('Firm','embedding',{K},n.embedding) YIELD node,score "
         f"RETURN n.lei, n.name, node.lei, node.name, node.city, score")
    try:
        rows = r.execute_command("GRAPH.QUERY", "ashnazg", q)[1]
    except Exception as ex:
        print(f"seed '{s}': query failed ({ex})"); continue
    if not rows:
        print(f"seed '{s}': no embedded firm matched"); continue
    slei = cell(rows[0][0]); sname = cell(rows[0][1])
    seed_leis.add(slei); seed_names.append(sname)
    for row in rows:
        clei, cname, ccity, score = cell(row[2]), cell(row[3]), cell(row[4]), float(cell(row[5]))
        if clei == slei: continue
        a = agg[clei]; a["name"] = cname; a["city"] = ccity
        a["sim"] += (1.0 - score); a["near"].append(sname)

leads = [(clei, a) for clei, a in agg.items() if clei not in seed_leis]
# rank: CROSS-SEED AGREEMENT first (resembles more of your good firms), then total similarity
leads.sort(key=lambda x: (len(x[1]["near"]), x[1]["sim"]), reverse=True)

print(f"\nKnown-good seed firms: {seed_names}")
print(f"-> top reverse-snowball leads (resemble your client set across the latent fabric):\n")
for clei, a in leads[:10]:
    why = f"resembles {len(a['near'])} of your seed firms"
    print(f"  {a['name']:<48} | {a['city']:<16} | {why} | sim {a['sim']:.2f} | LEI {clei}")
print(f"\n(provenance: every firm -[:WAS_DERIVED_FROM]-> Source 'gleif'. (a) RWR + (b) structural fingerprint")
print(f" pending ownership/enrichment edges — this is the latent (looks/acts-like) leg, the workhorse.)")
