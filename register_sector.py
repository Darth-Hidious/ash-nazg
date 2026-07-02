#!/usr/bin/env python3
"""
Sector-tag the national :Company register (name-inferred), streaming the LOCAL dump (no re-download).
v0 prerequisite for both the lead-gen sector signal AND the cascade's firm<->sector mapping. Batched UNWIND
SET, checkpointed (resumable), idempotent. Name-keyword is a transparent proxy (register has no business
purpose); ~40% get a sector, rest stay untagged. SAFE: SET only, no deletes. Usage: python3 register_sector.py [batch=1000]
"""
import sys, bz2, json, os, redis
BATCH = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
DUMP, CKPT = "data/de_companies.jsonl.bz2", "data/register_sector.ckpt"
r = redis.Redis(host="127.0.0.1", port=6380)
def esc(s): return str(s).replace("\\", "\\\\").replace("'", "\\'")

RULES = [
    ("tax_advisory",    ["steuerberat", "steuerkanzlei", "wirtschaftsprüf", "treuhand"]),
    ("legal",           ["rechtsanwalt", "kanzlei", "notar"]),
    ("real_estate",     ["immobilien", "wohnungs", "grundstück", "hausverwalt", "bauträger", "grundbesitz"]),
    ("construction",    ["baugesellschaft", "hochbau", "tiefbau", "bauunternehm", "elektro", "sanitär", "dachdeck", "malerei", "gebäude"]),
    ("logistics",       ["logistik", "spedition", "transport", "fracht", "kurier"]),
    ("healthcare",      ["pharma", "arznei", "medizin", "klinik", "gesundheit", "dental", "apotheke", "praxis", "pflege"]),
    ("technology",      ["software", "digital", "systems", "cyber", "technologie", "computer", "cloud", "data"]),
    ("energy",          ["energie", "solar", "windkraft", "photovolta", "energy"]),
    ("automotive",      ["kfz", "fahrzeug", "automobil", "autohaus"]),
    ("hospitality",     ["gastronomie", "restaurant", "hotel", "catering", "gaststätt"]),
    ("media_marketing", ["medien", "marketing", "werbung", "agentur", "kommunikation"]),
    ("agriculture",     ["agrar", "landwirt", "forst"]),
    ("trade",           ["handel", "vertrieb", "großhandel", "einzelhandel"]),
    ("finance_holding", ["beteiligung", "holding", "vermögens", "kapital", "invest", "finanz", "capital", "verwaltungs"]),
    ("consulting",      ["beratung", "consult"]),
]
def sector_of(name):
    n = " " + name.lower() + " "
    for sec, kws in RULES:
        if any(k in n for k in kws): return sec
    return "other"

start = 0
if os.path.exists(CKPT):
    try: start = int(open(CKPT).read().strip())
    except Exception: start = 0
print(f"resuming from line {start}", flush=True)

def flush(rows):
    lst = "[" + ",".join("{cn:'%s',sec:'%s'}" % (esc(cn), sec) for cn, sec in rows) + "]"
    r.execute_command("GRAPH.QUERY", "ashnazg",
        f"UNWIND {lst} AS row MATCH (c:Company {{cn:row.cn}}) SET c.sector=row.sec")

batch, done, last = [], 0, start
with bz2.open(DUMP, "rt", encoding="utf-8", errors="ignore") as f:
    for i, line in enumerate(f):
        if i < start: continue
        last = i
        try:
            d = json.loads(line); cn, name = d.get("company_number"), d.get("name")
            if not cn or not name: continue
            sec = sector_of(name)
            if sec == "other": continue
            batch.append((cn, sec)); done += 1
        except Exception:
            continue
        if len(batch) >= BATCH:
            try: flush(batch)
            except Exception as ex: print("err:", str(ex)[:100], flush=True)
            batch = []; open(CKPT, "w").write(str(i + 1))
            if done % (BATCH * 20) == 0: print(f"  tagged {done} (line {i+1})", flush=True)
if batch:
    try: flush(batch)
    except Exception as ex: print("err:", str(ex)[:100], flush=True)
open(CKPT, "w").write(str(last + 1))
print(f"DONE: sector-tagged {done} companies")
