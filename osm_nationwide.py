#!/usr/bin/env python3
"""
NATIONWIDE OSM local-business ingester (ROBUST, resumable, idempotent, re-runnable). Tiles Germany into a
bbox grid and pulls local businesses (shop/craft/office) per tile via Overpass (UA header + mirror fallback),
ingesting (:LocalBiz {osm_id,name,sector,city,lat,lon, source='osm', kind='local_business', tenant='base'})
+ provenance. Adds the physical/smallest local businesses + the SECTOR/category the bare register lacks.
ROBUSTNESS: per-tile checkpoint (data/osm_tiles.done -> resumes; skips done tiles), idempotent MERGE
(re-run refreshes), mirror+UA fetch (handles the 406/403 UA-block + busy mirrors), polite delay (Overpass TOS).
Run AFTER the register ingest finishes (avoid DB write contention). SAFE: merge-only.
Usage: python3 osm_nationwide.py [cell=0.4] [sleep=2]
"""
import sys, os, math, time, requests, redis
CELL = float(sys.argv[1]) if len(sys.argv) > 1 else 0.4
SLEEP = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0
LAT0, LAT1, LON0, LON1 = 47.2, 55.1, 5.8, 15.1          # Germany bbox
DONE = "data/osm_tiles.done"
ENDPOINTS = ["https://overpass.kumi.systems/api/interpreter",
             "https://overpass-api.de/api/interpreter",
             "https://overpass.openstreetmap.fr/api/interpreter"]
HDRS = {"User-Agent": "ash-nazg-local-business-research/1.0 (local prototype; ceedik1999)"}
r = redis.Redis(host="127.0.0.1", port=6380)
def esc(s): return str(s).replace("\\", "\\\\").replace("'", "\\'")
def fetch(q):
    for ep in ENDPOINTS:
        try:
            resp = requests.post(ep, data={"data": q}, headers=HDRS, timeout=180)
            if resp.status_code == 200 and resp.text.lstrip()[:1] == "{":
                return resp.json()
        except Exception:
            pass
    return None
def sector_of(t):
    for k in ("craft", "office", "shop"):
        v = t.get(k)
        if v and v != "yes": return v
    return "other"

done = set(open(DONE).read().split()) if os.path.exists(DONE) else set()
r.execute_command("GRAPH.QUERY", "ashnazg",
    "MERGE (s:Source {id:'osm'}) ON CREATE SET s.created_at=timestamp() SET s.agent='overpass' RETURN s.id")
try: r.execute_command("GRAPH.QUERY", "ashnazg", "CREATE INDEX FOR (n:LocalBiz) ON (n.osm_id)")
except Exception: pass

nlat, nlon = math.ceil((LAT1 - LAT0) / CELL), math.ceil((LON1 - LON0) / CELL)
total = nlat * nlon
written, tiles = 0, 0
for a in range(nlat):
    for b in range(nlon):
        s, w = LAT0 + a * CELL, LON0 + b * CELL
        n, e = min(s + CELL, LAT1), min(w + CELL, LON1)
        tid = f"{s:.2f}_{w:.2f}"
        if tid in done: continue
        q = (f'[out:json][timeout:60];('
             f'nwr["shop"]({s},{w},{n},{e});nwr["craft"]({s},{w},{n},{e});nwr["office"]({s},{w},{n},{e});'
             f');out center tags;')
        d = fetch(q)
        if d is None:
            print(f"tile {tid}: all mirrors failed; left for re-run", flush=True); time.sleep(SLEEP); continue
        for el in d.get("elements", []):
            t = el.get("tags", {}); name = t.get("name")
            if not name: continue
            oid = f"{el['type']}/{el['id']}"; sec = sector_of(t)
            lat = el.get("lat") or (el.get("center") or {}).get("lat") or 0.0
            lon = el.get("lon") or (el.get("center") or {}).get("lon") or 0.0
            try:
                r.execute_command("GRAPH.QUERY", "ashnazg",
                    f"MERGE (x:LocalBiz {{osm_id:'{esc(oid)}'}}) ON CREATE SET x.created_at=timestamp() "
                    f"SET x.name='{esc(name)}', x.sector='{esc(sec)}', x.city='{esc(t.get('addr:city','') or '')}', "
                    f"x.lat={lat}, x.lon={lon}, x.tenant='base', x.source='osm', x.kind='local_business' "
                    f"WITH x MATCH (s:Source {{id:'osm'}}) MERGE (x)-[:WAS_DERIVED_FROM]->(s) RETURN x.osm_id")
                written += 1
            except Exception:
                pass
        done.add(tid); tiles += 1; open(DONE, "a").write(tid + "\n")
        print(f"tile {tid} ({tiles} new / ~{total}): total written {written}", flush=True)
        time.sleep(SLEEP)
print(f"DONE: {written} local businesses across {tiles} tiles this run")
