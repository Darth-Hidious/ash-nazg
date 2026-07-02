#!/usr/bin/env python3
"""
Held-out EVALUATION (the SOTA "beat a baseline" discipline). Reverse-snowball premise: seed known-good
accounts -> recover HIDDEN structurally-similar members. Test: take a known cohort, deterministically split
into seed-half / held-out-half, seed with the seed-half, measure recall@K of the held-out half. Compare:
  BASELINE  = latent-only (name/sector KNN, = leadgen.py)
  FULL      = three-proximity (a RWR + b behavioral fingerprint + c latent, = leadgen3.py)
Leakage-free: held-out firms are never seeded. SAFE: read-only.
Usage: python3 eval.py
"""
import redis
from collections import defaultdict
K_KNN = 25
r = redis.Redis(host="127.0.0.1", port=6380)
def cell(x):
    if isinstance(x, list): return cell(x[0]) if x else None
    return x.decode("utf-8", "ignore") if isinstance(x, bytes) else x
def esc(s): return str(s).replace("\\", "\\\\").replace("'", "\\'")

# --- structural graph (address + owns) for the (a) RWR leg ---
firm_addrs, addr_firms, owns_out = defaultdict(list), defaultdict(list), defaultdict(list)
for row in r.execute_command("GRAPH.QUERY", "ashnazg",
        "MATCH (f:Firm)-[:AT_ADDRESS]->(a:Address) RETURN f.lei, a.key")[1]:
    f, k = cell(row[0]), cell(row[1])
    if f and k: firm_addrs[f].append(k); addr_firms[k].append(f)
for row in r.execute_command("GRAPH.QUERY", "ashnazg",
        "MATCH (p:Firm)-[:OWNS]->(c:Firm) RETURN p.lei, c.lei")[1]:
    owns_out[cell(row[0])].append(cell(row[1]))
adj = defaultdict(list)
for f, ks in firm_addrs.items():
    for k in ks: adj[f].append("A::" + k); adj["A::" + k].append(f)
for p, kids in owns_out.items():
    for c in kids: adj[p].append(c); adj[c].append(p)

def knn(slei, prop):
    try:
        return r.execute_command("GRAPH.QUERY", "ashnazg",
            f"MATCH (n:Firm {{lei:'{esc(slei)}'}}) WHERE n.{prop} IS NOT NULL "
            f"CALL db.idx.vector.queryNodes('Firm','{prop}',{K_KNN},n.{prop}) YIELD node,score "
            f"RETURN node.lei,score")[1]
    except Exception:
        return []

def latent_rank(seeds):
    sc = defaultdict(float)
    for s in seeds:
        for row in knn(s, "embedding"):
            c = cell(row[0])
            if c not in seeds: sc[c] += (1 - float(cell(row[1])))
    return [c for c, _ in sorted(sc.items(), key=lambda x: x[1], reverse=True)]

def has_behavior(seeds):
    if not seeds: return set()
    inlist = ",".join(f"'{esc(s)}'" for s in seeds)
    return {cell(row[0]) for row in r.execute_command("GRAPH.QUERY", "ashnazg",
        f"MATCH (n:Firm) WHERE n.lei IN [{inlist}] AND n.behavior IS NOT NULL RETURN n.lei")[1]}

def components(seeds):
    lat, beh = defaultdict(float), defaultdict(float)
    for s in seeds:
        for row in knn(s, "embedding"):
            c = cell(row[0])
            if c not in seeds: lat[c] += (1 - float(cell(row[1])))
        for row in knn(s, "behavior"):
            c = cell(row[0])
            if c not in seeds: beh[c] += (1 - float(cell(row[1])))
    restart = {l: 1.0 / len(seeds) for l in seeds}
    rr = dict(restart)
    for _ in range(25):
        push = defaultdict(float)
        for u, m in rr.items():
            nb = adj.get(u)
            if nb:
                sh = m / len(nb)
                for v in nb: push[v] += sh
        rr = {v: 0.15 * restart.get(v, 0.0) + 0.85 * push.get(v, 0.0) for v in set(list(push) + list(restart))}
    rwr = {f: m for f, m in rr.items() if not f.startswith("A::") and f not in seeds and m > 1e-9}
    def nm(d):
        mx = max(d.values()) if d else 0.0
        return {k: (v / mx if mx else 0.0) for k, v in d.items()}
    # coverage = fraction of seeds for which each structural leg even APPLIES
    cov_a = sum(1 for s in seeds if adj.get(s)) / len(seeds)
    cov_b = len(has_behavior(seeds)) / len(seeds)
    return nm(rwr), nm(beh), nm(lat), cov_a, cov_b

def fuse(an, bn, cn, wa, wb, wc, seeds):
    cands = (set(an) | set(bn) | set(cn)) - set(seeds)
    sc = {c: wa * an.get(c, 0) + wb * bn.get(c, 0) + wc * cn.get(c, 0) for c in cands}
    return [c for c, _ in sorted(sc.items(), key=lambda x: x[1], reverse=True)]

def recall_at(ranked, held, K):
    return len(set(ranked[:K]) & held) / len(held) if held else 0.0

def cohort(label, leis):
    leis = sorted(set(leis))
    seeds = {l for i, l in enumerate(leis) if i % 2 == 0}
    held = {l for i, l in enumerate(leis) if i % 2 == 1}
    an, bn, cn, cov_a, cov_b = components(seeds)
    base = fuse(an, bn, cn, 0, 0, 1, seeds)                       # latent-only
    equal = fuse(an, bn, cn, 0.34, 0.33, 0.33, seeds)            # fixed equal weights
    wa, wb, wc = cov_a, cov_b, 1.0                                # coverage-adaptive
    tot = wa + wb + wc
    adapt = fuse(an, bn, cn, wa / tot, wb / tot, wc / tot, seeds)
    print(f"\n[{label}]  cohort={len(leis)} seeds={len(seeds)} held-out={len(held)} | cov_a={cov_a:.2f} cov_b={cov_b:.2f}")
    print(f"  {'metric':<12} {'baseline(c)':>12} {'equal-3prox':>12} {'adaptive-3prox':>15}")
    for K in (25, 50, 100):
        print(f"  recall@{K:<6} {recall_at(base,held,K):>12.2f} {recall_at(equal,held,K):>12.2f} {recall_at(adapt,held,K):>15.2f}")

# cohort 1: Siemens subsidiaries (structure should beat name-similarity)
sub = [cell(row[0]) for row in r.execute_command("GRAPH.QUERY", "ashnazg",
    "MATCH (:Firm {name:'Siemens Aktiengesellschaft'})-[:OWNS]->(c:Firm) RETURN c.lei")[1]]
cohort("Siemens subsidiaries (ownership cohort)", sub)
# cohort 2: tax-advisory sector (latent already strong)
tax = [cell(row[0]) for row in r.execute_command("GRAPH.QUERY", "ashnazg",
    "MATCH (n:Firm {sector:'tax_advisory'}) RETURN n.lei")[1]]
cohort("tax_advisory (sector cohort)", tax)
print("\n(higher recall@K = more held-out cohort members recovered from the seed half; leakage-free split.)")

# ---- robust multi-cohort benchmark: aggregate lift across ALL groups + sectors ----
def bench(label, leis):
    leis = sorted(set(leis))
    if len(leis) < 12: return None
    seeds = {l for i, l in enumerate(leis) if i % 2 == 0}
    held = {l for i, l in enumerate(leis) if i % 2 == 1}
    an, bn, cn, cov_a, cov_b = components(seeds)
    base = fuse(an, bn, cn, 0, 0, 1, seeds)
    tot = cov_a + cov_b + 1.0
    adapt = fuse(an, bn, cn, cov_a / tot, cov_b / tot, 1.0 / tot, seeds)
    res = {K: (recall_at(base, held, K), recall_at(adapt, held, K)) for K in (50, 100)}
    print(f"  {label[:36]:<36} n={len(leis):<4} @100 base={res[100][0]:.2f} adapt={res[100][1]:.2f}")
    return res

print("\n=== ROBUST BENCHMARK: ownership cohorts (auto-discovered: parents with >=12 subsidiaries) ===")
parents = r.execute_command("GRAPH.QUERY", "ashnazg",
    "MATCH (p:Firm)-[:OWNS]->(c:Firm) WITH p, count(c) AS k WHERE k>=12 RETURN p.lei, p.name ORDER BY k DESC")[1]
own = []
for row in parents:
    plei, pname = cell(row[0]), cell(row[1])
    subs = [cell(z[0]) for z in r.execute_command("GRAPH.QUERY", "ashnazg",
        f"MATCH (p:Firm {{lei:'{esc(plei)}'}})-[:OWNS]->(c:Firm) RETURN c.lei")[1]]
    x = bench(pname, subs)
    if x: own.append(x)
print("=== ROBUST BENCHMARK: sector cohorts ===")
sec = []
for row in r.execute_command("GRAPH.QUERY", "ashnazg",
        "MATCH (n:Firm) WHERE n.sector IS NOT NULL AND n.sector<>'other' RETURN n.sector, count(n) AS c ORDER BY c DESC")[1]:
    s = cell(row[0])
    leis = [cell(z[0]) for z in r.execute_command("GRAPH.QUERY", "ashnazg",
        f"MATCH (n:Firm {{sector:'{esc(s)}'}}) RETURN n.lei")[1]]
    x = bench(f"sector:{s}", leis)
    if x: sec.append(x)
def agg(rs, K): return (sum(x[K][0] for x in rs) / len(rs), sum(x[K][1] for x in rs) / len(rs)) if rs else (0, 0)
print("\n=== AGGREGATE mean recall (latent baseline -> adaptive three-proximity) ===")
for grp, rs in [("ownership", own), ("sector", sec), ("ALL", own + sec)]:
    for K in (50, 100):
        b, a = agg(rs, K)
        print(f"  {grp:<10} recall@{K}: {b:.3f} -> {a:.3f}  (delta {a - b:+.3f}, {len(rs)} cohorts)")
