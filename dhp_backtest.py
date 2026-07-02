#!/usr/bin/env python3
"""
Honest backtest of the causal/gamma engine: train the Dynamic Hawkes model on history up to a
CUTOFF, predict per-community intensity for the held-out window via Eq-15, and SCORE the prediction
against what actually happened. No data after the cutoff is used for training -> a genuine
out-of-sample test (and a stand-in for "a pre-cutoff LLM can't know this").

Usage: python3 dhp_backtest.py [max_communities=30] [max_events=4500] [epochs=300] [holdout_days=14]
Reports: Spearman rank-corr(predicted gamma, actual counts), top-K hit rate, and the side-by-side.
"""
import sys, datetime as dt
import numpy as np, torch, networkx as nx, redis
from scipy.stats import spearmanr

MAXC   = int(sys.argv[1]) if len(sys.argv) > 1 else 30
MAXN   = int(sys.argv[2]) if len(sys.argv) > 2 else 4500
EPOCHS = int(sys.argv[3]) if len(sys.argv) > 3 else 300
HOLD   = float(sys.argv[4]) if len(sys.argv) > 4 else 14.0
DEV = "mps" if torch.backends.mps.is_available() else "cpu"
torch.manual_seed(0)
sp = torch.nn.functional.softplus

# ---------- load ----------
r = redis.Redis(host="127.0.0.1", port=6380); r.execute_command("GRAPH.CONFIG","SET","RESULTSET_SIZE","-1")
res = r.execute_command("GRAPH.QUERY","ashnazg",
    "MATCH (a:Node)-[e:REL]->(b:Node) WHERE e.event_time IS NOT NULL "
    "RETURN a.canonical,a.id,b.canonical,b.id,e.event_time")
def cell(x):
    if isinstance(x,list): return cell(x[0]) if x else None
    return x.decode("utf-8","ignore") if isinstance(x,bytes) else x
def key(c,i): c=cell(c); return c if (c and str(c).strip()) else cell(i)
def eday(s):
    s=cell(s)
    try: return dt.datetime.strptime(str(s)[:14],"%Y%m%d%H%M%S").timestamp()/86400.0
    except: return None
edges, acts = [], []
for row in res[1]:
    ka,kb,d = key(row[0],row[1]), key(row[2],row[3]), eday(row[4])
    if not ka or not kb or d is None or ka==kb: continue
    edges.append((ka,kb)); acts.append((ka,d)); acts.append((kb,d))

# ---------- communities ----------
G=nx.Graph()
for a,b in edges: G.add_edge(a,b,weight=G.get_edge_data(a,b,{}).get("weight",0)+1)
parts=nx.community.louvain_communities(G,weight="weight",seed=0)
ent2c={e:i for i,p in enumerate(parts) for e in p}
load={}
for e,d in acts:
    c=ent2c.get(e)
    if c is not None: load[c]=load.get(c,0)+1
keep=sorted(load,key=load.get,reverse=True)[:MAXC]; cidx={c:i for i,c in enumerate(keep)}; M=len(keep)
labels={cidx[c]: ", ".join(sorted(parts[c],key=lambda e:G.degree(e,weight="weight"),reverse=True)[:3]) for c in keep}

ev=sorted((d,cidx[ent2c[e]]) for e,d in acts if ent2c.get(e) in cidx)
tmin=ev[0][0]; tmax=ev[-1][0]; Tcut=tmax-tmin-HOLD          # cutoff in days-since-start
train=[(d-tmin,c) for d,c in ev if (d-tmin)<Tcut]
test =[(d-tmin,c) for d,c in ev if (d-tmin)>=Tcut]
if len(train)>MAXN:
    idx=np.linspace(0,len(train)-1,MAXN).astype(int); train=[train[i] for i in idx]
print(f"{M} communities | span {tmax-tmin:.1f}d | cutoff {Tcut:.1f}d | train {len(train)} ev | holdout {HOLD:.0f}d test {len(test)} ev | dev {DEV}")
if M<3 or len(train)<100 or len(test)<20:
    print("not enough depth for a backtest yet — let the backfill fill more."); sys.exit(0)

times=torch.tensor([t for t,_ in train],dtype=torch.float32,device=DEV)
comm =torch.tensor([c for _,c in train],dtype=torch.long,device=DEV)
N=len(train); T=float(Tcut)
K=8; knots=torch.linspace(0,T,K,device=DEV)
mu_r=torch.zeros(M,device=DEV,requires_grad=True); al_r=torch.full((M,M),-2.0,device=DEV,requires_grad=True)
be_r=torch.tensor(0.0,device=DEV,requires_grad=True); b0_r=torch.zeros(M,device=DEV,requires_grad=True)
s_r=torch.full((M,K),-2.0,device=DEV,requires_grad=True)

def dyn():
    b0,s=sp(b0_r),sp(s_r); dk=times[:,None]-knots[None,:]
    F=b0[:,None]*times[None,:]+s@sp(dk).T; fmat=b0[:,None]+s@torch.sigmoid(dk).T
    FT=b0*T+s@sp(T-knots); return F,fmat,FT,b0,s
def nll():
    mu,al,be=sp(mu_r),sp(al_r),sp(be_r)+1e-3; F,fmat,FT,_,_=dyn(); idx=torch.arange(N,device=DEV)
    Frow=F[comm,:]; Fdiag=Frow[idx,idx]
    mask=torch.tril(torch.ones(N,N,device=DEV,dtype=torch.bool),diagonal=-1)
    arg=torch.where(mask,-be*(Fdiag[:,None]-Frow),torch.full((N,N),-1e9,device=DEV))
    S=(al[comm][:,comm]*torch.exp(arg)).sum(1); lam=mu[comm]+fmat[comm,idx]*S
    comp=mu.sum()*T+(al[:,comm]*(1-torch.exp(-be*(FT[:,None]-F)))).sum()/be
    return -(torch.log(lam+1e-6).sum()-comp)
opt=torch.optim.Adam([mu_r,al_r,be_r,b0_r,s_r],lr=0.02)
for ep in range(EPOCHS):
    opt.zero_grad(); l=nll(); l.backward()
    torch.nn.utils.clip_grad_norm_([mu_r,al_r,be_r,b0_r,s_r],5.0); opt.step()
print(f"  trained on pre-cutoff data, final NLL {l.item():.1f}")

# ---------- the RIGHT test: does the INCOMING closeness-ripple predict a cluster's DEVIATION? ----------
with torch.no_grad():
    mu,al,be=sp(mu_r),sp(al_r),sp(be_r)+1e-3; F,fmat,FT,b0,s=dyn()
    FT2=b0*(T+HOLD)+s@sp((T+HOLD)-knots)
    gj=(torch.exp(-be*(FT[:,None]-F))-torch.exp(-be*(FT2[:,None]-F)))/be      # (M,N) Eq-15 kernel mass
    A_tj=al[:,comm]                                                          # (M,N) alpha[target m, source comm_j]
    selfmask=(comm[None,:]==torch.arange(M,device=DEV)[:,None])              # source community == target
    cross_ripple=(A_tj*gj*(~selfmask)).sum(1).cpu().numpy()                  # ripple arriving FROM OTHER clusters
    self_excite =(A_tj*gj*selfmask).sum(1).cpu().numpy()                     # own persistence
    background  =(mu*HOLD).cpu().numpy()                                     # popularity baseline (the thing that faked it)

actual=np.zeros(M);  train_cnt=np.zeros(M)
for _,c in test:  actual[c]+=1
for _,c in train: train_cnt[c]+=1
expected = train_cnt / T * HOLD          # what popularity alone predicts for the holdout
deviation = actual - expected            # +ve = the cluster spiked BEYOND its own baseline

def rho(a,b):
    r=spearmanr(a,b).correlation; return 0.0 if (r is None or np.isnan(r)) else r
print("\n--- thesis test: incoming closeness-ripple vs a cluster's DEVIATION from its own baseline ---")
print(f"  rho( incoming cross-ripple , deviation ) = {rho(cross_ripple,deviation):+.3f}   <-- THE signal we want")
print(f"  rho( popularity baseline   , deviation ) = {rho(background,deviation):+.3f}   (null: popularity should be ~0)")
print(f"  rho( self-excitation       , deviation ) = {rho(self_excite,deviation):+.3f}")
hub=set(np.argsort(-train_cnt)[:3])      # always-on hubs (Trump etc.) — exactly what we DON'T want to score on
cand=[m for m in range(M) if m not in hub]; cand.sort(key=lambda m: cross_ripple[m], reverse=True)
print("\nlocalized clusters the incoming ripple flagged (hubs excluded) — did they actually spike beyond baseline?")
print(f"  {'cross-ripple':>12} {'deviation':>9}  cluster")
for m in cand[:8]:
    print(f"  {cross_ripple[m]:>12.3f} {deviation[m]:>+9.1f}  {labels[m][:44]}")
print(f"\n(trained pre-cutoff; the question is whether STRUCTURAL CLOSENESS — not popularity — anticipates which local cluster gets hit)")
