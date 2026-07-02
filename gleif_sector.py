#!/usr/bin/env python3
"""
SECTOR layer for the German firm graph (the "dense connective tissue" — sector co-membership).
GLEIF has no NACE/WZ industry code, and offeneregister's API is dead, so sector is INFERRED from the firm
name via a transparent German/English keyword map (the user-sanctioned "inferred from name" proxy; flagged
as heuristic, not a registry code). Sets n.sector and links (Firm)-[:IN_SECTOR]->(:Sector) (STAR topology,
sparse, O(K) edges/sector — never a clique). The 'other' junk-drawer gets the tag but NO edge.
SAFE: SET + MERGE only, no deletes, bounded. Usage: python3 gleif_sector.py
"""
import redis
r = redis.Redis(host="127.0.0.1", port=6380)
def cell(x):
    if isinstance(x, list): return cell(x[0]) if x else None
    return x.decode("utf-8", "ignore") if isinstance(x, bytes) else x
def esc(s): return str(s).replace("\\", "\\\\").replace("'", "\\'")

# ordered: most specific first (so 'steuerberatung' wins before generic 'beratung'/'verwaltung')
RULES = [
    ("tax_advisory",     ["steuerberat", "steuerkanzlei", "wirtschaftsprüf", "treuhand"]),
    ("legal",            ["rechtsanwalt", "kanzlei", "notar"]),
    ("real_estate",      ["immobilien", "wohnungs", "grundstück", "hausverwalt", "bauträger", "grundbesitz"]),
    ("construction",     ["baugesellschaft", "hochbau", "tiefbau", "bauunternehm", "elektro", "sanitär", "dachdeck", "malerei"]),
    ("logistics",        ["logistik", "spedition", "transport", "fracht", "kurier"]),
    ("healthcare",       ["pharma", "arznei", "medizin", "klinik", "gesundheit", "dental", "apotheke", "praxis"]),
    ("technology",       ["software", "digital", "systems", "cyber", "daten", " it ", "it-", "tech ", "technologie", "computer", "cloud"]),
    ("energy",           ["energie", "solar", "windkraft", "photovolta", "strom", "energy"]),
    ("automotive",       ["kfz", "fahrzeug", "automobil", "autohaus", " auto"]),
    ("hospitality",      ["gastronomie", "restaurant", "hotel", "catering", "gaststätt"]),
    ("media_marketing",  ["medien", "marketing", "werbung", "agentur", "media", "kommunikation"]),
    ("agriculture",      ["agrar", "landwirt", "forst", "garten"]),
    ("care",             ["pflege", "senioren", "betreuung", "kinder"]),
    ("trade",            ["handel", "vertrieb", "trading", "großhandel", "einzelhandel"]),
    ("finance_holding",  ["beteiligung", "holding", "vermögens", "kapital", "invest", "finanz", "capital", "verwaltungs"]),
    ("consulting",       ["beratung", "consult", "unternehmensberat"]),
]
def sector_of(name):
    n = " " + name.lower() + " "
    for sec, kws in RULES:
        if any(k in n for k in kws): return sec
    return "other"

rows = r.execute_command("GRAPH.QUERY", "ashnazg",
    "MATCH (n:Firm) WHERE n.name IS NOT NULL RETURN n.lei, n.name")[1]
tagged, edged = 0, 0
for row in rows:
    lei, name = cell(row[0]), cell(row[1])
    if not lei or not name: continue
    sec = sector_of(name)
    r.execute_command("GRAPH.QUERY", "ashnazg",
        f"MATCH (n:Firm {{lei:'{esc(lei)}'}}) SET n.sector='{sec}' RETURN 1"); tagged += 1
    if sec != "other":
        r.execute_command("GRAPH.QUERY", "ashnazg",
            f"MATCH (n:Firm {{lei:'{esc(lei)}'}}) MERGE (s:Sector {{name:'{sec}'}}) ON CREATE SET s.kind='sector' "
            f"MERGE (n)-[:IN_SECTOR]->(s) RETURN 1"); edged += 1
    if tagged % 1000 == 0: print(f"... {tagged} tagged, {edged} sector edges", flush=True)
print(f"DONE: {tagged} firms tagged, {edged} IN_SECTOR edges")
