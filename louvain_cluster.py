#!/usr/bin/env python3
"""
EMERGENT communities via MODULARITY (Louvain) on the latent k-NN graph of :LocalBiz — the fix for the
giant-blob that naive union-find produced. Louvain partitions even one connected component into modularity-
optimal communities (hairdressers vs bakers vs supermarkets separate because they're denser within than
between). NO labels used to form communities; sector only describes them. Writes n.community back so the
decoders can rank by "same emergent cluster". SPARSE (k-NN edges, O(V*k)). SAFE: read + SET community only.
Usage: python3 louvain_cluster.py [k=8] [maxdist=0.40] [resolution=1.1]
"""
import sys, redis
from collections import defaultdict, Counter
K = int(sys.argv[1]) if len(sys.argv) > 1 else 8
MAXD = float(sys.argv[2]) if len(sys.argv) > 2 else 0.40
RES = float(sys.argv[3]) if len(sys.argv) > 3 else 1.1
r = redis.Redis(host="127.0.0.1", port=6380)
def cell(x):
    if isinstance(x, list): return cell(x[0]) if x else None
    return x.decode("utf-8", "ignore") if isinstance(x, bytes) else x
def esc(s): return str(s).replace("\\", "\\\\").replace("'", "\\'")

rows = r.execute_command("GRAPH.QUERY", "ashnazg",
    "MATCH (n:LocalBiz) WHERE n.embedding IS NOT NULL RETURN n.osm_id, n.name, n.sector")[1]
meta = {cell(x[0]): (cell(x[1]), cell(x[2]) or "?") for x in rows}
print(f"nodes: {len(meta)}", flush=True)

import networkx as nx
G = nx.Graph()
G.add_nodes_from(meta)
for oid in meta:
    q = (f"MATCH (n:LocalBiz {{osm_id:'{esc(oid)}'}}) "
         f"CALL db.idx.vector.queryNodes('LocalBiz','embedding',{K+1},n.embedding) YIELD node,score "
         f"RETURN node.osm_id, score")
    for row in r.execute_command("GRAPH.QUERY", "ashnazg", q)[1]:
        nid, d = cell(row[0]), float(cell(row[1]))
        if nid != oid and nid in meta and d <= MAXD:
            G.add_edge(oid, nid, weight=1.0 - d)
print(f"k-NN graph: {G.number_of_edges()} edges", flush=True)

comms = nx.community.louvain_communities(G, weight="weight", resolution=RES, seed=7)
comms = sorted(comms, key=len, reverse=True)
print(f"emergent communities: {len(comms)} (Louvain modularity; no labels used)\n")
for ci, cl in enumerate(comms[:12]):
    secs = Counter(meta[f][1] for f in cl)
    names = [meta[f][0] for f in cl][:4]
    print(f"  c{ci} [{len(cl):>3}] sectors={dict(secs.most_common(4))}  e.g. {names}")

# write community id back (batched) so decoders can rank by same emergent cluster
cid = {}
for ci, cl in enumerate(comms):
    for f in cl: cid[f] = ci
items = list(cid.items())
for i in range(0, len(items), 500):
    lst = "[" + ",".join("{o:'%s',c:%d}" % (esc(o), c) for o, c in items[i:i+500]) + "]"
    r.execute_command("GRAPH.QUERY", "ashnazg",
        f"UNWIND {lst} AS row MATCH (n:LocalBiz {{osm_id:row.o}}) SET n.community=row.c")
print(f"\nwrote n.community for {len(items)} firms. biggest community = {len(comms[0])} (was 1331 blob under union-find)")
