#!/usr/bin/env python3
"""
SIEMENS demo — build the discovery fabric + graph from lifesci_orgs.json. Orgs connected by SHARED DEMAND
TOPICS (cosine over their topic profile = structurally similar / connected through less-obvious demand signals).
Louvain communities (research-area markets), labelled by dominant topic. Outputs lifesci_graph.json in the app
format + runs a seed->adjacent DISCOVERY demo (the reverse-snowball: seed known customers -> ranked adjacent
organisations + markets, with the shared demand topics as the 'why', provenance = OpenAlex). SAFE: numpy.
"""
import json, numpy as np, networkx as nx
from collections import Counter, defaultdict

orgs = json.load(open("lifesci_orgs.json"))
names = list(orgs)
TOPICS = ["immunoassay","hemostasis/coagulation","in-vitro diagnostics","clinical chemistry","plasma proteins",
          "biomarkers","point-of-care","autoimmune dx","infectious dx","cardiac markers","coagulation factor","reference materials"]
ti = {t: i for i, t in enumerate(TOPICS)}
# org x topic profile (sqrt-weighted), L2-normalised
V = np.zeros((len(names), len(TOPICS)), np.float32)
for r, nm in enumerate(names):
    for t, c in orgs[nm]["topics"].items():
        V[r, ti[t]] = np.sqrt(c)
V /= (np.linalg.norm(V, axis=1, keepdims=True) + 1e-9)
S = V @ V.T; np.fill_diagonal(S, -1)

# kNN demand-overlap graph
K = 6
G = nx.Graph()
for r, nm in enumerate(names):
    G.add_node(nm)
for r in range(len(names)):
    for j in np.argsort(-S[r])[:K]:
        if S[r, j] >= 0.45: G.add_edge(names[r], names[j], w=float(S[r, j]))
G.remove_nodes_from([n for n in list(G) if G.degree(n) == 0])
comm = nx.community.louvain_communities(G, seed=7, weight="w", resolution=1.0)
cid = {n: i for i, cl in enumerate(comm) for n in cl}
# label each community by its dominant demand topic
clab = {}
for i, cl in enumerate(comm):
    cnt = Counter()
    for n in cl:
        for t in orgs[n]["topics"]: cnt[t] += 1
    clab[i] = (cnt.most_common(1)[0][0] if cnt else "mixed")
print(f"fabric: {G.number_of_nodes()} orgs, {G.number_of_edges()} demand-overlap edges, {len(comm)} markets", flush=True)

pos = nx.spring_layout(G, k=1.1/(G.number_of_nodes()**0.5), seed=7, iterations=120, weight="w")
xs=[p[0] for p in pos.values()]; ys=[p[1] for p in pos.values()]
mnx,mxx,mny,mxy=min(xs),max(xs),min(ys),max(ys)
sx=lambda x: round(40+(x-mnx)/(mxx-mnx+1e-9)*1120,1); sy=lambda y: round(30+(y-mny)/(mxy-mny+1e-9)*720,1)
nodes=[{"id":n,"label":n[:38],"sector":clab[cid[n]],"type":orgs[n]["type"],"country":orgs[n]["country"],
        "community":cid[n],"clabel":clab[cid[n]],"deg":G.degree(n),"x":sx(pos[n][0]),"y":sy(pos[n][1]),
        "topics":list(orgs[n]["topics"]),"oaid":orgs[n]["id"]} for n in G.nodes()]
edges=[{"s":u,"t":v,"k":"demand"} for u,v in G.edges()]
json.dump({"nodes":nodes,"edges":edges,"communities":len(comm),"fabric":"shared demand topics (OpenAlex)",
           "totals":{"organisations":len(names),"companies":sum(1 for o in orgs.values() if o['type']=='company')}},
          open("lifesci_graph.json","w"), ensure_ascii=False)
print("wrote lifesci_graph.json", flush=True)

# --- DISCOVERY demo: seed known customers -> adjacent organisations / markets ---
def discover(seeds, k=8):
    idx=[names.index(s) for s in seeds if s in names]
    if not idx: print(f"  (none of {seeds} found)"); return
    q=V[idx].mean(0); q/= (np.linalg.norm(q)+1e-9)
    sims=V@q
    order=[j for j in np.argsort(-sims) if names[j] not in seeds][:k]
    print(f"\nseed: {seeds}")
    for j in order:
        shared=set().union(*[set(orgs[s]["topics"]) for s in seeds if s in names]) & set(orgs[names[j]]["topics"])
        print(f"  {names[j][:42]:<44} [{orgs[names[j]]['type']}/{orgs[names[j]]['country']}]  via: {', '.join(list(shared)[:3])}")

# example seeds = real diagnostics customers in the data
for cand in [["Ortho Clinical Diagnostics (United States)"], ["Quest Diagnostics (United States)"], ["Olink Bioscience (Sweden)"]]:
    if cand[0] in names: discover(cand); break
print("\n(seed your customers/products -> adjacent orgs + markets, ranked by shared demand signal; provenance = OpenAlex.)")
