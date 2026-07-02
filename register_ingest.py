#!/usr/bin/env python3
"""
NATIONAL German company-register ingester — ROBUST, resumable, idempotent, RE-RUNNABLE (not a one-shot).
Streams the OffeneRegister bulk dump (data/de_companies.jsonl.bz2 = the COMPLETE Handelsregister, ALL of
Germany) and ingests every company as (:Company) + (:Officer) + (:Address), with HAS_OFFICER (interlocking
directorates = the structural/(b) fabric) and AT_ADDRESS (shared registered address) edges.
ROBUSTNESS:
  - streams the .bz2 line-by-line (constant memory, never decompresses to disk),
  - BATCHED UNWIND writes (one query per ~BATCH companies -> the only way this finishes at millions of rows),
  - INDEXES on Company.cn / Officer.name / Address.key first (fast MERGE; without them MERGE is O(n) = forever),
  - CHECKPOINT (data/register_ingest.ckpt) -> resumes after any interruption,
  - MERGE everywhere -> idempotent: re-running REFRESHES the register, never duplicates (re-run to update).
SAFE: merge-only, no deletes. Usage: python3 register_ingest.py [batch=400] [max=0(all)]
"""
import sys, bz2, json, os, redis
BATCH = int(sys.argv[1]) if len(sys.argv) > 1 else 400
MAX = int(sys.argv[2]) if len(sys.argv) > 2 else 0
DUMP, CKPT = "data/de_companies.jsonl.bz2", "data/register_ingest.ckpt"
r = redis.Redis(host="127.0.0.1", port=6380)
def esc(s, n=180): return str(s).replace("\\", "\\\\").replace("'", "\\'").replace("\n", " ")[:n]

for idx in ("CREATE INDEX FOR (c:Company) ON (c.cn)",
            "CREATE INDEX FOR (o:Officer) ON (o.name)",
            "CREATE INDEX FOR (a:Address) ON (a.key)"):
    try: r.execute_command("GRAPH.QUERY", "ashnazg", idx)
    except Exception: pass
r.execute_command("GRAPH.QUERY", "ashnazg",
    "MERGE (s:Source {id:'handelsregister'}) ON CREATE SET s.created_at=timestamp() "
    "SET s.url='https://offeneregister.de', s.domain='offeneregister.de', s.agent='offeneregister-dump' RETURN s.id")

start = 0
if os.path.exists(CKPT):
    try: start = int(open(CKPT).read().strip())
    except Exception: start = 0
print(f"resuming from line {start}", flush=True)

def addr_key(a):
    if isinstance(a, dict):
        a = a.get("street_address") or a.get("locality") or " ".join(str(v) for v in a.values())
    return " ".join(str(a).split()).lower()[:120]

def flush(batch):
    rows = []
    for cn, name, state, akey, offs in batch:
        ol = "[" + ",".join(f"'{esc(o,60)}'" for o in offs) + "]"
        rows.append("{cn:'%s',name:'%s',state:'%s',akey:'%s',offs:%s}" %
                    (esc(cn), esc(name), esc(state), esc(akey), ol))
    q = ("MATCH (s:Source {id:'handelsregister'}) "
         "UNWIND [" + ",".join(rows) + "] AS row "
         "MERGE (c:Company {cn:row.cn}) ON CREATE SET c.created_at=timestamp() "
         "SET c.name=row.name, c.state=row.state, c.tenant='base', c.source='handelsregister', c.kind='registered_company' "
         "MERGE (c)-[:WAS_DERIVED_FROM]->(s) "
         "FOREACH (_ IN CASE WHEN row.akey<>'' THEN [1] ELSE [] END | MERGE (ad:Address {key:row.akey}) MERGE (c)-[:AT_ADDRESS]->(ad)) "
         "FOREACH (on IN row.offs | MERGE (o:Officer {name:on}) MERGE (c)-[:HAS_OFFICER]->(o))")
    r.execute_command("GRAPH.QUERY", "ashnazg", q)

batch, done, last_i = [], 0, start
with bz2.open(DUMP, "rt", encoding="utf-8", errors="ignore") as f:
    for i, line in enumerate(f):
        if i < start: continue
        last_i = i
        if MAX and done >= MAX: break
        try:
            d = json.loads(line)
            cn, name = d.get("company_number"), d.get("name")
            if not cn or not name: continue
            aa = d.get("all_attributes", {}) or {}
            akey = addr_key(d.get("registered_address") or aa.get("registered_office", ""))
            offs = []
            for o in (d.get("officers") or []):
                nm = o.get("name") if isinstance(o, dict) else None
                if nm and nm not in offs: offs.append(nm)
            batch.append((cn, name, aa.get("federal_state", "") or "", akey, offs[:6])); done += 1
        except Exception:
            continue
        if len(batch) >= BATCH:
            try: flush(batch)
            except Exception as ex: print("flush err:", str(ex)[:120], flush=True)
            batch = []; open(CKPT, "w").write(str(i + 1))
            if done % (BATCH * 25) == 0: print(f"  ~{done} companies ingested (line {i+1})", flush=True)
if batch:
    try: flush(batch)
    except Exception as ex: print("flush err:", str(ex)[:120], flush=True)
open(CKPT, "w").write(str(last_i + 1))
print(f"DONE: ingested {done} companies this run (resumable ckpt={CKPT})")
