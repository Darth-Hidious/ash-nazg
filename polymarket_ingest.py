#!/usr/bin/env python3
"""
Polymarket MACRO-PRIOR layer: pull prediction-market probabilities (free gamma API) for economically-relevant
events -> (:MacroEvent {question, prob, volume, end_date, source='polymarket'}) + provenance. These are
CALIBRATED, uncertainty-quantified P(shock) for the UPSTREAM shock sources ONLY (cascade scales effects by them;
LLM genes map event->cluster). Memory-light (a few hundred nodes). SAFE: merge-only, no deletes.
Usage: python3 polymarket_ingest.py [pages=4]
"""
import sys, json, requests, redis
PAGES = int(sys.argv[1]) if len(sys.argv) > 1 else 4
LIMIT, API = 500, "https://gamma-api.polymarket.com/markets"
HDRS = {"User-Agent": "ash-nazg-research/1.0"}
r = redis.Redis(host="127.0.0.1", port=6380)
def esc(s): return str(s).replace("\\", "\\\\").replace("'", "\\'")
KW = ["tariff", "trade war", "oil", "crude", "natural gas", " lng", "energy", "opec", "inflation", "cpi",
      "interest rate", "rate cut", "rate hike", " fed ", "ecb", "recession", "gdp", "china", "taiwan",
      "russia", "ukraine", "sanction", " war ", "copper", "steel", "aluminum", "aluminium", "lithium",
      "cobalt", "tantalum", "semiconductor", " chip", "supply chain", "strike", "germany", "german",
      "euro", "eur/usd", "nvidia", "tsmc", "gold", "wheat", "grain", "shipping", "freight"]
r.execute_command("GRAPH.QUERY", "ashnazg",
    "MERGE (s:Source {id:'polymarket'}) ON CREATE SET s.created_at=timestamp() "
    "SET s.url='https://polymarket.com', s.domain='polymarket.com', s.agent='gamma-api' RETURN s.id")
def relevant(q):
    ql = " " + q.lower() + " "
    return any(k in ql for k in KW)
written = 0
for pg in range(PAGES):
    try:
        ms = requests.get(API, params={"closed": "false", "limit": LIMIT, "offset": pg * LIMIT},
                          headers=HDRS, timeout=30).json()
    except Exception as ex:
        print("page err:", ex, flush=True); break
    if not ms: break
    for m in ms:
        q = m.get("question") or ""
        if not q or not relevant(q):
            continue
        try:
            prob = float(json.loads(m.get("outcomePrices") or "[]")[0])
        except Exception:
            continue
        mid = str(m.get("id") or m.get("conditionId") or q[:40])
        try: vol = float(m.get("volume") or 0)
        except Exception: vol = 0.0
        qq = (f"MERGE (e:MacroEvent {{id:'{esc(mid)}'}}) ON CREATE SET e.created_at=timestamp() "
              f"SET e.question='{esc(q)}', e.prob={prob}, e.volume={vol}, e.end_date='{esc(m.get('endDate') or '')}', "
              f"e.source='polymarket', e.kind='macro_event' "
              f"WITH e MATCH (s:Source {{id:'polymarket'}}) MERGE (e)-[:WAS_DERIVED_FROM]->(s) RETURN e.id")
        try:
            r.execute_command("GRAPH.QUERY", "ashnazg", qq); written += 1
        except Exception:
            pass
print(f"DONE: {written} economically-relevant macro events ingested (:MacroEvent, polymarket priors)")
