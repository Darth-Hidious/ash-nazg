#!/usr/bin/env python3
"""
Bioproteomics ONTOLOGY mapping — structure the org-fingerprint concepts into a curated domain hierarchy
(subfield -> concept -> organisations). Robust (no flaky API): each distinctive concept is placed into a
bioproteomics subfield by domain keywords; org counts come from the data. This is the ontology spine the
dashboard maps organisations onto. Output: ontology.json + concept->subfield map.
"""
import json, math
from collections import Counter, defaultdict
orgs = json.load(open("lifesci_orgs_v2.json")); N = len(orgs)
df = Counter()
for o in orgs.values():
    for c in o["concepts"]: df[c] += 1

SUBFIELDS = [
  ("Hematology & Coagulation", ["coagul","thrombin","fibrin","hemosta","haemosta","platelet"," factor","anticoagul","feiba","willebrand","heparin","clott","prothrombin","d-dimer"]),
  ("Immunology & Antibodies", ["immunoassay","antibod","antigen","elisa","monoclonal","epitope","immunoglob","serolog","streptavid","biotin","autoimmun","complement"]),
  ("Cardiology biomarkers", ["troponin","natriuretic","cardiac","myocard"," bnp","creatine kinase","atherosc"]),
  ("Infectious disease & Virology", ["viral","virus","infect","sars","covid","coronavir","hiv","tubercul","pathogen","hepatitis","malaria","sepsis","microbio","bacter"]),
  ("Proteomics & Multiplex", ["proteom","mass spectro","multiplex","proximity ligation","peptide","protein quantif","aptamer","label-free"]),
  ("Clinical chemistry & Enzymes", ["enzyme","substrate","chromatograph","peroxidase","glucose","metabolit","spectrophot","assay sensitivity","linear range","detection limit","horseradish","analyte","fluoresc"]),
  ("Oncology & Molecular markers", ["cancer","tumor","tumour","kras","microrna","mutation","oncolog","carcinoma","circulating tumor"]),
  ("Neurodiagnostics", ["neuro","amyloid","neurodegener","putamen","alzheimer","parkinson","tau "]),
  ("Point-of-care & Devices", ["point-of-care","point of care","saliva","wearable","lateral flow","rapid test","microfluid","biosensor","optoma"]),
  ("Reference materials & Quality", ["reference material","calibrat","control material","standardi","certified","traceab","quality control","gold standard","reproducib"]),
]
def subfield(c):
    cl = " " + c.lower() + " "
    for name, kws in SUBFIELDS:
        if any(k in cl for k in kws): return name
    return None

# distinctive, decently-covered concepts (specific but not ultra-rare)
cand = [c for c,d in df.items() if 4 <= d <= 0.4*N]
onto = defaultdict(list); cmap = {}
for c in cand:
    f = subfield(c)
    if not f: continue
    onto[f].append({"concept": c, "orgs": df[c]}); cmap[c] = f
tree = sorted([{"field":f, "n_orgs":sum(x["orgs"] for x in cs),
                "concepts":sorted(cs,key=lambda x:-x["orgs"])[:14]} for f,cs in onto.items()],
              key=lambda x:-x["n_orgs"])
json.dump({"tree":tree, "concept_subfield":cmap}, open("ontology.json","w"), ensure_ascii=False)
print(f"DONE: {len(tree)} bioproteomics subfields, {len(cmap)} concepts placed -> ontology.json")
for b in tree:
    print(f"  {b['field']:<30} {b['n_orgs']:>4} orgs · {', '.join(x['concept'] for x in b['concepts'][:4])}")
