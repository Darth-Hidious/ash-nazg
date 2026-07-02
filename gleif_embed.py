#!/usr/bin/env python3
"""
Embed :Firm nodes (name + city) via Qwen (:8082) -> n.embedding (2560-dim) + a vector index on :Firm.
The latent "looks-like" map is the connective FABRIC (GLEIF ownership is too sparse to connect firms).
SAFE: only SET embedding; no deletes; bounded.
Usage: python3 gleif_embed.py [max_firms=2000] [batch=32]
"""
import sys, requests, redis
MAXF = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
BATCH = int(sys.argv[2]) if len(sys.argv) > 2 else 32
DIM = 2560
EMBED = "http://127.0.0.1:8082/v1/embeddings"
r = redis.Redis(host="127.0.0.1", port=6380)

def cell(x):
    if isinstance(x, list): return cell(x[0]) if x else None
    return x.decode("utf-8", "ignore") if isinstance(x, bytes) else x
def esc(s): return str(s).replace("\\", "\\\\").replace("'", "\\'")

try:
    r.execute_command("GRAPH.QUERY", "ashnazg",
        f"CREATE VECTOR INDEX FOR (n:Firm) ON (n.embedding) OPTIONS {{dimension:{DIM}, similarityFunction:'cosine'}}")
except Exception:
    pass

res = r.execute_command("GRAPH.QUERY", "ashnazg",
    f"MATCH (n:Firm) WHERE n.embedding IS NULL AND n.name IS NOT NULL RETURN n.lei, n.name, n.city LIMIT {MAXF}")
firms = []
for row in res[1]:
    lei, name, city = cell(row[0]), cell(row[1]), cell(row[2]) or ""
    if lei and name: firms.append((lei, name, city))
print(f"firms to embed: {len(firms)}", flush=True)

done = 0
for i in range(0, len(firms), BATCH):
    chunk = firms[i:i + BATCH]
    inputs = [f"{name}, {city}, Germany" for _, name, city in chunk]
    try:
        d = requests.post(EMBED, json={"input": inputs, "model": "qwen3"}, timeout=120).json()
        embs = [e["embedding"] for e in d["data"]]
    except Exception as ex:
        print("embed batch failed:", ex, flush=True); continue
    for (lei, _, _), emb in zip(chunk, embs):
        lit = ",".join(str(x) for x in emb)
        try:
            r.execute_command("GRAPH.QUERY", "ashnazg",
                f"MATCH (n:Firm {{lei:'{esc(lei)}'}}) SET n.embedding = vecf32([{lit}]) RETURN 1")
            done += 1
        except Exception:
            pass
    if (i // BATCH) % 10 == 0:
        print(f"  embedded {done}/{len(firms)}", flush=True)
print(f"DONE: embedded {done} firms (:Firm.embedding, {DIM}-dim)")
