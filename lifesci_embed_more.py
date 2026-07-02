#!/usr/bin/env python3
"""
Add MORE relationship lenses. Embed extra Qwen profiles (subfield-grouped concept views) and APPEND
them to lifesci_vecs.npz, reusing the existing research/method/disease vectors. Each profile is a
different "relationship vector" so the same orgs re-cluster differently per lens:
  platform  – assay platform & instrumentation     immuno    – immunoassay & serology
  quality   – reference materials & standardization biomarker – biomarker class (onco/cardio/neuro/coag)
SAFE: read-only embed calls; only appends to the npz. Qwen must be up on :8082.
"""
import json, requests, numpy as np, time
EMBED = "http://127.0.0.1:8082/v1/embeddings"
orgs = json.load(open("lifesci_orgs_v2.json"))
onto = json.load(open("ontology.json")); csf = onto["concept_subfield"]
ids = json.load(open("lifesci_vec_ids.json"))   # SAME order as the existing npz rows
GROUPS = {
  "platform":  {"Point-of-care & Devices", "Proteomics & Multiplex", "Clinical chemistry & Enzymes"},
  "immuno":    {"Immunology & Antibodies", "Infectious disease & Virology"},
  "quality":   {"Reference materials & Quality", "Clinical chemistry & Enzymes"},
  "biomarker": {"Oncology & Molecular markers", "Cardiology biomarkers", "Neurodiagnostics", "Hematology & Coagulation"},
}
LABEL = {"platform":"Assay platform & instrumentation","immuno":"Immunoassay & serology",
         "quality":"Reference & quality control","biomarker":"Biomarker class"}

def prof(nm, g):
    o = orgs[nm]; cs = list(o["concepts"])
    sel = [c for c in cs if csf.get(c) in GROUPS[g]][:12] or cs[:16]
    return f"{nm}. {o['type']}. {LABEL[g]}: {', '.join(sel)}."

def embed(texts):
    for attempt in range(3):
        try:
            return [e["embedding"] for e in requests.post(EMBED, json={"input":texts,"model":"qwen3"}, timeout=120).json()["data"]]
        except Exception as ex:
            if attempt == 2: raise
            time.sleep(2)

new = {g: [] for g in GROUPS}
B = 24
for i in range(0, len(ids), B):
    chunk = ids[i:i+B]
    for g in GROUPS:
        new[g].extend(embed([prof(n, g) for n in chunk]))
    if i % (B*10) == 0: print(f"  embedded {i+len(chunk)}/{len(ids)} (×{len(GROUPS)} new profiles)", flush=True)

def norm(X): X = np.array(X, np.float32); return X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-9)
z = dict(np.load("lifesci_vecs.npz"))
for g in GROUPS: z[g] = norm(new[g])
np.savez("lifesci_vecs.npz", **z)
print(f"DONE: npz now has profiles -> {list(z.keys())}")
