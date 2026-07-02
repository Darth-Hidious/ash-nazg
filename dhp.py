#!/usr/bin/env python3
"""
Dynamic Hawkes Processes (Okawa et al., KDD'21, arXiv:2105.11152) for Ash Nazg's causal layer.

Follows the paper:
  - communities (paper's "dimensions") = graph clusters of entities (Louvain on the REL graph);
  - per-community event streams = member activity timestamps;
  - intensity (Eq 5): lambda_m(t) = mu_m + f_m(t) * sum_{t_j<t} alpha_{m,m_j} * exp(-beta*(F_m(t)-F_m(t_j)))
        where f_m(t) is the latent dynamics function (the community's evolving state) and F_m is its integral;
  - latent dynamics f_m: a monotonic basis (b0 + sum_k s_k*sigmoid(t-c_k)), integral F_m analytic
        (b0*t + sum_k s_k*softplus(t-c_k)) -> guarantees f_m>=0 and the closed-form compensator;
  - exact NLL via the time-rescaling closed form (Eq 11-13): compensator term per event j is
        sum_m alpha_{m,m_j}/beta * (1 - exp(-beta*(F_m(T)-F_m(t_j)))).
Outputs: the learned alpha matrix (the causal map: m'->m influence), the branching-ratio stability
(rho(alpha/beta)<1), and Eq-15 predicted next-window intensity = gamma per community.

Static-Hawkes baseline (Eq 3) is the special case f_m=1; we learn the dynamics on top of it.
Usage: python3 dhp.py [max_communities=30] [max_events=3500] [epochs=400]
"""
import sys, datetime as dt
import numpy as np
import torch
import networkx as nx
import redis

MAXC   = int(sys.argv[1]) if len(sys.argv) > 1 else 30
MAXN   = int(sys.argv[2]) if len(sys.argv) > 2 else 3500
EPOCHS = int(sys.argv[3]) if len(sys.argv) > 3 else 400
DEV = "mps" if torch.backends.mps.is_available() else "cpu"
torch.manual_seed(0)

# ---------- load events from FalkorDB ----------
r = redis.Redis(host="127.0.0.1", port=6380)
r.execute_command("GRAPH.CONFIG", "SET", "RESULTSET_SIZE", "-1")
res = r.execute_command(
    "GRAPH.QUERY", "ashnazg",
    "MATCH (a:Node)-[e:REL]->(b:Node) WHERE e.event_time IS NOT NULL "
    "RETURN a.canonical, a.id, b.canonical, b.id, e.event_time")
rows = res[1]  # [header, rows, stats]

def cell(x):
    if isinstance(x, list): return cell(x[0]) if x else None
    if isinstance(x, bytes): return x.decode("utf-8", "ignore")
    return x
def key(canon, ident):
    c = cell(canon)
    return c if (c and str(c).strip()) else cell(ident)
def epoch_days(s):
    s = cell(s)
    try: return dt.datetime.strptime(str(s)[:14], "%Y%m%d%H%M%S").timestamp() / 86400.0
    except Exception: return None

edges, acts = [], []   # acts: (entity_key, day)
for row in rows:
    ka, kb = key(row[0], row[1]), key(row[2], row[3])
    d = epoch_days(row[4])
    if not ka or not kb or d is None or ka == kb: continue
    edges.append((ka, kb))
    acts.append((ka, d)); acts.append((kb, d))
print(f"loaded {len(edges)} edges, {len(acts)} activity events, device={DEV}")

# ---------- communities (Louvain on the co-occurrence graph) ----------
G = nx.Graph()
for a, b in edges: G.add_edge(a, b, weight=G.get_edge_data(a, b, {}).get("weight", 0) + 1)
parts = nx.community.louvain_communities(G, weight="weight", seed=0)
ent2comm = {e: i for i, p in enumerate(parts) for e in p}
# keep the MAXC most active communities
load = {}
for e, d in acts:
    c = ent2comm.get(e)
    if c is not None: load[c] = load.get(c, 0) + 1
keep = sorted(load, key=load.get, reverse=True)[:MAXC]
cidx = {c: i for i, c in enumerate(keep)}
M = len(keep)
# representative label per kept community = its top-degree members
labels = {}
for c in keep:
    members = [e for e in parts[c]]
    members.sort(key=lambda e: G.degree(e, weight="weight"), reverse=True)
    labels[cidx[c]] = ", ".join(members[:3])

ev = [(d, cidx[ent2comm[e]]) for e, d in acts if ent2comm.get(e) in cidx]
ev.sort()
if len(ev) > MAXN:  # subsample uniformly in time, keep order
    keepidx = np.linspace(0, len(ev) - 1, MAXN).astype(int)
    ev = [ev[i] for i in keepidx]
t0 = ev[0][0]
times = torch.tensor([e[0] - t0 for e in ev], dtype=torch.float32, device=DEV)
comm  = torch.tensor([e[1] for e in ev], dtype=torch.long, device=DEV)
N = len(ev); T = float(times.max()) + 1e-3
print(f"{M} communities, {N} events, span {T:.1f} days")
if M < 2 or N < 50:
    print("not enough community/event depth yet — re-run as the backfill fills."); sys.exit(0)

# ---------- DHP model ----------
K = 8
knots = torch.linspace(0, T, K, device=DEV)
mu_r = torch.zeros(M, device=DEV, requires_grad=True)
al_r = torch.full((M, M), -2.0, device=DEV, requires_grad=True)
be_r = torch.tensor(0.0, device=DEV, requires_grad=True)        # beta = softplus(be_r)
b0_r = torch.zeros(M, device=DEV, requires_grad=True)           # latent dynamics intercept
s_r  = torch.full((M, K), -2.0, device=DEV, requires_grad=True) # latent dynamics knot weights
sp = torch.nn.functional.softplus

def dynamics():
    b0, s = sp(b0_r), sp(s_r)                       # (M,), (M,K)  >=0
    dt_k = times[:, None] - knots[None, :]          # (N,K)
    SP = sp(dt_k); SG = torch.sigmoid(dt_k)         # (N,K)
    F = b0[:, None] * times[None, :] + s @ SP.T     # F_m(t_k): (M,N)
    fmat = b0[:, None] + s @ SG.T                   # f_m(t_k): (M,N)
    SP_T = sp(T - knots)                            # (K,)
    FT = b0 * T + s @ SP_T                          # F_m(T): (M,)
    return F, fmat, FT

def nll():
    mu, al, be = sp(mu_r), sp(al_r), sp(be_r) + 1e-3
    F, fmat, FT = dynamics()
    idx = torch.arange(N, device=DEV)
    Frow = F[comm, :]                               # (N,N) F of each event's community at all times
    Fdiag = Frow[idx, idx]                          # (N,)  F_{m_i}(t_i)
    mask = torch.tril(torch.ones(N, N, device=DEV, dtype=torch.bool), diagonal=-1)  # j<i
    arg = -be * (Fdiag[:, None] - Frow)             # (N,N); >=i half would overflow exp -> mask in the exponent
    arg = torch.where(mask, arg, torch.full_like(arg, -1e9))  # exp(-1e9)=0, avoids 0*inf=NaN
    decay = torch.exp(arg)                          # (N,N)
    Afull = al[comm][:, comm]                       # (N,N) alpha_{m_i, m_j}
    S = (Afull * decay).sum(1)                      # (N,)
    fself = fmat[comm, idx]                         # f_{m_i}(t_i)
    lam = mu[comm] + fself * S
    loglik = torch.log(lam + 1e-6).sum()
    # compensator (closed form): mu_m*T + sum_j sum_m alpha_{m,m_j}/be * (1-exp(-be*(F_m(T)-F_m(t_j))))
    E = 1.0 - torch.exp(-be * (FT[:, None] - F))    # (M,N)
    Acol = al[:, comm]                              # (M,N) alpha_{m, m_j}
    comp = mu.sum() * T + (Acol * E).sum() / be
    return -(loglik - comp)

opt = torch.optim.Adam([mu_r, al_r, be_r, b0_r, s_r], lr=0.02)
for ep in range(EPOCHS):
    opt.zero_grad(); loss = nll(); loss.backward()
    torch.nn.utils.clip_grad_norm_([mu_r, al_r, be_r, b0_r, s_r], 5.0)
    opt.step()
    if ep % 50 == 0 or ep == EPOCHS - 1:
        print(f"  epoch {ep:4d}  NLL {loss.item():.2f}")

# ---------- results: the causal map ----------
with torch.no_grad():
    mu, al, be = sp(mu_r), sp(al_r), sp(be_r) + 1e-3
    Anp = al.cpu().numpy(); beta = float(be)
    # branching ratio = spectral radius of alpha/beta (stability iff < 1)
    rho = float(np.max(np.abs(np.linalg.eigvals(Anp / beta))))
    F, fmat, FT = dynamics()
    # gamma = Eq-15 predicted events in next 7 days, per community
    dlt = 7.0
    SP_T2 = sp((T + dlt) - knots); b0, s = sp(b0_r), sp(s_r)
    FT2 = b0 * T + s @ SP_T2  # F_m(T+dlt)  (extrapolated)
    # contribution from all past events j to target m
    gj = (torch.exp(-be * (FT[:, None] - F)) - torch.exp(-be * (FT2[:, None] - F))) / be  # (M,N)
    Acol = al[:, comm]
    gamma = mu * dlt + (Acol * gj).sum(1)  # (M,)
    g = gamma.cpu().numpy()

print(f"\nbeta={beta:.3f}  branching ratio rho={rho:.3f}  ({'STABLE <1' if rho<1 else 'UNSTABLE >=1'})")
print("\nTop causal links (community m' --influences--> m, by learned alpha):")
pairs = [(Anp[m, mp], mp, m) for m in range(M) for mp in range(M) if m != mp]
pairs.sort(reverse=True)
for a, mp, m in pairs[:12]:
    print(f"  alpha={a:.3f}  [{labels[mp][:34]}]  -->  [{labels[m][:34]}]")
print("\nTop communities by gamma (predicted next-7d intensity):")
for m in np.argsort(-g)[:10]:
    print(f"  gamma={g[m]:.2f}  [{labels[m]}]")
np.savez("/Users/siddharthakovid/Downloads/ash-nazg/dhp_causal_map.npz",
         alpha=Anp, beta=beta, rho=rho, gamma=g,
         labels=np.array([labels[i] for i in range(M)], dtype=object))
print("\nsaved alpha causal-map + gamma -> dhp_causal_map.npz")
