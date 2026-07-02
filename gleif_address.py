#!/usr/bin/env python3
"""
Add the SHARED-ADDRESS structural layer (the (a) structural leg's edge set, distinct from latent similarity).
Re-pulls GLEIF legal addresses and links each firm to a shared (:Address) node: (Firm)-[:AT_ADDRESS]->(:Address).
Firms at the SAME registered address are 2 hops apart -> a real (sparse) structural fabric for RWR/PPR.
STAR topology via :Address (O(K) edges per address, NEVER a K*K clique) keeps it sparse / anti-crash.
SAFE: merge-only, no deletes; if a firm isn't in the graph the MATCH fails and nothing is written (no orphans).
Usage: python3 gleif_address.py [max_firms=5000] [workers=8]
"""
import sys, requests, redis
from concurrent.futures import ThreadPoolExecutor

MAXF = int(sys.argv[1]) if len(sys.argv) > 1 else 5000
WORKERS = int(sys.argv[2]) if len(sys.argv) > 2 else 8
PAGE = 200
API = "https://api.gleif.org/api/v1/lei-records"
r = redis.Redis(host="127.0.0.1", port=6380)

def esc(s): return str(s).replace("\\", "\\\\").replace("'", "\\'")

def fetch_page(pg):
    try:
        d = requests.get(API, params={
            "filter[entity.legalAddress.country]": "DE",
            "page[size]": PAGE, "page[number]": pg}, timeout=30).json()
        return d.get("data", [])
    except Exception:
        return []

def addr_key(rec):
    a = rec.get("attributes", {}); ent = a.get("entity", {})
    lei = a.get("lei", "")
    ad = ent.get("legalAddress") or {}
    lines = ad.get("addressLines") or []
    if isinstance(lines, str): lines = [lines]
    parts = list(lines) + [ad.get("postalCode", ""), ad.get("city", "")]
    key = " ".join(p.strip() for p in parts if p).strip().lower()
    return lei, key

npages = (MAXF + PAGE - 1) // PAGE
linked = 0
with ThreadPoolExecutor(max_workers=WORKERS) as ex:
    for recs in ex.map(fetch_page, range(1, npages + 1)):
        for rec in recs:
            lei, key = addr_key(rec)
            if not lei or not key:
                continue
            q = (f"MATCH (f:Firm {{lei:'{esc(lei)}'}}) "
                 f"MERGE (a:Address {{key:'{esc(key)}'}}) ON CREATE SET a.kind='address' "
                 f"MERGE (f)-[:AT_ADDRESS]->(a) RETURN 1")
            try:
                r.execute_command("GRAPH.QUERY", "ashnazg", q); linked += 1
            except Exception:
                pass
        print(f"... {linked} firms linked to addresses", flush=True)
print(f"DONE: {linked} firm->address links")
