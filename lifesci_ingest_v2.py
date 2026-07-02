#!/usr/bin/env python3
"""
Substrate v2 — RICHER + LARGER + with EVIDENCE. For each work we also capture its fine-grained OpenAlex
CONCEPTS (hundreds, not 12 buckets) and keep representative works per org as clickable evidence. This makes
org fingerprints specific enough that similarity is meaningful (not 'everyone does immunoassay') and every
candidate can be justified with a real paper. Output: lifesci_orgs_v2.json. SAFE: read-only HTTP, polite.
"""
import requests, json, time, sys
from collections import defaultdict

MAILTO = "siddharthayashkovid@gmail.com"
PER = int(sys.argv[1]) if len(sys.argv) > 1 else 400          # works per topic (bigger)
TOPICS = {
    "immunoassay": "immunoassay", "hemostasis/coagulation": "hemostasis coagulation assay",
    "in-vitro diagnostics": "in vitro diagnostic device", "clinical chemistry": "clinical chemistry analyzer",
    "plasma proteins": "blood plasma protein reagent", "biomarkers": "biomarker diagnostic assay",
    "point-of-care": "point of care testing", "autoimmune dx": "autoimmune antibody diagnostics",
    "infectious dx": "infectious disease diagnostic test", "cardiac markers": "cardiac biomarker troponin",
    "coagulation factor": "coagulation factor concentrate", "reference materials": "calibrator control reference material",
    "antibody reagents": "monoclonal antibody reagent production", "enzyme assays": "enzyme substrate assay diagnostics",
    "companion dx": "companion diagnostics", "veterinary dx": "veterinary diagnostic test",
}
KEEP = {"company", "facility", "education", "healthcare", "government", "nonprofit"}

def works(query, per):
    out, cursor = [], "*"
    while len(out) < per:
        try:
            d = requests.get("https://api.openalex.org/works", params={
                "search": query, "per-page": min(200, per - len(out)), "cursor": cursor,
                "select": "id,title,authorships,concepts", "mailto": MAILTO}, timeout=30).json()
        except Exception as e:
            print("  !", e); break
        res = d.get("results", [])
        if not res: break
        out += res; cursor = d.get("meta", {}).get("next_cursor")
        if not cursor: break
        time.sleep(0.4)
    return out

orgs = defaultdict(lambda: {"type": None, "country": None, "id": None,
                            "concepts": defaultdict(float), "topics": set(), "evidence": []})
for label, q in TOPICS.items():
    ws = works(q, PER); seen = set()
    for w in ws:
        concs = [(c["display_name"], c.get("score", 0)) for c in (w.get("concepts") or [])
                 if c.get("level", 0) >= 1 and c.get("score", 0) >= 0.3]
        insts = [i for a in w.get("authorships", []) for i in (a.get("institutions") or [])
                 if i.get("display_name") and i.get("type") in KEEP]
        for i in insts:
            nm = i["display_name"]; o = orgs[nm]
            o["type"] = i.get("type"); o["country"] = i.get("country_code"); o["id"] = i.get("id")
            o["topics"].add(label)
            for cn, sc in concs: o["concepts"][cn] += sc
            if nm not in seen and w.get("title") and len(o["evidence"]) < 4:
                o["evidence"].append({"title": w["title"][:120], "id": w["id"], "topic": label})
        for i in insts: seen.add(i["display_name"])
    print(f"  {label:<22} {len(ws)} works · {len(seen)} orgs", flush=True)
    time.sleep(0.5)

final = {}
for nm, o in orgs.items():
    if len(o["topics"]) < 2 or len(o["concepts"]) < 4:
        continue
    top = dict(sorted(o["concepts"].items(), key=lambda x: -x[1])[:25])   # keep top-25 fine concepts
    final[nm] = {"type": o["type"], "country": o["country"], "id": o["id"],
                 "topics": sorted(o["topics"]), "concepts": top, "evidence": o["evidence"]}
json.dump(final, open("lifesci_orgs_v2.json", "w"), ensure_ascii=False)
from collections import Counter
print(f"\nDONE: {len(final)} orgs with fine concepts + evidence -> lifesci_orgs_v2.json")
print("by type:", dict(Counter(o["type"] for o in final.values())))
ex = next((nm for nm, o in final.items() if o["type"] == "company"), None)
if ex: print("e.g.", ex, "concepts:", list(final[ex]["concepts"])[:6])
