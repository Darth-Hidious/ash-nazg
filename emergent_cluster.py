#!/usr/bin/env python3
"""
Emergent LATENT clustering on the LOCAL-business space (:LocalBiz) — the actual "format of clustering" for the
SME long tail. Small firms have NO shared-director edges; they cluster by POSITION in the behavioral/contextual
latent space. Build a k-NN similarity graph from the embeddings (NO explicit edges; sector labels are used ONLY
to describe clusters, never to form them), union-find into emergent communities, show the groups that form
themselves. SAFE: read-only. Usage: python3 emergent_cluster.py [k=6] [maxdist=0.33]
"""
import sys, redis
from collections import defaultdict, Counter
K = int(sys.argv[1]) if len(sys.argv) > 1 else 6
MAXD = float(sys.argv[2]) if len(sys.argv) > 2 else 0.33
r = redis.Redis(host="127.0.0.1", port=6380)
def cell(x):
    if isinstance(x, list): return cell(x[0]) if x else None
    return x.decode("utf-8", "ignore") if isinstance(x, bytes) else x
def esc(s): return str(s).replace("\\", "\\\\").replace("'", "\\'")

rows = r.execute_command("GRAPH.QUERY", "ashnazg",
    "MATCH (n:LocalBiz) WHERE n.embedding IS NOT NULL RETURN n.osm_id, n.name, n.sector")[1]
firms = {cell(x[0]): (cell(x[1]), cell(x[2]) or "?") for x in rows}
print(f"local businesses in latent space: {len(firms)}", flush=True)

parent = {f: f for f in firms}
def find(a):
    while parent[a] != a: parent[a] = parent[parent[a]]; a = parent[a]
    return a
def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb: parent[ra] = rb

edges = 0
for oid in firms:
    q = (f"MATCH (n:LocalBiz {{osm_id:'{esc(oid)}'}}) "
         f"CALL db.idx.vector.queryNodes('LocalBiz','embedding',{K+1},n.embedding) YIELD node,score "
         f"RETURN node.osm_id, score")
    for row in r.execute_command("GRAPH.QUERY", "ashnazg", q)[1]:
        nid, d = cell(row[0]), float(cell(row[1]))
        if nid != oid and nid in firms and d <= MAXD:
            union(oid, nid); edges += 1

clusters = defaultdict(list)
for f in firms: clusters[find(f)].append(f)
big = sorted([c for c in clusters.values() if len(c) >= 4], key=len, reverse=True)
print(f"emergent clusters (>=4 members): {len(big)}  (from {edges} similarity edges; NO labels used to form them)\n")
for cl in big[:9]:
    secs = Counter(firms[f][1] for f in cl)
    names = [firms[f][0] for f in cl][:4]
    print(f"  [{len(cl):>3}] sectors={dict(secs.most_common(4))}  e.g. {names}")
