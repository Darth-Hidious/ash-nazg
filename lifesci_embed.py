#!/usr/bin/env python3
"""
Embed each org via QWEN (on-prem, 2560-dim) in THREE relation profiles so emergent clustering differs by lens:
  - research : full concept profile (what they work on)
  - method   : assay/technology concepts only (HOW they test)
  - disease  : disease/target concepts only (WHAT they test for)
Output lifesci_vecs.npz (ids + 3 matrices, plain float — no pickle). SAFE: read-only embed calls.
"""
import json, requests, numpy as np
EMBED = "http://127.0.0.1:8082/v1/embeddings"
orgs = json.load(open("lifesci_orgs_v2.json"))
onto = json.load(open("ontology.json")); csf = onto["concept_subfield"]
METHOD = {"Clinical chemistry & Enzymes","Proteomics & Multiplex","Point-of-care & Devices","Reference materials & Quality","Immunology & Antibodies"}
DISEASE = {"Hematology & Coagulation","Infectious disease & Virology","Oncology & Molecular markers","Cardiology biomarkers","Neurodiagnostics"}
names = list(orgs)

def profiles(nm):
    o = orgs[nm]; cs = list(o["concepts"])
    full = cs[:16]
    meth = [c for c in cs if csf.get(c) in METHOD][:12] or full
    dis  = [c for c in cs if csf.get(c) in DISEASE][:12] or full
    base = f"{nm}. {o['type']}."
    return (f"{base} Research focus: {', '.join(full)}.",
            f"{base} Assay technology: {', '.join(meth)}.",
            f"{base} Disease & target: {', '.join(dis)}.")

def embed(texts):
    return [e["embedding"] for e in requests.post(EMBED, json={"input":texts,"model":"qwen3"}, timeout=120).json()["data"]]

R,M,D = [],[],[]
B=24
for i in range(0,len(names),B):
    chunk=names[i:i+B]; tri=[profiles(n) for n in chunk]
    flat=[t for p in tri for t in p]
    vecs=embed(flat)
    for k in range(len(chunk)):
        R.append(vecs[3*k]); M.append(vecs[3*k+1]); D.append(vecs[3*k+2])
    if i % (B*10)==0: print(f"  embedded {i+len(chunk)}/{len(names)} (×3 profiles)", flush=True)
def norm(X): X=np.array(X,np.float32); return X/(np.linalg.norm(X,axis=1,keepdims=True)+1e-9)
np.savez("lifesci_vecs.npz", research=norm(R), method=norm(M), disease=norm(D))
json.dump(names, open("lifesci_vec_ids.json","w"))
print(f"DONE: Qwen-embedded {len(names)} orgs × 3 lenses -> lifesci_vecs.npz")
