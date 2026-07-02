#!/usr/bin/env python3
"""
LLM-as-gene-generator, safe first move: label the emergent communities — name the PLANE on which each clumped,
and propose ONE shock that would hit the whole cluster together (a candidate causal gene). Output is a PRIOR /
hypothesis (flagged, NOT verified causality) — to be calibrated/validated against data later. Uses the local
LLM (:8081, no data leaves the box). SAFE: read-only on the graph. Usage: python3 gene_label.py [topN=8]
"""
import sys, json, redis, requests
from collections import Counter
TOPN = int(sys.argv[1]) if len(sys.argv) > 1 else 8
LLM = "http://127.0.0.1:8081/v1/chat/completions"
r = redis.Redis(host="127.0.0.1", port=6380)
def cell(x):
    if isinstance(x, list): return cell(x[0]) if x else None
    return x.decode("utf-8", "ignore") if isinstance(x, bytes) else x

tops = r.execute_command("GRAPH.QUERY", "ashnazg",
    f"MATCH (n:LocalBiz) WHERE n.community IS NOT NULL RETURN n.community AS c, count(n) AS k ORDER BY k DESC LIMIT {TOPN}")[1]
summ = []
for row in tops:
    c = int(cell(row[0]))
    rows = r.execute_command("GRAPH.QUERY", "ashnazg",
        f"MATCH (n:LocalBiz {{community:{c}}}) RETURN n.sector, n.name")[1]
    secs = Counter(cell(x[0]) or "?" for x in rows)
    names = [cell(x[1]) for x in rows][:4]
    summ.append((c, dict(secs.most_common(5)), names))

lines = [f"cluster {c}: sectors={s} examples={n}" for c, s, n in summ]
prompt = ("These are emergent clusters of German local businesses (sector mix + examples). For EACH cluster, in "
          "one line: the 'plane' it clumped on (the latent theme, 2-4 words) and ONE economic shock that would "
          "hit the whole cluster together. Format: 'c<id>: <plane> | shock: <one shock>'. Be terse.\n\n"
          + "\n".join(lines))
try:
    resp = requests.post(LLM, json={"messages": [{"role": "user", "content": prompt}],
                                    "temperature": 0.3, "max_tokens": 2200}, timeout=180)
    msg = resp.json()["choices"][0]["message"]
    out = (msg.get("content") or "").strip() or ("[from reasoning] " + (msg.get("reasoning_content") or "").strip())
    print("=== LLM-named planes + candidate shock-genes (PRIORS, not verified causality) ===\n")
    print(out)
except Exception as ex:
    print(f"local LLM (:8081) not reachable ({str(ex)[:80]}) — gene-generation is gated on it; clusters were:")
    for c, s, n in summ:
        print(f"  c{c}: {s}")
