#!/usr/bin/env python3
"""
THE FLYWHEEL — learn the causal transition operator FROM OBSERVED REACTIONS (the moat: not assumed, learned).
Given pairs (state_t -> state_{t+1}) — i.e. how the system actually reacted, step to step — fit a SIGNED,
sparse transition operator A on the graph support by masked ridge regression (a DMD / learned-Markov step).
Then propagation/cascade = the LEARNED A^k. Here we validate recovery on a simulated reaction stream (we know
the hidden truth, so we can prove the loop recovers it); in production the pairs are real economic/firm/news
reactions and A is the thing competitors can't copy without the same history. SAFE: pure numpy, no deps.
"""
import numpy as np
rng = np.random.default_rng(7)

# --- the graph (sector resolution for a clear demo; same math on the firm fabric / any lens) ---
SECTORS = ["energy","chemicals","metals","semis","electronics","machinery","auto","shipping","construction","finance","retail","pharma"]
n = len(SECTORS)
# sparse causal support: who can drive whom (a few drivers per sector) — the only entries A may be nonzero
support = np.zeros((n, n), bool)
for j in range(n):
    drivers = rng.choice([i for i in range(n) if i != j], size=3, replace=False)
    support[j, drivers] = True
    support[j, j] = True  # self-persistence

# --- the HIDDEN true operator (signed) we pretend not to know ---
A_true = np.zeros((n, n))
A_true[support] = rng.uniform(-0.5, 0.6, support.sum())
A_true *= 0.6 / max(1e-9, np.max(np.abs(np.linalg.eigvals(A_true))))  # keep stable (spectral radius < 1)

# --- generate OBSERVED REACTIONS: x_{t+1} = A_true x_t + shock + noise (the data the world gives us) ---
M = 600
X, Y = [], []
for _ in range(M):
    x = rng.normal(0, 1, n)
    shock = np.zeros(n); shock[rng.integers(n)] = rng.uniform(-1, 1)  # a sector shock
    y = A_true @ x + shock + rng.normal(0, 0.05, n)
    X.append(np.concatenate([x, shock])); Y.append(y)
X = np.array(X); Y = np.array(Y)  # X has [state | shock]; learn A on state, identity on shock

# --- LEARN A: per target sector j, ridge-regress reaction on its allowed drivers (masked, signed) ---
A_hat = np.zeros((n, n))
lam = 1e-2
for j in range(n):
    cols = np.where(support[j])[0]
    Xs = X[:, cols]                       # only the allowed driver states
    # subtract the known shock term so we isolate the transition
    target = Y[:, j] - X[:, n + j]
    w = np.linalg.solve(Xs.T @ Xs + lam * np.eye(len(cols)), Xs.T @ target)
    A_hat[j, cols] = w

# --- did the flywheel recover the hidden operator? ---
mask = support
corr = np.corrcoef(A_true[mask], A_hat[mask])[0, 1]
rel_err = np.linalg.norm(A_hat[mask] - A_true[mask]) / np.linalg.norm(A_true[mask])
# one-step prediction error on held-out reactions
Xt, St, Yt = [], [], []
for _ in range(200):
    x = rng.normal(0, 1, n); shock = np.zeros(n); shock[rng.integers(n)] = rng.uniform(-1, 1)
    Xt.append(x); St.append(shock); Yt.append(A_true @ x + shock)
Xt, St, Yt = np.array(Xt), np.array(St), np.array(Yt)
pred = Xt @ A_hat.T + St
pred_err = np.linalg.norm(pred - Yt) / np.linalg.norm(Yt)

print("=== FLYWHEEL: learn the causal operator from observed reactions ===")
print(f"graph: {n} sectors, {support.sum()} signed causal edges (support)")
print(f"reaction pairs used: {M}")
print(f"operator recovery  corr(A_hat, A_true) = {corr:.3f}   (1.0 = perfect)")
print(f"operator rel. error                    = {rel_err:.3f}")
print(f"held-out 1-step reaction pred. error   = {pred_err:.3f}")

# --- propagate a shock with the LEARNED operator (the cascade now rides learned causality, not assumptions) ---
shock = np.zeros(n); shock[SECTORS.index("semis")] = -1.0  # e.g. a semiconductor supply shock
x = shock.copy(); cum = np.zeros(n); g = 0.7
for k in range(1, 5):
    x = A_hat @ x
    cum += (g ** k) * x
order = np.argsort(cum)
print("\n=== cascade from a 'semis' shock, via the LEARNED operator ===")
for i in list(order[:3]) + list(order[-3:]):
    print(f"  {SECTORS[i]:<12} {cum[i]:+.3f}")
print("\n(Validated on a simulated reaction stream so recovery is checkable. In production the pairs are REAL")
print(" reactions — news/market/credit step-to-step — and the learned A is the moat: it encodes how THIS economy")
print(" actually reacts, accumulated over time, uncopyable without the same history. Same math on the firm fabric / any lens.)")
