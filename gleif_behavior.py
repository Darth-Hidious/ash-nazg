#!/usr/bin/env python3
"""
BEHAVIORAL FINGERPRINT for German firms (the (b) leg — acts-like / same structural ROLE, OOD-proof).
For each firm WITH a structural crowd, embed a TEXT describing that crowd (subsidiaries it owns + owners +
address-mates) -> n.behavior (2560-dim) + a vector index on :Firm(behavior). Two firms with SIMILAR crowds
(even if NOT connected) get similar fingerprints = same role -> this is what (a) RWR (needs a path) and (c)
name similarity CANNOT capture. Built from OWNS + AT_ADDRESS (the non-name structural signals), exactly like
behavior_fingerprint.rs does for news entities. SAFE: SET only, bounded, no deletes.
Usage: python3 gleif_behavior.py [batch=32]
"""
import sys, requests, redis
from collections import defaultdict
BATCH = int(sys.argv[1]) if len(sys.argv) > 1 else 32
DIM, EMBED = 2560, "http://127.0.0.1:8082/v1/embeddings"
r = redis.Redis(host="127.0.0.1", port=6380)
def cell(x):
    if isinstance(x, list): return cell(x[0]) if x else None
    return x.decode("utf-8", "ignore") if isinstance(x, bytes) else x
def esc(s): return str(s).replace("\\", "\\\\").replace("'", "\\'")

name_of = {}
children, parents, mates = defaultdict(list), defaultdict(list), defaultdict(list)
for row in r.execute_command("GRAPH.QUERY", "ashnazg",
        "MATCH (f:Firm)-[:OWNS]->(c:Firm) RETURN f.lei, f.name, c.name")[1]:
    fl, fn, cn = cell(row[0]), cell(row[1]), cell(row[2]); name_of[fl] = fn; children[fl].append(cn)
for row in r.execute_command("GRAPH.QUERY", "ashnazg",
        "MATCH (f:Firm)<-[:OWNS]-(p:Firm) RETURN f.lei, f.name, p.name")[1]:
    fl, fn, pn = cell(row[0]), cell(row[1]), cell(row[2]); name_of[fl] = fn; parents[fl].append(pn)
for row in r.execute_command("GRAPH.QUERY", "ashnazg",
        "MATCH (f:Firm)-[:AT_ADDRESS]->(a:Address)<-[:AT_ADDRESS]-(m:Firm) WHERE f<>m "
        "WITH f, collect(m.name) AS ms WHERE size(ms)<=7 RETURN f.lei, f.name, ms")[1]:
    fl, fn = cell(row[0]), cell(row[1]); name_of[fl] = fn
    for m in (row[2] if isinstance(row[2], list) else [row[2]]): mates[fl].append(cell(m))

firms = list(set(children) | set(parents) | set(mates))
print(f"firms with a structural crowd: {len(firms)}", flush=True)

def crowd_text(fl):
    parts = [name_of.get(fl, "") + "."]
    if children.get(fl): parts.append("Owns: " + ", ".join(children[fl][:8]) + ".")
    if parents.get(fl): parts.append("Owned by: " + ", ".join(parents[fl][:4]) + ".")
    if mates.get(fl): parts.append("Shares a registered address with: " + ", ".join(mates[fl][:6]) + ".")
    return " ".join(parts)

try:
    r.execute_command("GRAPH.QUERY", "ashnazg",
        f"CREATE VECTOR INDEX FOR (n:Firm) ON (n.behavior) OPTIONS {{dimension:{DIM}, similarityFunction:'cosine'}}")
except Exception:
    pass

done = 0
for i in range(0, len(firms), BATCH):
    chunk = firms[i:i + BATCH]; inputs = [crowd_text(fl) for fl in chunk]
    try:
        d = requests.post(EMBED, json={"input": inputs, "model": "qwen3"}, timeout=120).json()
        embs = [e["embedding"] for e in d["data"]]
    except Exception as ex:
        print("batch failed:", ex, flush=True); continue
    for fl, emb in zip(chunk, embs):
        lit = ",".join(str(x) for x in emb)
        try:
            r.execute_command("GRAPH.QUERY", "ashnazg",
                f"MATCH (n:Firm {{lei:'{esc(fl)}'}}) SET n.behavior=vecf32([{lit}]) RETURN 1"); done += 1
        except Exception:
            pass
    if (i // BATCH) % 10 == 0: print(f"  {done}/{len(firms)}", flush=True)
print(f"DONE: {done} behavioral fingerprints (:Firm.behavior)")
