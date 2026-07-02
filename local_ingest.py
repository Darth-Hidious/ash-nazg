#!/usr/bin/env python3
"""
LOCAL-BUSINESS substrate (the CORRECTED universe — a community bank lends to local SMEs, not GLEIF
corporate groups). Pulls local businesses from OpenStreetMap/Overpass for a region (default: Darmstadt)
and writes them as (:LocalBiz {osm_id,name,sector,city,lat,lon, tenant='base', source='osm',
kind='local_business'}) — a SEPARATE label from the GLEIF :Firm universe. sector = the OSM craft/office/shop
category (bakery, hairdresser, electrician, tax_advisor, ...) = exactly what the firm DOES. Provenance:
(n)-[:WAS_DERIVED_FROM]->(:Source {id:'osm'}). SAFE: merge-only, no deletes, one bounded HTTP pull.
Usage: python3 local_ingest.py [s=49.80] [w=8.55] [n=49.93] [e=8.75]
"""
import sys, requests, redis
S = float(sys.argv[1]) if len(sys.argv) > 1 else 49.80
W = float(sys.argv[2]) if len(sys.argv) > 2 else 8.55
N = float(sys.argv[3]) if len(sys.argv) > 3 else 49.93
E = float(sys.argv[4]) if len(sys.argv) > 4 else 8.75
r = redis.Redis(host="127.0.0.1", port=6380)
def esc(s): return str(s).replace("\\", "\\\\").replace("'", "\\'")

Q = f"""[out:json][timeout:90];
(
  nwr["shop"]({S},{W},{N},{E});
  nwr["craft"]({S},{W},{N},{E});
  nwr["office"]({S},{W},{N},{E});
  nwr["company"]({S},{W},{N},{E});
);
out center tags;"""
ENDPOINTS = ["https://overpass.kumi.systems/api/interpreter",
             "https://overpass-api.de/api/interpreter",
             "https://overpass.openstreetmap.fr/api/interpreter"]
HDRS = {"User-Agent": "ash-nazg-local-business-research/1.0 (local prototype; contact ceedik1999)"}
def fetch(q):
    for ep in ENDPOINTS:
        try:
            resp = requests.post(ep, data={"data": q}, headers=HDRS, timeout=180)
            if resp.status_code == 200 and resp.text.lstrip()[:1] == "{":
                print(f"  ok via {ep}", flush=True)
                return resp.json()
            print(f"  {ep} -> HTTP {resp.status_code} (non-JSON), next mirror", flush=True)
        except Exception as ex:
            print(f"  {ep} failed: {ex}", flush=True)
    return {"elements": []}
d = fetch(Q)
els = d.get("elements", [])
print(f"overpass returned {len(els)} elements", flush=True)

r.execute_command("GRAPH.QUERY", "ashnazg",
    "MERGE (s:Source {id:'osm'}) ON CREATE SET s.created_at=timestamp() SET s.url='https://openstreetmap.org', s.domain='openstreetmap.org', s.agent='overpass' RETURN s.id")

def sector_of(t):
    for k in ("craft", "office", "shop", "company"):
        if t.get(k) and t[k] not in ("yes", "company"): return t[k]
    return t.get("shop") or t.get("office") or t.get("craft") or "other"

written = 0
for e in els:
    t = e.get("tags", {})
    name = t.get("name")
    if not name: continue
    osm_id = f"{e['type']}/{e['id']}"
    sec = sector_of(t)
    lat = e.get("lat") or (e.get("center") or {}).get("lat") or 0.0
    lon = e.get("lon") or (e.get("center") or {}).get("lon") or 0.0
    city = t.get("addr:city", "") or ""
    q = (f"MERGE (n:LocalBiz {{osm_id:'{esc(osm_id)}'}}) ON CREATE SET n.created_at=timestamp() "
         f"SET n.name='{esc(name)}', n.sector='{esc(sec)}', n.city='{esc(city)}', n.lat={lat}, n.lon={lon}, "
         f"n.tenant='base', n.source='osm', n.kind='local_business' "
         f"WITH n MATCH (s:Source {{id:'osm'}}) MERGE (n)-[:WAS_DERIVED_FROM]->(s) RETURN n.osm_id")
    try:
        r.execute_command("GRAPH.QUERY", "ashnazg", q); written += 1
    except Exception:
        pass
    if written % 500 == 0: print(f"... {written} local businesses written", flush=True)
print(f"DONE: {written} local businesses (:LocalBiz, source='osm') in bbox [{S},{W},{N},{E}]")
