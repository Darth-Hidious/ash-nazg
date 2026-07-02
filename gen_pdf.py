#!/usr/bin/env python3
"""Render the honest technical overview to PDF (fpdf2, pure-python, low-memory). ASCII-safe text."""
from fpdf import FPDF

DOC = [
 ("title", "Ash Nazg - Technical Overview"),
 ("sub",   "How it works under the hood  -  prepared 2026-06-25"),

 ("h", "1. Summary"),
 ("p", "A fully-local, open-model intelligence engine. It maps the German economy into one graph plus a "
       "shared latent (vector) space, and runs task-specific decoders on top - first lead generation, then "
       "risk/exposure. The asset is the engine itself; everything runs on-premises on open models, and every "
       "output is traceable to its source."),

 ("h", "2. Architecture - how it works"),
 ("p", "Substrate (ingestion). The complete German company register is ingested from open data: 5,305,330 "
       "companies, 1,996,310 directors/officers, and 949,108 registered addresses, plus GLEIF-listed firms with "
       "their ownership links, and local businesses from OpenStreetMap. Every record is tenant-labeled (kept "
       "separate per data source) and carries structural provenance - a first-class Source node and a "
       "WAS_DERIVED_FROM link - so any output can be traced back to where it came from."),
 ("p", "Encoding (the latent fabric). Each firm gets two vector embeddings from a local model: a name/sector "
       "vector (what the firm looks like) and a behavioral vector (its structural crowd - owners, subsidiaries, "
       "address-mates). Closeness in this space means relationship, even where no explicit edge exists. This is "
       "what lets the system find similar firms across the long tail of small businesses."),
 ("p", "Emergent structure. Modularity community detection (Louvain) over the latent similarity graph groups "
       "firms by how they actually cluster - e.g. automotive services, food retail, funeral services - cutting "
       "across official sector codes. The clusters are discovered from the data, not hand-assigned."),
 ("p", "Causal genes. A local language model names the economic 'plane' each cluster sits on and proposes "
       "candidate shock relationships (for example, a tantalum price rise raises costs for capacitor and "
       "electronics firms). These are explicit, inspectable hypotheses (priors) - later calibrated against real "
       "outcomes, not asserted as fact."),
 ("p", "Decoders (the products). (a) Lead generation: seed a bank's best clients and rank similar firms by a "
       "combination of structural proximity (shared directors, ownership, address), behavioral similarity, "
       "business-profile similarity, and emergent-cluster membership - each lead with a plain-language reason "
       "and a source. (b) Risk/exposure cascade: a news or commodity shock (its probability priced by "
       "prediction markets where available) propagates through the dependency structure with sign, lag and "
       "magnitude, surfacing which firms are exposed, with the propagation path as the explanation."),
 ("p", "Learning. The propagation coefficients (gamma = strength, alpha = edge weight) are designed to be "
       "learned from a client's own outcome data; until that data exists they are transparent priors."),

 ("h", "3. What works today (verified on real German data)"),
 ("b", "The complete national company substrate is ingested (5.3M companies, 2.0M officers, 949k addresses) "
       "via a robust, re-runnable pipeline."),
 ("b", "The latent fabric and emergent communities work: hair salons, bakeries, funeral directors and similar "
       "groups self-cluster with no labels (143 communities on the local-business set)."),
 ("b", "Lead generation is benchmarked. In a leakage-free held-out test across 29 real German corporate-group "
       "cohorts, the three-proximity method recovers more hidden group members than a name-similarity baseline: "
       "mean recall@100 rises from 0.72 to 0.84, and recall@50 from 0.62 to 0.83. On firms with little "
       "structure (pure-sector cohorts) it matches the baseline."),
 ("b", "National structural lead-gen surfaces non-obvious links across the 5.3M-firm register (e.g. two firms "
       "connected by a shared director)."),
 ("b", "SME lead-gen via emergent cluster works (seed a hair salon, get other salons in the same emergent "
       "cluster)."),
 ("b", "A v0 probabilistic cascade works end-to-end: a real prediction-market event (e.g. a Taiwan-conflict "
       "market priced at 51%) produces a signed propagation chain (semiconductors and electronics down, oil "
       "up), an expected impact equal to probability times effect, and a set of exposed firms."),
 ("b", "Everything is auditable to source and runs locally on open models."),

 ("h", "4. What is designed / next (honest)"),
 ("b", "National-scale embeddings and emergent clustering (currently complete on the local-business set; "
       "region-first for the national set)."),
 ("b", "Real economic input-output coefficients, to replace the language-model prior magnitudes in the cascade."),
 ("b", "Supply-chain and product enrichment - the data that sharpens both the clustering and the cascade."),
 ("b", "Learned calibration of the propagation coefficients from a client's outcome data (the self-improving "
       "loop). This is deliberately gated on having that outcome data."),

 ("h", "5. How we differ (Palantir / Databricks / credit bureaus)"),
 ("b", "Credit bureaus (Schufa, Creditreform) sell static records and scores; we provide a connected, "
       "emergent, causal graph."),
 ("b", "Databricks is a generic data/ML platform with no domain ontology or causal layer."),
 ("b", "Palantir is an ontology platform you bring your data to and hand-model. We arrive with the German "
       "economy already mapped; the structure emerges from the data rather than being hand-built; and we "
       "propagate shocks forward rather than only querying the present."),
 ("b", "We are a focused intelligence engine, not an enterprise platform. We win on coverage, emergent and "
       "causal structure, on-premises privacy, and cost."),

 ("h", "6. Deployment and privacy"),
 ("p", "The system runs entirely on-premises on open models - no data leaves the client's environment, which "
       "is decisive for a bank under GDPR and banking-secrecy rules. It needs only modest hardware (a single "
       "RAM-heavy server); for a client engagement, production runs on the client's own infrastructure."),

 ("h", "7. Honest limitations"),
 ("b", "Language-model-generated causal relationships are inspectable priors, not verified causality, until "
       "calibrated on real outcomes."),
 ("b", "Sector tags on the bare register are name-inferred (a transparent proxy). Officer-name links require "
       "entity resolution before being treated as ground truth, because common names over-link."),
 ("b", "Cascade magnitudes are priors until calibrated. Outputs are presented probabilistically with their "
       "uncertainty visible - no false precision."),
]

pdf = FPDF()
pdf.set_auto_page_break(auto=True, margin=16)
pdf.set_margins(18, 16, 18)
pdf.add_page()
for kind, text in DOC:
    if kind == "title":
        pdf.set_font("Helvetica", "B", 18); pdf.multi_cell(0, 9, text); pdf.ln(1)
    elif kind == "sub":
        pdf.set_font("Helvetica", "I", 10.5); pdf.set_text_color(90, 90, 90)
        pdf.multi_cell(0, 6, text); pdf.set_text_color(0, 0, 0); pdf.ln(3)
    elif kind == "h":
        pdf.ln(2); pdf.set_font("Helvetica", "B", 13); pdf.multi_cell(0, 7, text); pdf.ln(1)
    elif kind == "p":
        pdf.set_font("Helvetica", "", 10.5); pdf.multi_cell(0, 5.4, text); pdf.ln(2)
    elif kind == "b":
        pdf.set_font("Helvetica", "", 10.5)
        pdf.multi_cell(0, 5.4, "-  " + text); pdf.ln(1.2)
out = "docs/Ash_Nazg_Technical_Overview.pdf"
pdf.output(out)
print("wrote", out)
