#!/usr/bin/env python3
"""
Extract a REAL slice of the German company graph from the register dump -> panta-exposure/public/graph.json.
Real companies, real relationships (shared officer = interlocking directors; shared registered address),
name-inferred sector, emergent communities (Louvain), precomputed layout. Streams the bz2 (low memory),
no FalkorDB needed. Bounded to ~700 nodes for in-browser rendering. This is what "the world we mapped" looks like.
"""
import bz2, json, sys
from collections import defaultdict
import networkx as nx

DUMP = "data/de_companies.jsonl.bz2"
OUT = "panta-exposure/public/graph.json"
SCAN = int(sys.argv[1]) if len(sys.argv) > 1 else 250000
TARGET = int(sys.argv[2]) if len(sys.argv) > 2 else 680

RULES = [
    ("tax", ["steuerberat", "steuerkanzlei", "wirtschaftsprüf", "treuhand"]),
    ("legal", ["rechtsanwalt", "kanzlei", "notar"]),
    ("realestate", ["immobilien", "wohnungs", "grundstück", "hausverwalt", "grundbesitz"]),
    ("construction", ["bau", "hochbau", "tiefbau", "elektro", "sanitär", "dachdeck"]),
    ("logistics", ["logistik", "spedition", "transport", "fracht"]),
    ("health", ["pharma", "medizin", "klinik", "gesundheit", "dental", "apotheke", "pflege"]),
    ("tech", ["software", "digital", "systems", "cyber", "technologie", "data", "it-"]),
    ("energy", ["energie", "solar", "windkraft", "photovolta"]),
    ("auto", ["kfz", "fahrzeug", "automobil", "autohaus"]),
    ("food", ["gastronomie", "restaurant", "hotel", "bäckerei", "metzgerei", "lebensmittel"]),
    ("media", ["medien", "marketing", "werbung", "agentur"]),
    ("trade", ["handel", "vertrieb", "großhandel", "einzelhandel"]),
    ("holding", ["beteiligung", "holding", "vermögens", "kapital", "invest", "verwaltung"]),
    ("consulting", ["beratung", "consult"]),
]
def sector_of(name):
    n = " " + name.lower() + " "
    for s, kws in RULES:
        if any(k in n for k in kws): return s
    return "other"

officer_idx = defaultdict(list)
addr_idx = defaultdict(list)
name_of = {}
sec_of = {}
print("scanning dump...", flush=True)
with bz2.open(DUMP, "rt", encoding="utf-8", errors="ignore") as f:
    for i, line in enumerate(f):
        if i >= SCAN: break
        try:
            d = json.loads(line)
            cn, name = d.get("company_number"), d.get("name")
            if not cn or not name: continue
            name_of[cn] = name; sec_of[cn] = sector_of(name)
            for o in (d.get("officers") or [])[:4]:
                nm = o.get("name") if isinstance(o, dict) else None
                if nm: officer_idx[nm].append(cn)
            aa = d.get("all_attributes", {}) or {}
            addr = d.get("registered_address") or aa.get("registered_office", "")
            if isinstance(addr, dict): addr = addr.get("street_address") or " ".join(str(v) for v in addr.values())
            ak = " ".join(str(addr).split()).lower()[:90]
            if ak: addr_idx[ak].append(cn)
        except Exception:
            continue
print(f"scanned {min(i+1,SCAN)} companies", flush=True)

G = nx.Graph()
def add_group(members, kind):
    members = list(dict.fromkeys(members))
    if not (2 <= len(members) <= 6): return  # skip singletons + mega-hubs
    hub = members[0]
    for m in members[1:]:
        G.add_edge(hub, m, kind=kind)
for o, ms in officer_idx.items():
    add_group(ms, "officer")
for a, ms in addr_idx.items():
    add_group(ms, "address")
print(f"raw graph: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges", flush=True)

# take largest connected components until ~TARGET nodes (keeps it connected + clustered)
comps = sorted(nx.connected_components(G), key=len, reverse=True)
keep = set()
for c in comps:
    if len(keep) >= TARGET: break
    if len(c) >= 3: keep |= set(c)
keep = set(list(keep)[:TARGET])
H = G.subgraph(keep).copy()
print(f"kept subgraph: {H.number_of_nodes()} nodes, {H.number_of_edges()} edges", flush=True)

comm = nx.community.louvain_communities(H, seed=7, resolution=1.1)
cid = {}
for ci, cl in enumerate(comm):
    for n in cl: cid[n] = ci
print(f"emergent communities: {len(comm)}", flush=True)

# community-aware layout, scaled to viewport
pos = nx.spring_layout(H, k=1.1 / (H.number_of_nodes() ** 0.5), seed=7, iterations=120)
xs = [p[0] for p in pos.values()]; ys = [p[1] for p in pos.values()]
minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
def sx(x): return 40 + (x - minx) / (maxx - minx + 1e-9) * 1120
def sy(y): return 30 + (y - miny) / (maxy - miny + 1e-9) * 720

nodes = []
for n in H.nodes():
    nm = name_of.get(n, n)
    nodes.append({"id": n, "label": nm[:34], "sector": sec_of.get(n, "other"),
                  "community": cid.get(n, 0), "deg": H.degree(n),
                  "x": round(sx(pos[n][0]), 1), "y": round(sy(pos[n][1]), 1)})
edges = [{"s": u, "t": v, "k": H.edges[u, v].get("kind", "officer")} for u, v in H.edges()]
out = {"nodes": nodes, "edges": edges, "communities": len(comm),
       "totals": {"companies": 5305330, "officers": 1996310, "addresses": 949108}}
with open(OUT, "w") as fp:
    json.dump(out, fp)
print(f"WROTE {OUT}: {len(nodes)} nodes, {len(edges)} edges, {len(comm)} communities", flush=True)
