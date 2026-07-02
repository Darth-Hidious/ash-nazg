#!/usr/bin/env python3
"""
v1 CASCADE — PROBABILISTIC, seeded from a real Polymarket :MacroEvent. Expected impact = P(event,market) x
effect(LLM gene prior). Shows the market's CALIBRATED probability, the LLM's PRIOR effect (flagged uncertain),
and the product, with an honest wide-band caveat (the effect is an unvalidated prior, not a measured number).
Lands on firms via the latent fabric. Memory-light. SAFE: read-only.
Usage: python3 cascade_v1.py "Taiwan"   (keyword to pick the macro event)
"""
import sys, requests, redis
KW = sys.argv[1] if len(sys.argv) > 1 else "Taiwan"
LLM, EMBED = "http://127.0.0.1:8081/v1/chat/completions", "http://127.0.0.1:8082/v1/embeddings"
r = redis.Redis(host="127.0.0.1", port=6380)
def cell(x):
    if isinstance(x, list): return cell(x[0]) if x else None
    return x.decode("utf-8", "ignore") if isinstance(x, bytes) else x
def esc(s): return str(s).replace("\\", "\\\\").replace("'", "\\'")

res = r.execute_command("GRAPH.QUERY", "ashnazg",
    f"MATCH (e:MacroEvent) WHERE e.question CONTAINS '{esc(KW)}' RETURN e.question, e.prob ORDER BY e.volume DESC LIMIT 1")[1]
if not res:
    print(f"no :MacroEvent matched '{KW}'"); sys.exit(0)
question, prob = cell(res[0][0]), float(cell(res[0][1]))
print(f"EVENT (Polymarket): {question}\nmarket P = {prob:.2f}\n")

prompt = (f"A market-priced event: '{question}'. IF it occurs, trace its propagation through industry as a causal "
          f"chain of 4-6 hops. For EACH hop output ONE line EXACTLY:\n"
          f"sector_or_product | sign(+ or -) | magnitude(0..1) | lag_weeks | one-clause why\n"
          f"Causal/time order. Terse, realistic, no preamble, no numbering.")
msg = requests.post(LLM, json={"messages": [{"role": "user", "content": prompt}], "temperature": 0.3,
                               "max_tokens": 2500}, timeout=200).json()["choices"][0]["message"]
text = (msg.get("content") or "").strip() or (msg.get("reasoning_content") or "")
raw = [[p.strip() for p in ln.split("|")][:5] for ln in text.splitlines() if ln.count("|") >= 3]
seen, hops = set(), []
for h in raw:
    sec = h[0].lstrip("*-0123456789.` ").strip(); low = sec.lower()
    if not sec or "magnitude(0" in low or "sign(+" in low or "format" in low or low in seen:
        continue
    seen.add(low); h[0] = sec; hops.append(h)
hops = hops[:6]

def embed(t):
    return requests.post(EMBED, json={"input": [t], "model": "qwen3"}, timeout=60).json()["data"][0]["embedding"]

print(f"{'hop':<30} {'sign':<4} {'effect(prior)':>12} {'P(mkt)':>7} {'EXPECTED':>9}   exposed firms")
for h in hops:
    sec, sign = h[0], (h[1] if len(h) > 1 else "?")
    try: mag = float(h[2])
    except Exception: mag = 0.0
    exp = prob * mag
    try:
        lit = ",".join(str(x) for x in embed(sec))
        rows = r.execute_command("GRAPH.QUERY", "ashnazg",
            f"CALL db.idx.vector.queryNodes('LocalBiz','embedding',3, vecf32([{lit}])) YIELD node RETURN node.name")[1]
        firms = ", ".join(cell(x[0]) for x in rows[:2])
    except Exception as ex:
        firms = f"(landing failed)"
    print(f"  {sec[:28]:<28} {sign:<4} {mag:>12.2f} {prob:>7.2f} {exp:>9.2f}   {firms}")
print(f"\n(EXPECTED = market P x LLM-prior effect. The effect is an UNVALIDATED PRIOR -> the real uncertainty band is")
print(f" WIDE; not a measured number. Calibrated against bank/news outcomes later. Landing via latent :LocalBiz fabric.)")
