#!/usr/bin/env python3
"""
Regenerate the news-causality 'Effects' chains with GEMINI, grounded in the REAL market segments
present in the data so each chain still lights up the Demand Map. Honest split: Gemini draws the
*map* (which segments move, sign, order) — magnitudes/probabilities stay coarse and labelled.

Env: GEMINI_API_KEY (required), GEMINI_MODEL (default gemini-2.5-flash).
Out: panta-exposure/public/effects.json  (same schema the dashboard already reads).
SAFE: read-only on data; only writes effects.json. Refuses to run / overwrite without a key.
"""
import os, sys, json, requests
from collections import Counter

KEY = os.environ.get("GEMINI_API_KEY")
MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
if not KEY:
    sys.exit("GEMINI_API_KEY not set — refusing to run (won't overwrite effects.json). "
             "export GEMINI_API_KEY=... and re-run.")

orgs = json.load(open("lifesci_orgs_v2.json"))
df = Counter()
for o in orgs.values():
    for c in o["concepts"]:
        df[c] += 1
N = len(orgs)
# distinctive segment vocabulary: common enough to match many orgs, specific enough to be a 'market'
SEGMENTS = [c for c, d in df.most_common() if 0.02 * N <= d <= 0.5 * N][:44]

prompt = (
    "You generate market-event causal chains for an in-vitro diagnostics demand model "
    "(Siemens Healthineers Specialty Lab Solutions: hemostasis, coagulation, immunoassay, "
    "infectious-disease and specialty reagents).\n\n"
    "Use ONLY these market segments (verbatim) — they map to real clusters in our graph:\n"
    + ", ".join(SEGMENTS) + "\n\n"
    "Produce EXACTLY 4 plausible near-term events. For each, return:\n"
    '  - "event": one concrete sentence (a regulatory change, outbreak, reagent shortage, '
    "guideline update, reimbursement shift, or technology breakthrough).\n"
    '  - "p": a coarse likelihood in [0.2,0.7] (one decimal). Keep it modest and honest.\n'
    '  - "chain": 4-5 steps, each {"segment","sign","order","why"} where segment is from the list '
    'above, sign is "+" or "-" (demand rises/falls), order is 1 (1st-order), 2, or 3 (later ripple), '
    "and why is a short clause. Include at least one 2nd-order and one 3rd-order effect, and at least "
    "one negative sign. Make the causality realistic, not uniformly positive.\n\n"
    'Return ONLY a JSON array of these 4 objects. No prose, no markdown.'
)

r = requests.post(
    f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={KEY}",
    json={"contents": [{"parts": [{"text": prompt}]}],
          "generationConfig": {"temperature": 0.6, "responseMimeType": "application/json"}},
    timeout=60,
)
r.raise_for_status()
txt = "".join(p.get("text", "") for p in r.json()["candidates"][0]["content"]["parts"]).strip()
data = json.loads(txt)

# validate + coerce against the real vocabulary; drop steps whose segment isn't a known market
segset = set(SEGMENTS)
clean = []
for e in data:
    chain = [s for s in e.get("chain", [])
             if s.get("segment") in segset and s.get("sign") in ("+", "-") and s.get("order") in (1, 2, 3)]
    if len(chain) >= 3:
        clean.append({"event": str(e["event"]), "p": round(float(e.get("p", 0.4)), 2), "chain": chain})
if len(clean) < 2:
    sys.exit(f"Gemini returned too few valid chains ({len(clean)}). Not overwriting. Raw:\n{txt[:500]}")

out = "panta-exposure/public/effects.json"
json.dump(clean, open(out, "w"), ensure_ascii=False, indent=1)
print(f"DONE: {len(clean)} Gemini effect-chains (grounded in {len(SEGMENTS)} real segments) -> {out}")
for e in clean:
    print(f"  [{e['p']}] {e['event'][:70]}  ({len(e['chain'])} steps)")
