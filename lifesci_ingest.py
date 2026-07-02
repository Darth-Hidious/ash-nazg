#!/usr/bin/env python3
"""
SIEMENS demo substrate — life-sciences org universe + demand signals from OpenAlex (free, no key).
For Julian Schepp (Siemens Healthineers Specialty Lab Solutions, Marburg = ex-Behringwerke: hemostasis +
immunoassay reagents / biological intermediates). We query OpenAlex WORKS across the demand topics that draw on
such intermediates, collect the ORGANISATIONS (companies, labs, hospitals, institutes) attached to them, and
tally which topics each org appears under -> an org x topic profile. That profile IS the demand signal: an org
researching/trialling in these areas is a candidate market/customer, beyond the personal network.
Output: lifesci_orgs.json. SAFE: read-only HTTP, polite (mailto + stagger).
"""
import requests, json, time, sys
from collections import defaultdict

MAILTO = "siddharthayashkovid@gmail.com"
PER = int(sys.argv[1]) if len(sys.argv) > 1 else 180          # works per topic
# the demand space around Marburg's biological intermediates (hemostasis + immunoassay + IVD)
TOPICS = {
    "immunoassay": "immunoassay",
    "hemostasis/coagulation": "hemostasis coagulation assay",
    "in-vitro diagnostics": "in vitro diagnostic device",
    "clinical chemistry": "clinical chemistry analyzer",
    "plasma proteins": "blood plasma protein reagent",
    "biomarkers": "biomarker diagnostic assay",
    "point-of-care": "point of care testing",
    "autoimmune dx": "autoimmune antibody diagnostics",
    "infectious dx": "infectious disease diagnostic test",
    "cardiac markers": "cardiac biomarker troponin",
    "coagulation factor": "coagulation factor concentrate",
    "reference materials": "calibrator control reference material diagnostics",
}
KEEP_TYPES = {"company", "facility", "education", "healthcare", "government", "nonprofit"}

def works(query, per):
    out, cursor = [], "*"
    while len(out) < per:
        try:
            r = requests.get("https://api.openalex.org/works", params={
                "search": query, "per-page": min(200, per - len(out)), "cursor": cursor,
                "select": "id,authorships,publication_year", "mailto": MAILTO}, timeout=30)
            d = r.json()
        except Exception as e:
            print("  ! ", e); break
        res = d.get("results", [])
        if not res: break
        out += res
        cursor = d.get("meta", {}).get("next_cursor")
        if not cursor: break
        time.sleep(0.5)
    return out

orgs = defaultdict(lambda: {"type": None, "country": None, "topics": defaultdict(int), "id": None})
for label, q in TOPICS.items():
    ws = works(q, PER)
    seen_here = set()
    for w in ws:
        for a in w.get("authorships", []):
            for i in (a.get("institutions") or []):
                nm = i.get("display_name")
                if not nm or i.get("type") not in KEEP_TYPES:
                    continue
                o = orgs[nm]; o["type"] = i.get("type"); o["country"] = i.get("country_code"); o["id"] = i.get("id")
                if nm not in seen_here:                      # count each org once per topic
                    o["topics"][label] += 1; seen_here.add(nm)
    print(f"  {label:<22} {len(ws)} works · {len(seen_here)} orgs", flush=True)
    time.sleep(0.6)

# keep orgs that appear in >=2 topics (real demand footprint, less noise)
final = {nm: {"type": o["type"], "country": o["country"], "id": o["id"], "topics": dict(o["topics"])}
         for nm, o in orgs.items() if len(o["topics"]) >= 2}
json.dump(final, open("lifesci_orgs.json", "w"), ensure_ascii=False)
print(f"\nDONE: {len(final)} organisations (>=2 demand topics) -> lifesci_orgs.json")
from collections import Counter
print("by type:", dict(Counter(o["type"] for o in final.values())))
print("sample companies:", [nm for nm,o in final.items() if o["type"]=="company"][:8])
