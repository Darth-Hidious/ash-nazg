#!/usr/bin/env python3
"""
Add a SECOND relationship lens: CAUSAL-EXPOSURE. Embed each firm by its sensitivity profile to a battery of
shock factors -> firms cluster by WHAT THEY REACT TO (cross-cutting activity sectors). A designed relationship
vector (in production these sensitivities are LEARNED from observed reactions to real signals). Writes a second
layout + communities + labels + edges into graph.json so the app can switch lenses.
"""
import json
import numpy as np

p = "panta-exposure/public/graph.json"
d = json.load(open(p))

FACTORS = ["energy cost", "interest rates", "supply / imports", "consumer demand", "regulation", "labour cost", "materials / commodities", "FX / export"]
# sector -> 8-factor sensitivity (the designed relationship vector; learned-from-reactions in production)
SENS = {
  "tax advisory":       [.1,.4,.1,.3,.6,.5,.1,.1],
  "legal":              [.1,.3,.1,.3,.7,.5,.1,.1],
  "real estate":        [.3,.9,.2,.5,.5,.2,.4,.1],
  "construction":       [.5,.6,.4,.5,.3,.7,.9,.2],
  "logistics":          [.9,.3,.6,.5,.2,.5,.4,.5],
  "healthcare":         [.3,.3,.3,.4,.8,.6,.2,.1],
  "technology":         [.3,.4,.5,.5,.3,.6,.2,.5],
  "energy":             [.9,.4,.3,.3,.6,.2,.7,.3],
  "automotive":         [.5,.5,.8,.7,.3,.4,.7,.7],
  "food & hospitality": [.5,.3,.4,.8,.4,.6,.5,.2],
  "media & marketing":  [.2,.3,.2,.7,.3,.5,.1,.3],
  "trade & retail":     [.4,.4,.6,.8,.3,.4,.4,.5],
  "machinery":          [.5,.4,.6,.6,.3,.5,.7,.8],
  "waste & recycling":  [.6,.3,.3,.3,.7,.5,.5,.2],
}
rng = np.random.default_rng(7)
X = np.array([SENS.get(n["sector"], [.3]*8) for n in d["nodes"]], dtype=np.float32)
X = X + rng.normal(0, 0.04, X.shape)  # jitter so firms spread within a cluster

def kmeans(Xn, k, iters=40):
    c = Xn[rng.choice(len(Xn), k, replace=False)].copy()
    lab = np.zeros(len(Xn), int)
    for _ in range(iters):
        dist = ((Xn[:, None, :] - c[None, :, :]) ** 2).sum(2)
        lab = dist.argmin(1)
        for j in range(k):
            m = Xn[lab == j]
            if len(m): c[j] = m.mean(0)
    return lab, c

K = 5
lab, cent = kmeans(X, K)
# label each exposure cluster by its top-2 factors
labels = {}
for j in range(K):
    top = np.argsort(-cent[j])[:2]
    labels[j] = " / ".join(FACTORS[t].split()[0].title() for t in top) + " exposed"

# layout: K cluster centroids on a circle, firms jittered around theirs
import math
cx = {j: (600 + math.cos(2*math.pi*j/K - math.pi/2) * 360) for j in range(K)}
cy = {j: (390 + math.sin(2*math.pi*j/K - math.pi/2) * 250) for j in range(K)}
for i, n in enumerate(d["nodes"]):
    j = int(lab[i])
    n["community2"] = j
    n["clabel2"] = labels[j]
    n["x2"] = round(cx[j] + rng.normal(0, 70), 1)
    n["y2"] = round(cy[j] + rng.normal(0, 60), 1)

# edgesB: connect firms WITHIN the same exposure cluster (sparse) -> a shock spreads across sectors that
# share exposure (the cross-sector causal propagation). cap per firm.
by = {}
for i, n in enumerate(d["nodes"]):
    by.setdefault(int(lab[i]), []).append(n["id"])
edgesB = []
seen = set()
for j, members in by.items():
    arr = members
    for a in arr:
        for b in rng.choice(arr, size=min(3, len(arr)), replace=False):
            if a == b: continue
            key = tuple(sorted((a, b)))
            if key in seen: continue
            seen.add(key); edgesB.append({"s": key[0], "t": key[1], "k": "exposure"})
d["edgesB"] = edgesB
d["lenses"] = {"A": "activity (what they do)", "B": "causal exposure (what they react to)"}
json.dump(d, open(p, "w"), ensure_ascii=False)
print(f"lens B added: {K} exposure clusters, {len(edgesB)} exposure edges")
for j in range(K):
    print(f"  cluster {j}: {labels[j]}  ({int((lab==j).sum())} firms)")
