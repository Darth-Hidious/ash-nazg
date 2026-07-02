#!/usr/bin/env python3
"""
SME lead-gen on the LOCAL-business universe using the EMERGENT CLUSTER (the right mechanism for small firms:
they cluster by latent position, not shared directors). Seed a local business -> its emergent community
(n.community, Louvain) -> rank candidates by latent similarity, boosting same-community (same emergent cluster).
Output: leads + why (same emergent cluster: <theme> / latent similar) + provenance. Memory-light, read-only.
Usage: python3 localbiz_leadgen.py "Baeckerei" [K=20]
"""
import sys, redis
from collections import Counter
SEED = sys.argv[1] if len(sys.argv) > 1 else "Bäckerei"
K = int(sys.argv[2]) if len(sys.argv) > 2 else 20
r = redis.Redis(host="127.0.0.1", port=6380)
def cell(x):
    if isinstance(x, list): return cell(x[0]) if x else None
    return x.decode("utf-8", "ignore") if isinstance(x, bytes) else x
def esc(s): return str(s).replace("\\", "\\\\").replace("'", "\\'")

res = r.execute_command("GRAPH.QUERY", "ashnazg",
    f"MATCH (n:LocalBiz) WHERE n.name CONTAINS '{esc(SEED)}' AND n.embedding IS NOT NULL "
    f"RETURN n.osm_id, n.name, n.sector, n.community LIMIT 1")[1]
if not res:
    print(f"no embedded local business matched '{SEED}'"); sys.exit(0)
soid, sname, ssec, scomm = cell(res[0][0]), cell(res[0][1]), cell(res[0][2]), cell(res[0][3])
scomm = int(scomm) if scomm is not None else -1

theme = Counter()
for row in r.execute_command("GRAPH.QUERY", "ashnazg",
        f"MATCH (n:LocalBiz {{community:{scomm}}}) RETURN n.sector")[1]:
    theme[cell(row[0]) or "?"] += 1
print(f"seed: {sname}  (sector {ssec}) -> emergent cluster c{scomm}: {dict(theme.most_common(4))}\n")

kn = r.execute_command("GRAPH.QUERY", "ashnazg",
    f"MATCH (n:LocalBiz {{osm_id:'{esc(soid)}'}}) "
    f"CALL db.idx.vector.queryNodes('LocalBiz','embedding',{K + 1},n.embedding) YIELD node,score "
    f"RETURN node.osm_id, node.name, node.sector, node.community, score")[1]
leads = []
for row in kn:
    oid, nm, sec, comm, score = cell(row[0]), cell(row[1]), cell(row[2]), cell(row[3]), float(cell(row[4]))
    if oid == soid: continue
    same = (comm is not None and int(comm) == scomm)
    leads.append((1 - score + (0.10 if same else 0.0), nm, sec or "?", same))
leads.sort(reverse=True)

print(f"  {'lead':<40} {'sector':<14} cluster   why")
for sc, nm, sec, same in leads[:12]:
    tag = "SAME" if same else "near"
    why = f"same emergent cluster c{scomm}" if same else "latent-similar (adjacent cluster)"
    print(f"  {nm[:38]:<40} {sec[:13]:<14} [{tag}]   {why}")
print(f"\n(SME mechanism: small firms cluster by latent position, not shared directors. 'same emergent cluster' =")
print(f" Louvain community, not a NACE code. provenance -> Source 'osm'. scales national once region-embedded.)")
