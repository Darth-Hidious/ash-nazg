#!/usr/bin/env python3
"""
GLEIF OWNERSHIP component — pull real corporate ownership from large German parents via the GLEIF
direct-children API. Ingests subsidiaries as (:Firm tenant='base') + (parent)-[:OWNS]->(child).
This is the spec's CONNECTED German corporate component + the INDEPENDENT structural crowd the (b)
behavioral-fingerprint leg needs (ownership is NOT name- or address-derived). Bounded: DEPTH levels,
<=PAGES pages/node, total<=CAP nodes, <=WORKERS parallel fetches. SAFE: merge-only, no deletes.
Usage: python3 gleif_ownership.py [depth=1] [cap=5000]
"""
import sys, requests, redis
from concurrent.futures import ThreadPoolExecutor
API = "https://api.gleif.org/api/v1/lei-records"
DEPTH = int(sys.argv[1]) if len(sys.argv) > 1 else 1
CAP = int(sys.argv[2]) if len(sys.argv) > 2 else 5000
PAGES, PSIZE, WORKERS = 3, 100, 8
SEED_NAMES = ["Siemens Aktiengesellschaft", "Volkswagen Aktiengesellschaft", "Allianz SE",
              "Deutsche Bank Aktiengesellschaft", "BASF SE", "Bayer Aktiengesellschaft",
              "Mercedes-Benz Group AG", "Deutsche Telekom AG", "Robert Bosch GmbH", "SAP SE",
              "Bayerische Motoren Werke Aktiengesellschaft", "Continental Aktiengesellschaft",
              "Deutsche Post AG", "E.ON SE", "Fresenius SE & Co. KGaA", "Henkel AG & Co. KGaA",
              "Infineon Technologies AG", "RWE Aktiengesellschaft", "Vonovia SE", "Brenntag SE",
              "Beiersdorf Aktiengesellschaft", "Commerzbank Aktiengesellschaft",
              "Deutsche Lufthansa Aktiengesellschaft", "Uniper SE", "ZF Friedrichshafen AG",
              "Evonik Industries AG", "adidas AG", "Covestro AG", "Knorr-Bremse Aktiengesellschaft",
              "Schaeffler AG", "Hannover Rück SE", "Talanx Aktiengesellschaft", "SAP Deutschland SE & Co. KG",
              "Deutsche Bahn Aktiengesellschaft", "Volkswagen Financial Services AG"]
r = redis.Redis(host="127.0.0.1", port=6380)
def esc(s): return str(s).replace("\\", "\\\\").replace("'", "\\'")

r.execute_command("GRAPH.QUERY", "ashnazg",
    "MERGE (s:Source {id:'gleif'}) ON CREATE SET s.created_at=timestamp() RETURN s.id")

def merge_firm(lei, name, city, country):
    q = (f"MERGE (n:Firm {{lei:'{esc(lei)}'}}) ON CREATE SET n.created_at=timestamp() "
         f"SET n.name='{esc(name)}', n.city='{esc(city)}', n.country='{esc(country)}', "
         f"n.tenant='base', n.source='gleif', n.kind='firm' "
         f"WITH n MATCH (s:Source {{id:'gleif'}}) MERGE (n)-[:WAS_DERIVED_FROM]->(s) RETURN n.lei")
    try: r.execute_command("GRAPH.QUERY", "ashnazg", q)
    except Exception: pass
def merge_owns(plei, clei):
    try: r.execute_command("GRAPH.QUERY", "ashnazg",
        f"MATCH (p:Firm {{lei:'{esc(plei)}'}}),(c:Firm {{lei:'{esc(clei)}'}}) MERGE (p)-[:OWNS]->(c) RETURN 1")
    except Exception: pass

def resolve(name):
    try:
        d = requests.get(API, params={"filter[entity.legalName]": name, "page[size]": 1}, timeout=20).json()
        return d['data'][0]['id'] if d.get('data') else None
    except Exception: return None

def children(lei):
    out = []
    for pg in range(1, PAGES + 1):
        try:
            d = requests.get(f"{API}/{lei}/direct-children",
                             params={"page[size]": PSIZE, "page[number]": pg}, timeout=25).json()
        except Exception: break
        data = d.get('data', [])
        for rec in data:
            a = rec['attributes']['entity']; ad = a.get('legalAddress') or {}
            out.append((rec['id'], (a.get('legalName') or {}).get('name', ''),
                        ad.get('city', '') or '', ad.get('country', '') or ''))
        if len(data) < PSIZE: break
    return out

seeds = []
for nm in SEED_NAMES:
    lei = resolve(nm)
    if lei: merge_firm(lei, nm, '', 'DE'); seeds.append(lei)
print(f"seeds resolved: {len(seeds)}/{len(SEED_NAMES)}", flush=True)

visited, frontier, total, edges = set(seeds), list(seeds), len(seeds), 0
for depth in range(DEPTH):
    if total >= CAP or not frontier: break
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        results = list(ex.map(lambda l: (l, children(l)), frontier))
    nxt = []
    for plei, kids in results:
        for clei, nm, city, country in kids:
            if total >= CAP: break
            merge_firm(clei, nm, city, country); merge_owns(plei, clei); edges += 1
            if clei not in visited:
                visited.add(clei); nxt.append(clei); total += 1
    frontier = nxt
    print(f"depth {depth+1}: total firms {total}, OWNS edges {edges}", flush=True)
print(f"DONE: {total} firms in ownership component, {edges} OWNS edges")
