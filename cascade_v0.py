#!/usr/bin/env python3
"""
v0 CASCADE (prior-based, HONEST). An LLM propagates a shock through industry as a signed/lagged chain of
sector/plane hops (the causal genes — PRIORS, not verified causality), and the LATENT fabric lands each hop
onto real firms (embed the hop -> KNN over :LocalBiz). Demonstrates: shock -> propagation path -> exposed firms
+ why. Magnitudes/signs are LLM priors (real version = IO-table coefficients + bank-outcome calibration, scaled
by Polymarket P(shock) with uncertainty bands). All local. SAFE: read-only.
Usage: python3 cascade_v0.py "Tantalum price spike"
"""
import sys, requests, redis
SHOCK = sys.argv[1] if len(sys.argv) > 1 else "Tantalum price spike"
LLM, EMBED = "http://127.0.0.1:8081/v1/chat/completions", "http://127.0.0.1:8082/v1/embeddings"
r = redis.Redis(host="127.0.0.1", port=6380)
def cell(x):
    if isinstance(x, list): return cell(x[0]) if x else None
    return x.decode("utf-8", "ignore") if isinstance(x, bytes) else x

prompt = (f"A shock occurs: '{SHOCK}'. Trace how it propagates through industry as a causal chain of 4-6 hops. "
          f"For EACH hop output ONE line EXACTLY in this format:\n"
          f"sector_or_product | sign(+ or -) | magnitude(0..1) | lag_weeks | one-clause why\n"
          f"Order by causal/time order. Terse, realistic, no preamble, no numbering.")
resp = requests.post(LLM, json={"messages": [{"role": "user", "content": prompt}],
                                "temperature": 0.3, "max_tokens": 2500}, timeout=200)
msg = resp.json()["choices"][0]["message"]
text = (msg.get("content") or "").strip() or (msg.get("reasoning_content") or "")
raw = [[p.strip() for p in ln.split("|")][:5] for ln in text.splitlines() if ln.count("|") >= 3]
seen, hops = set(), []
for h in raw:
    sec = h[0].lstrip("*-0123456789.` ").strip()          # strip bullets/numbering/backticks
    low = sec.lower()
    if not sec or "magnitude(0" in low or "sign(+" in low or "format" in low:
        continue                                            # drop the echoed format spec
    if low in seen:
        continue                                            # dedup repeats from the reasoning dump
    seen.add(low); h[0] = sec; hops.append(h)
hops = hops[:6]

print(f"SHOCK: {SHOCK}\n")
print("propagation chain (LLM PRIOR genes — NOT verified causality):")
for h in hops:
    print("  " + " | ".join(h))

def embed(t):
    return requests.post(EMBED, json={"input": [t], "model": "qwen3"}, timeout=60).json()["data"][0]["embedding"]

print("\nexposed firms (latent landing of each hop onto real businesses):")
for h in hops:
    sector = h[0]
    sign = h[1] if len(h) > 1 else "?"
    try:
        lit = ",".join(str(x) for x in embed(sector))
        q = (f"CALL db.idx.vector.queryNodes('LocalBiz','embedding',4, vecf32([{lit}])) YIELD node,score "
             f"RETURN node.name, node.sector")
        rows = r.execute_command("GRAPH.QUERY", "ashnazg", q)[1]
        firms = [f"{cell(x[0])}({cell(x[1])})" for x in rows][:3]
    except Exception as ex:
        firms = [f"(landing failed: {str(ex)[:50]})"]
    print(f"  [{sector[:34]:<34}] sign={sign:<2}: {firms}")
print(f"\n(magnitudes/signs are LLM PRIORS, flagged; real = IO coefficients + bank-outcome calibration, scaled by")
print(f" Polymarket P(shock) ± uncertainty. Landing via the latent :LocalBiz fabric. v0 — proves the mechanism.)")
