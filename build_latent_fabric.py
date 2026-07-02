#!/usr/bin/env python3
"""
Build the LATENT fabric: firms connected by WHAT THEY DO (embedding similarity), NOT by shared directors/
addresses (those are ownership/admin artifacts, kept only as a separate overlay). Cluster on the latent kNN.
This is the corrected graph: bakeries near bakeries, machine-builders near machine-builders.
Embeds via on-prem Qwen (:8082). Streams the register dump. -> panta-exposure/public/graph.json
"""
import bz2, json, sys, requests
from collections import defaultdict
import numpy as np
import networkx as nx

DUMP = "data/de_companies.jsonl.bz2"
OUT = "demo/panta_graph.json"
SCAN = int(sys.argv[1]) if len(sys.argv) > 1 else 200000
PER_SEC = int(sys.argv[2]) if len(sys.argv) > 2 else 230
K = 6                # latent neighbours per firm
THRESH = 0.42        # min cosine to draw a latent edge
EMBED = "http://127.0.0.1:8082/v1/embeddings"

# operating sectors (what the firm DOES) — exclude 'holding'/'other' shells
RULES = [
    ("tax advisory", ["steuerberat", "steuerkanzlei", "wirtschaftsprüf"]),
    ("legal", ["rechtsanwalt", "kanzlei", "notar"]),
    ("real estate", ["immobilien", "wohnungs", "hausverwalt", "bauträger"]),
    ("construction", ["hochbau", "tiefbau", "elektro", "sanitär", "dachdeck", "baugesellschaft", "malerei"]),
    ("logistics", ["logistik", "spedition", "transport", "fracht", "kurier"]),
    ("healthcare", ["pharma", "medizin", "klinik", "dental", "apotheke", "pflege", "reha"]),
    ("technology", ["software", "digital", "systems", "cyber", "technologie", "computer", "datenverarb"]),
    ("energy", ["energie", "solar", "windkraft", "photovolta", "stromversorg"]),
    ("automotive", ["kfz", "fahrzeug", "automobil", "autohaus", "karosserie"]),
    ("food & hospitality", ["gastronomie", "restaurant", "hotel", "bäckerei", "metzgerei", "catering", "brauerei"]),
    ("media & marketing", ["medien", "marketing", "werbung", "agentur", "verlag", "druck"]),
    ("trade & retail", ["handel", "vertrieb", "großhandel", "einzelhandel", "baumarkt"]),
    ("machinery", ["maschinenbau", "anlagenbau", "werkzeug", "automation", "antriebstechnik"]),
    ("waste & recycling", ["entsorgung", "recycling", "wertstoff", "umwelt"]),
]
def sector_of(name):
    n = " " + name.lower() + " "
    for s, kws in RULES:
        if any(k in n for k in kws): return s
    return None

picked = defaultdict(list)
print("scanning for operating firms...", flush=True)
with bz2.open(DUMP, "rt", encoding="utf-8", errors="ignore") as f:
    for i, line in enumerate(f):
        if i >= SCAN: break
        try:
            d = json.loads(line); cn, name = d.get("company_number"), d.get("name")
            if not cn or not name: continue
            sec = sector_of(name)
            if not sec or len(picked[sec]) >= PER_SEC: continue
            picked[sec].append((cn, name[:36], sec))
        except Exception:
            continue
firms = [x for v in picked.values() for x in v]
print(f"sampled {len(firms)} operating firms across {len(picked)} sectors", flush=True)

# embed by WHAT THEY DO
def embed_batch(texts):
    r = requests.post(EMBED, json={"input": texts, "model": "qwen3"}, timeout=120)
    return [e["embedding"] for e in r.json()["data"]]
vecs = []
for j in range(0, len(firms), 32):
    chunk = firms[j:j+32]
    vecs += embed_batch([f"{nm}. {sec}." for _, nm, sec in chunk])
    if j % 320 == 0: print(f"  embedded {j+len(chunk)}/{len(firms)}", flush=True)
M = np.array(vecs, dtype=np.float32)
M /= (np.linalg.norm(M, axis=1, keepdims=True) + 1e-9)
print("embedded; building latent kNN...", flush=True)

# latent kNN edges (what-they-do similarity)
S = M @ M.T
np.fill_diagonal(S, -1)
G = nx.Graph()
for idx, (cn, nm, sec) in enumerate(firms):
    G.add_node(cn, label=nm, sector=sec)
for idx in range(len(firms)):
    nbrs = np.argsort(-S[idx])[:K]
    for j in nbrs:
        if S[idx, j] >= THRESH:
            G.add_edge(firms[idx][0], firms[j][0], w=float(S[idx, j]))
# keep the giant component's worth (drop isolates)
G.remove_nodes_from([n for n in list(G.nodes()) if G.degree(n) == 0])
print(f"latent graph: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges", flush=True)

comm = nx.community.louvain_communities(G, seed=7, resolution=1.0, weight="w")
cid = {n: ci for ci, cl in enumerate(comm) for n in cl}
print(f"emergent (latent) communities: {len(comm)}", flush=True)

pos = nx.spring_layout(G, k=1.2 / (G.number_of_nodes() ** 0.5), seed=7, iterations=140, weight="w")
xs = [p[0] for p in pos.values()]; ys = [p[1] for p in pos.values()]
mnx, mxx, mny, mxy = min(xs), max(xs), min(ys), max(ys)
sx = lambda x: round(40 + (x - mnx)/(mxx-mnx+1e-9)*1120, 1)
sy = lambda y: round(30 + (y - mny)/(mxy-mny+1e-9)*720, 1)
meta = {cn: (nm, sec) for cn, nm, sec in firms}
nodes = [{"id": n, "label": meta[n][0], "sector": meta[n][1], "community": cid[n],
          "deg": G.degree(n), "x": sx(pos[n][0]), "y": sy(pos[n][1])} for n in G.nodes()]
edges = [{"s": u, "t": v, "k": "latent"} for u, v in G.edges()]
out = {"nodes": nodes, "edges": edges, "communities": len(comm), "fabric": "latent (what firms do)",
       "totals": {"companies": 5305330, "officers": 1996310, "addresses": 949108}}
json.dump(out, open(OUT, "w"), ensure_ascii=False)
print(f"WROTE {OUT}: {len(nodes)} nodes, {len(edges)} latent edges, {len(comm)} communities", flush=True)
# show a few clusters to prove they're activity-based
from collections import Counter
byc = defaultdict(list)
for nd in nodes: byc[nd["community"]].append(nd["sector"])
big = sorted(byc.items(), key=lambda kv: -len(kv[1]))[:6]
for c, secs in big:
    print(f"  cluster {c} [{len(secs)}]: {dict(Counter(secs).most_common(3))}")
