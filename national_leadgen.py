#!/usr/bin/env python3
"""
NATIONAL structural lead-gen on the full :Company register (5.3M) — no embedding needed (the latent leg comes
with region embeddings later). From a seed company, find structurally-linked companies via SHARED OFFICERS
(interlocking directors) and SHARED ADDRESSES, HUB-CAPPED inline (drop common-name officers / mass-registration
addresses that over-link — the entity-resolution caveat handled pragmatically). LOCAL expansion only (bounded;
NO global aggregation — those time out at 5.3M). Output: linked firms + why + sector + provenance.
SAFE: read-only. Usage: python3 national_leadgen.py "Seed name fragment" [cap=12]
"""
import sys, redis
from collections import defaultdict
SEED = sys.argv[1] if len(sys.argv) > 1 else "Maschinenbau"
CAP = int(sys.argv[2]) if len(sys.argv) > 2 else 12
r = redis.Redis(host="127.0.0.1", port=6380)
def cell(x):
    if isinstance(x, list): return cell(x[0]) if x else None
    return x.decode("utf-8", "ignore") if isinstance(x, bytes) else x
def esc(s): return str(s).replace("\\", "\\\\").replace("'", "\\'")

res = r.execute_command("GRAPH.QUERY", "ashnazg",
    f"MATCH (c:Company)-[:HAS_OFFICER]->(:Officer) WHERE c.name CONTAINS '{esc(SEED)}' RETURN c.cn, c.name LIMIT 1")[1]
if not res:
    print(f"no company with officers matched '{SEED}'"); sys.exit(0)
scn, sname = cell(res[0][0]), cell(res[0][1])
print(f"seed: {sname} ({scn})\n")

leads = defaultdict(lambda: {"name": "", "sector": "", "why": []})

q_off = (f"MATCH (s:Company {{cn:'{esc(scn)}'}})-[:HAS_OFFICER]->(o:Officer)<-[:HAS_OFFICER]-(c:Company) "
         f"WHERE c.cn <> '{esc(scn)}' "
         f"WITH o.name AS off, collect(distinct {{cn:c.cn, name:c.name, sector:c.sector}}) AS cos "
         f"WHERE size(cos) <= {CAP} "
         f"UNWIND cos AS co RETURN co.cn, co.name, co.sector, off LIMIT 60")
for row in r.execute_command("GRAPH.QUERY", "ashnazg", q_off)[1]:
    cn, nm, sec, off = cell(row[0]), cell(row[1]), cell(row[2]), cell(row[3])
    a = leads[cn]; a["name"] = nm; a["sector"] = sec or ""; a["why"].append(f"shares director '{off}'")

q_addr = (f"MATCH (s:Company {{cn:'{esc(scn)}'}})-[:AT_ADDRESS]->(ad:Address)<-[:AT_ADDRESS]-(c:Company) "
          f"WHERE c.cn <> '{esc(scn)}' "
          f"WITH ad.key AS akey, collect(distinct {{cn:c.cn, name:c.name, sector:c.sector}}) AS cos "
          f"WHERE size(cos) <= {CAP} "
          f"UNWIND cos AS co RETURN co.cn, co.name, co.sector, akey LIMIT 60")
for row in r.execute_command("GRAPH.QUERY", "ashnazg", q_addr)[1]:
    cn, nm, sec, ak = cell(row[0]), cell(row[1]), cell(row[2]), cell(row[3])
    a = leads[cn]; a["name"] = nm; a["sector"] = sec or ""; a["why"].append(f"shares address '{ak}'")

ranked = sorted(leads.items(), key=lambda kv: len(kv[1]["why"]), reverse=True)
print(f"structural leads ({len(ranked)} found):")
for cn, a in ranked[:15]:
    print(f"  {a['name'][:46]:<48} | {(a['sector'] or '')[:14]:<14} | {'; '.join(a['why'][:2])}")
if not ranked:
    print("  (seed has no non-hub officer/address links — try another seed)")
print(f"\n(national :Company register 5.3M; shared-officer/address hub-capped at {CAP}; provenance -> Source 'handelsregister')")
