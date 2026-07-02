#!/usr/bin/env python3
"""
Emergent clustering across MULTIPLE RELATIONS (Qwen latent + domain). Lenses:
  research · method (assay tech) · disease (target)  — Qwen embeddings
  domain   — bioproteomics subfield footprint vector
For EACH lens: denser kNN (K=10) -> Louvain emergent communities -> layout -> distinctive-concept labels.
Same orgs re-cluster per relation. Output lifesci_graph_v3.json (per-lens layout/community/label + per-lens
edges) so the dashboard can switch relations on the map. SAFE: numpy.
"""
import json, numpy as np, networkx as nx, math
from collections import Counter
ids = json.load(open("lifesci_vec_ids.json")); orgs = json.load(open("lifesci_orgs_v2.json"))
onto = json.load(open("ontology.json")); csf = onto["concept_subfield"]
SUBS = [b["field"] for b in onto["tree"]]; si = {s:i for i,s in enumerate(SUBS)}
z = np.load("lifesci_vecs.npz")
LENS = {"research": z["research"], "method": z["method"], "disease": z["disease"]}
# 4th relation: bioproteomics domain footprint (subfield counts)
Vdom = np.zeros((len(ids), len(SUBS)), np.float32)
for r,nm in enumerate(ids):
    for c in orgs[nm]["concepts"]:
        f = csf.get(c)
        if f in si: Vdom[r, si[f]] += 1
Vdom /= (np.linalg.norm(Vdom,axis=1,keepdims=True)+1e-9)
LENS["domain"] = Vdom

# distinctive-concept weighting for labels
df = Counter()
for o in orgs.values():
    for c in o["concepts"]: df[c]+=1
N=len(ids); idf={c:math.log(N/d) for c,d in df.items()}

def build(V, thr):
    S=V@V.T; np.fill_diagonal(S,-1); K=10
    G=nx.Graph(); [G.add_node(n) for n in ids]
    for r in range(len(ids)):
        for j in np.argsort(-S[r])[:K]:
            if S[r,j]>=thr: G.add_edge(ids[r],ids[j])
    G.remove_nodes_from([n for n in list(G) if G.degree(n)==0])
    comm=nx.community.louvain_communities(G,seed=7,resolution=1.1)
    cid={n:i for i,cl in enumerate(comm) for n in cl}
    clab={}
    for i,cl in enumerate(comm):
        agg=Counter()
        for n in cl:
            for c in orgs[n]["concepts"]:
                agg[c]+=idf.get(c,0)
        clab[i]=agg.most_common(1)[0][0] if agg else "mixed"
    pos=nx.spring_layout(G,k=1.1/(max(1,G.number_of_nodes())**0.5),seed=7,iterations=90)
    xs=[p[0] for p in pos.values()] or [0]; ys=[p[1] for p in pos.values()] or [0]
    mnx,mxx,mny,mxy=min(xs),max(xs),min(ys),max(ys)
    sx=lambda x:round(40+(x-mnx)/(mxx-mnx+1e-9)*1120,1); sy=lambda y:round(30+(y-mny)/(mxy-mny+1e-9)*720,1)
    layout={n:{"community":cid[n],"clabel":clab[cid[n]],"x":sx(pos[n][0]),"y":sy(pos[n][1]),"deg":G.degree(n)} for n in G.nodes()}
    edges=[{"s":u,"t":v} for u,v in G.edges()]
    print(f"    {G.number_of_nodes()} orgs · {len(edges)} edges · {len(comm)} clusters", flush=True)
    return layout, edges

THR={"research":0.55,"method":0.55,"disease":0.55,"domain":0.80}
LAYOUTS, EDGES = {}, {}
for name,V in LENS.items():
    print(f"  lens '{name}':", flush=True); LAYOUTS[name],EDGES[name]=build(V,THR[name])

# neighbors (lookalikes) from the RESEARCH lens (Qwen) — better than the old TF-IDF
Sr=LENS["research"]@LENS["research"].T; np.fill_diagonal(Sr,-1)
NBR={ids[r]:[{"id":ids[j],"score":round(float(Sr[r][j]),2)} for j in np.argsort(-Sr[r])[:20]] for r in range(len(ids))}

keep=set().union(*[set(l) for l in LAYOUTS.values()])
nodes=[]
for nm in ids:
    if nm not in keep: continue
    o=orgs[nm]
    lenses={ln: LAYOUTS[ln].get(nm, LAYOUTS["research"].get(nm)) for ln in LENS}
    nodes.append({"id":nm,"label":nm[:40],"type":o["type"],"country":o["country"],
                  "concepts":list(o["concepts"])[:12],"evidence":o["evidence"][:3],"topics":o["topics"],
                  "oaid":o["id"],"neighbors":NBR.get(nm,[]),"lenses":lenses})
out={"nodes":nodes,"edgesByLens":EDGES,"lenses":list(LENS),
     "totals":{"organisations":N,"companies":sum(1 for o in orgs.values() if o["type"]=="company")},
     "proof":json.load(open("lifesci_graph_v2.json")).get("proof",{})}
json.dump(out, open("lifesci_graph_v3.json","w"), ensure_ascii=False)
print(f"DONE: {len(nodes)} orgs · {len(LENS)} relations -> lifesci_graph_v3.json")
