#!/usr/bin/env python3
"""
Embed :LocalBiz (local businesses) via Qwen -> n.embedding (2560-dim) + vector index on :LocalBiz(embedding).
Embedding text = "name. sector. city" — sector is INCLUDED because local names ('Asphaltgold' = shoes) don't
say what the firm does. This is the latent fabric for the CORRECTED (local-business) lead-gen universe.
SAFE: SET only, bounded. Usage: python3 local_embed.py [batch=32]
"""
import sys, requests, redis
BATCH = int(sys.argv[1]) if len(sys.argv) > 1 else 32
DIM, EMBED = 2560, "http://127.0.0.1:8082/v1/embeddings"
r = redis.Redis(host="127.0.0.1", port=6380)
def cell(x):
    if isinstance(x, list): return cell(x[0]) if x else None
    return x.decode("utf-8", "ignore") if isinstance(x, bytes) else x
def esc(s): return str(s).replace("\\", "\\\\").replace("'", "\\'")

try:
    r.execute_command("GRAPH.QUERY", "ashnazg",
        f"CREATE VECTOR INDEX FOR (n:LocalBiz) ON (n.embedding) OPTIONS {{dimension:{DIM}, similarityFunction:'cosine'}}")
except Exception:
    pass

rows = r.execute_command("GRAPH.QUERY", "ashnazg",
    "MATCH (n:LocalBiz) WHERE n.embedding IS NULL AND n.name IS NOT NULL RETURN n.osm_id, n.name, n.sector, n.city")[1]
biz = [(cell(x[0]), cell(x[1]), cell(x[2]) or "", cell(x[3]) or "") for x in rows]
biz = [b for b in biz if b[0] and b[1]]
print(f"local businesses to embed: {len(biz)}", flush=True)

done = 0
for i in range(0, len(biz), BATCH):
    chunk = biz[i:i + BATCH]
    inputs = [f"{name}. {sector}. {city}, Germany" for _, name, sector, city in chunk]
    try:
        d = requests.post(EMBED, json={"input": inputs, "model": "qwen3"}, timeout=120).json()
        embs = [e["embedding"] for e in d["data"]]
    except Exception as ex:
        print("batch failed:", ex, flush=True); continue
    for (oid, _, _, _), emb in zip(chunk, embs):
        lit = ",".join(str(x) for x in emb)
        try:
            r.execute_command("GRAPH.QUERY", "ashnazg",
                f"MATCH (n:LocalBiz {{osm_id:'{esc(oid)}'}}) SET n.embedding=vecf32([{lit}]) RETURN 1"); done += 1
        except Exception:
            pass
    if (i // BATCH) % 10 == 0: print(f"  {done}/{len(biz)}", flush=True)
print(f"DONE: embedded {done} local businesses (:LocalBiz.embedding)")
