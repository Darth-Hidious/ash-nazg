#!/usr/bin/env python3
"""
WIRE THE EVENTS -> the learned operator. Pull REAL daily news-activity per sector from GDELT (free, no key),
build (day_t -> day_{t+1}) reaction pairs, and LEARN the signed transition operator from how sector news
actually propagates. Then check it beats a persistence baseline on held-out days (= it captured real
cross-sector lead/lag, not noise) and propagate a shock with the learned operator.
HONEST: this learns NEWS-NARRATIVE dynamics (a real but proxy reaction); the economic-reaction operator needs
market/credit outcomes (gated). Same machinery as learn_operator.py, now on real events. SAFE: read-only, numpy.
"""
import requests, numpy as np, time

API = "https://api.gdeltproject.org/api/v2/doc/doc"
SECTORS = {
    "semis": "semiconductor", "auto": "automotive industry", "energy": "energy prices",
    "chemicals": "chemical industry", "construction": "construction industry", "finance": "banking sector",
    "retail": "retail sales", "logistics": "shipping logistics", "machinery": "manufacturing",
    "realestate": "real estate market",
}

def timeline(q):
    qq = f'"{q}"' if " " in q else q          # quote phrases
    for attempt in range(3):
        try:
            r = requests.get(API, params={"query": qq, "mode": "timelinevol", "format": "json", "timespan": "6m"},
                             headers={"user-agent": "ash-nazg/1.0"}, timeout=30)
            if r.text.strip()[:1] in "{[":
                series = (r.json().get("timeline") or [{}])[0].get("data", [])
                if series: return {p["date"][:8]: float(p["value"]) for p in series}
        except Exception:
            pass
        time.sleep(3)                           # stagger / back off on throttle
    return {}

print("fetching real sector news-timelines from GDELT...", flush=True)
ser = {}
for s, q in SECTORS.items():
    t = timeline(q)
    if len(t) > 30: ser[s] = t
    print(f"  {s:<12} {len(t)} days", flush=True)
    time.sleep(2)                               # be polite between sectors

names = list(ser.keys())
dates = sorted(set.intersection(*[set(v) for v in ser.values()]))
if len(names) < 4 or len(dates) < 40:
    print(f"\nnot enough aligned data ({len(names)} sectors, {len(dates)} days) — GDELT may be throttling; rerun later.")
    raise SystemExit
S = np.array([[ser[s][d] for s in names] for d in dates], dtype=float)   # T x n
S = (S - S.mean(0)) / (S.std(0) + 1e-9)                                  # standardize per sector
print(f"\naligned matrix: {S.shape[0]} days x {len(names)} sectors", flush=True)

# (day_t -> day_{t+1}) reaction pairs; hold out last 20% of time
X, Y = S[:-1], S[1:]
cut = int(len(X) * 0.8)
Xtr, Ytr, Xte, Yte = X[:cut], Y[:cut], X[cut:], Y[cut:]
n = len(names)

# LEARN the operator: ridge regression  Y ~ X A^T   (A = n x n signed transition)
lam = 1.0
A = np.linalg.solve(Xtr.T @ Xtr + lam * np.eye(n), Xtr.T @ Ytr).T

def nrmse(P, T): return np.linalg.norm(P - T) / (np.linalg.norm(T) + 1e-9)
op_err = nrmse(Xte @ A.T, Yte)              # learned operator
persist = nrmse(Xte, Yte)                    # baseline: tomorrow = today
print(f"\n=== learned operator vs baseline (held-out days) ===")
print(f"  persistence (next = today)   NRMSE = {persist:.3f}")
print(f"  LEARNED operator             NRMSE = {op_err:.3f}   ({'BEATS baseline' if op_err < persist else 'no better — thin/noisy data'})")

# strongest learned cross-sector drivers (off-diagonal)
print("\n=== strongest learned causal edges (sector_news -> sector_news, next day) ===")
edges = [(A[j, i], names[i], names[j]) for i in range(n) for j in range(n) if i != j]
for w, src, dst in sorted(edges, key=lambda x: -abs(x[0]))[:6]:
    print(f"  {src:<12} -> {dst:<12} {w:+.2f}")

# propagate a shock with the LEARNED operator
shock = np.zeros(n); shock[names.index("semis")] = -1.0 if "semis" in names else 0
x = shock.copy(); cum = np.zeros(n); g = 0.7
for k in range(1, 5): x = A @ x; cum += g**k * x
print(f"\n=== cascade from a 'semis' news shock, via the LEARNED-from-events operator ===")
for i in np.argsort(cum)[:3].tolist() + np.argsort(cum)[-3:].tolist():
    print(f"  {names[i]:<12} {cum[i]:+.3f}")
print("\n(REAL events -> learned operator. Honest: news-narrative dynamics (proxy); economic-reaction operator")
print(" needs market/credit outcomes (gated). The flywheel now turns on real data the news pipeline produces.)")
