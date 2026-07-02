#!/usr/bin/env python3
"""
GLEIF German-firm roster loader -> FalkorDB. Pulls German legal entities (free GLEIF API) in parallel
and writes them as (:Firm {lei,name,city,legal_form, tenant:'base', source:'gleif', kind:'firm'}) —
a SEPARATE label from the news (:Node) graph (never blended). This is the prototype's node SUBSTRATE.
Ownership relationships are sparse in GLEIF (even VW reports only ~4 children) -> the real fabric comes
from the latent space + sector + (later) enrichment/news, NOT from ownership alone.
SAFE: only creates/merges; no deletes; bounded concurrency; sparse writes.
Usage: python3 gleif_ingest.py [max_firms=4000] [workers=8]
"""
import sys, requests, redis
from concurrent.futures import ThreadPoolExecutor

MAXF = int(sys.argv[1]) if len(sys.argv) > 1 else 4000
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

def row(rec):
    a = rec.get("attributes", {}); ent = a.get("entity", {})
    lei = a.get("lei", "")
    name = (ent.get("legalName") or {}).get("name", "")
    addr = ent.get("legalAddress") or {}
    city = addr.get("city", "") or ""
    lf = (ent.get("legalForm") or {}).get("id", "") or ""
    return lei, name, city, lf

# a GLEIF Source node so firm provenance is structural (PROV-O), consistent with /ingest
r.execute_command("GRAPH.QUERY", "ashnazg",
    "MERGE (s:Source {id:'gleif'}) ON CREATE SET s.created_at=timestamp() SET s.url='https://gleif.org', s.domain='gleif.org', s.agent='gleif-api' RETURN s.id")

npages = (MAXF + PAGE - 1) // PAGE
written = 0
with ThreadPoolExecutor(max_workers=WORKERS) as ex:
    for recs in ex.map(fetch_page, range(1, npages + 1)):
        for rec in recs:
            lei, name, city, lf = row(rec)
            if not lei or not name:
                continue
            q = (f"MERGE (n:Firm {{lei:'{esc(lei)}'}}) ON CREATE SET n.created_at=timestamp() "
                 f"SET n.name='{esc(name)}', n.city='{esc(city)}', n.legal_form='{esc(lf)}', "
                 f"n.tenant='base', n.source='gleif', n.kind='firm' "
                 f"WITH n MATCH (s:Source {{id:'gleif'}}) MERGE (n)-[:WAS_DERIVED_FROM]->(s) RETURN n.lei")
            try:
                r.execute_command("GRAPH.QUERY", "ashnazg", q); written += 1
            except Exception:
                pass
        print(f"... {written} firms written", flush=True)
print(f"DONE: {written} German firms ingested as (:Firm, tenant='base', provenance->Source 'gleif')")
