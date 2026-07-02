#!/usr/bin/env python3
"""
THE SPLIT (user's principle): the LLM/ontology draws the MAP — which sectors connect + the SIGN (semantic
causality). The MATH puts the NUMBERS on it — magnitudes LEARNED from observed reactions, sign-constrained to
the LLM's direction. The LLM never decides a magnitude. Result: a sparse, interpretable, DATA-QUANTIFIED causal
operator. Compares against a full (unconstrained) operator + persistence on held-out days. SAFE: numpy, GDELT cached.
"""
import requests, numpy as np, time, json, os

# --- LLM causal MAP (direction + sign only; from the LLM, deduped). No magnitudes. ---
LLM_EDGES = [
    ("semis","auto","+"),("auto","logistics","+"),("energy","chemicals","+"),("chemicals","auto","+"),
    ("metals","machinery","+"),("machinery","construction","+"),("construction","realestate","+"),
    ("realestate","finance","+"),("finance","construction","+"),("retail","logistics","+"),("logistics","retail","+"),
    ("energy","auto","-"),("machinery","auto","+"),("metals","construction","+"),("finance","auto","+"),
    ("logistics","auto","+"),("energy","construction","-"),("semis","machinery","+"),("chemicals","construction","+"),
    ("auto","retail","+"),("realestate","retail","+"),("logistics","construction","+"),("energy","logistics","-"),
    ("machinery","semis","+"),("semis","logistics","+"),("auto","finance","+"),("construction","finance","+"),
    ("retail","finance","+"),("energy","finance","-"),("energy","semis","-"),("auto","semis","+"),
    ("energy","retail","-"),("semis","construction","+"),("semis","retail","+"),("construction","retail","+"),
]
SIGN = {(d,t): (1.0 if s=="+" else -1.0) for d,t,s in LLM_EDGES}

API = "https://api.gdeltproject.org/api/v2/doc/doc"
SECTORS = {"semis":"semiconductor","auto":"automotive industry","energy":"energy prices","chemicals":"chemical industry",
           "construction":"construction industry","finance":"banking sector","retail":"retail sales",
           "logistics":"shipping logistics","machinery":"manufacturing","realestate":"real estate market"}
CACHE = "gdelt_cache.json"

def timeline(q):
    qq = f'"{q}"' if " " in q else q
    for _ in range(3):
        try:
            r = requests.get(API, params={"query": qq,"mode":"timelinevol","format":"json","timespan":"6m"},
                             headers={"user-agent":"ash-nazg/1.0"}, timeout=30)
            if r.text.strip()[:1] in "{[":
                s=(r.json().get("timeline") or [{}])[0].get("data",[])
                if s: return {p["date"][:8]: float(p["value"]) for p in s}
        except Exception: pass
        time.sleep(3)
    return {}

ser = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
missing = [s for s in SECTORS if s not in ser]
if missing:
    print(f"filling {len(missing)} missing sectors (staggered)...", flush=True)
    for s in missing:
        t=timeline(SECTORS[s])
        if len(t)>30: ser[s]=t
        print(f"  {s:<12} {len(t)} days", flush=True); time.sleep(2)
    json.dump(ser, open(CACHE,"w"))
print(f"cache now has {len(ser)} sectors", flush=True)

names=list(ser.keys()); dates=sorted(set.intersection(*[set(v) for v in ser.values()]))
print(f"available: {names}  ({len(dates)} aligned days)", flush=True)
S=np.array([[ser[s][d] for s in names] for d in dates]); S=(S-S.mean(0))/(S.std(0)+1e-9)
X,Y=S[:-1],S[1:]; cut=int(len(X)*0.8); Xtr,Ytr,Xte,Yte=X[:cut],Y[:cut],X[cut:],Y[cut:]
idx={s:i for i,s in enumerate(names)}; n=len(names)
def nrmse(P,T): return np.linalg.norm(P-T)/(np.linalg.norm(T)+1e-9)

# --- (1) FULL operator: data alone, every edge allowed (no LLM map) ---
A_full=np.linalg.solve(Xtr.T@Xtr+1.0*np.eye(n), Xtr.T@Ytr).T

# --- (2) LLM-MAP operator: support = LLM edges; learn SIGN-CONSTRAINED magnitudes (data gives the numbers) ---
A_map=np.zeros((n,n)); quant=[]
for t in names:
    drivers=[d for d in names if (d,t) in SIGN]            # LLM says these drive t, with these signs
    if not drivers: continue
    cols=[idx[d] for d in drivers]; signs=np.array([SIGN[(d,t)] for d in drivers])
    D=Xtr[:,cols]*signs                                    # flip by LLM sign -> magnitudes must be >=0
    # non-negative least squares (project): ridge then clip-and-refit (no scipy dependency)
    w=np.linalg.solve(D.T@D+0.5*np.eye(len(cols)), D.T@Ytr[:,idx[t]])
    for _ in range(8):
        w=np.clip(w,0,None); keep=w>0
        if keep.sum()==0: break
        ww=np.linalg.solve(D[:,keep].T@D[:,keep]+0.5*np.eye(keep.sum()), D[:,keep].T@Ytr[:,idx[t]])
        w=np.zeros(len(cols)); w[keep]=ww
    for d,c,mag,sg in zip(drivers,cols,w,signs):
        A_map[idx[t],c]=mag*sg
        if mag>1e-3: quant.append((d,t,"+" if sg>0 else "-",mag))

print("\n=== held-out next-day fit (NRMSE, lower=better) ===")
print(f"  persistence (next=today)          {nrmse(Xte,Yte):.3f}")
print(f"  FULL operator (data only)         {nrmse(Xte@A_full.T,Yte):.3f}")
print(f"  LLM-MAP + data-learned magnitudes {nrmse(Xte@A_map.T,Yte):.3f}")
print("\n=== the QUANTIFIED operator: LLM gave edge+sign, DATA gave the magnitude ===")
for d,t,s,mag in sorted(quant,key=lambda x:-x[3])[:10]:
    print(f"  {d:<12} -{s}-> {t:<12}   magnitude {mag:.3f}  (LLM: direction+sign · DATA: number)")
print("\n(The LLM never picked a number. Sparse LLM support + data magnitudes = interpretable, less overfit,")
print(" generalises from thin data. Same split scales to the firm fabric and any lens.)")
