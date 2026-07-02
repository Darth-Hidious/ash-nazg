#!/usr/bin/env python3
"""Deep technical + mathematical overview -> PDF (fpdf2). Body=Helvetica, equations=Courier, ASCII-clean."""
from fpdf import FPDF

D = [
 ("title", "Ash Nazg - Technical & Mathematical Deep Dive"),
 ("sub", "How it works under the hood: the idea, the math, the data model  -  2026-06-25"),

 ("h", "0. The idea (thesis)"),
 ("p", "Encode as much of the world as possible - heterogeneous, messy sources - into ONE shared predictive "
       "latent space and ONE graph (a JEPA-like injection/encoder). THEN design task-specific decoders on top. "
       "'First it gets encoded, then you build your own decoders.' The prediction we care about is "
       "closeness/structure-driven causality - how a shock or a property propagates through who-is-near-whom - "
       "NOT forecasting what trends in the news next (explicitly rejected)."),
 ("p", "Intellectual grounding (reverse snowball). Mastrobuoni & Patacchini, 'The Value of Connections' (2015): "
       "in a covert network, a node's CLOSENESS to others strongly predicts its economic standing (~ +1 SD "
       "closeness -> +1/4 to +3/4 SD status), recovered by snowball sampling on a small-world graph (~3.7 hops). "
       "We invert it: seed KNOWN-GOOD nodes (a bank's best clients) and recover the hidden, structurally-similar "
       "high-value nodes. That is the lead-gen decoder. The same fabric, run forward from a shock, is the "
       "risk/exposure decoder."),
 ("p", "The moat is therefore COVERAGE (map the whole economy) + EMERGENT structure (let the groupings fall out "
       "of the data) + CAUSAL propagation (run shocks forward) + LOCAL/auditable. The engine is the asset; the "
       "bank lead-gen is the first decoder on it."),

 ("h", "1. Data model & ontology (and the extensible schema)"),
 ("p", "A property graph in FalkorDB. Entities: Firm, Company, Officer, Address, Sector, Community (emergent), "
       "MacroEvent, Source. Links: OWNS, HAS_OFFICER, AT_ADDRESS, IN_SECTOR, IN_COMMUNITY, PROPAGATES_TO, and "
       "WAS_DERIVED_FROM (provenance). Decoders/actions: lead, exposure."),
 ("p", "Because it is a property graph, properties attach to BOTH nodes AND relationships with no schema "
       "migration - this is where the extensible, calibratable coefficients live. On an edge:"),
 ("eq", "(:Firm)-[:PROPAGATES_TO {gamma, alpha, sign, lag, confidence}]->(:Firm)"),
 ("p", "gamma = propagation/anticipation strength, alpha = edge weight, sign = +/- (a cost-up shock helps a "
       "producer, hurts a consumer), lag = delay, confidence = trust. New properties (beta, ...) bolt on "
       "anytime. Discipline: a property must EARN its place by predicting an outcome, or it is dropped - cheap "
       "to add, expensive to validate. Provenance is structural (PROV-O): every fact is "
       "(x)-[:WAS_DERIVED_FROM]->(:Source), so every output is traceable."),

 ("h", "2. Encoding - the latent fabric"),
 ("p", "Each firm gets two vectors in R^d (d = 2560) from a local embedding model: v_name (name/sector = "
       "'looks-like') and v_beh (its structural crowd of owners/subsidiaries/address-mates = 'acts-like'). "
       "Proximity is cosine similarity:"),
 ("eq", "sim(i,j) = <v_i, v_j> / (||v_i|| * ||v_j||)"),
 ("p", "The latent space IS the fabric: nearness implies relationship even with NO explicit edge. An HNSW index "
       "gives approximate k-nearest-neighbours in ~O(log N), so 'firms like firm i' is a sublinear lookup over "
       "millions of nodes - the mechanism that reaches the long tail of small firms (which share no directors)."),

 ("h", "3. Emergent structure - communities"),
 ("p", "Build a k-NN similarity graph from the embeddings, then maximise modularity (Louvain) to find "
       "communities that are denser inside than out - groupings that EMERGE from the data, cutting across "
       "official sector codes:"),
 ("eq", "Q = (1/2m) * sum_ij [ A_ij - (k_i k_j)/(2m) ] * delta(c_i, c_j)"),
 ("p", "A = adjacency (similarity-weighted), k_i = degree, m = total edge weight, c_i = community of i, delta = "
       "1 iff same community. Naive thresholded connected-components collapse into one giant blob; modularity "
       "splits the dense core into real communities. Implemented: 143 communities on the local-business set."),

 ("h", "4. Lead-gen decoder - three-proximity reverse-snowball"),
 ("p", "Given seed firms (good clients), rank candidates by a fusion of three DISTINCT proximities, NOT k-NN "
       "alone:"),
 ("p", "(a) close-to: Random-Walk-with-Restart / Personalized PageRank over the structural graph (shared "
       "address + ownership), solved by sparse power iteration:"),
 ("eq", "r = (1 - a) * s  +  a * P * r        (iterate to fixpoint; P = col-normalized adjacency, s = seeds, a ~ 0.85)"),
 ("p", "(b) acts-like: cosine similarity of the behavioral-fingerprint vectors v_beh (same structural role)."),
 ("p", "(c) looks-like: cosine similarity of the name/sector vectors v_name."),
 ("p", "Fuse, with each leg min-max normalised and COVERAGE-ADAPTIVE weights (down-weight a leg that does not "
       "apply to the seed set - e.g. small firms have no ownership):"),
 ("eq", "score(c) = w_a*RWR_n(c) + w_b*beh_n(c) + w_c*lat_n(c),   w_leg ~ fraction of seeds the leg applies to"),
 ("p", "Hub-reweighting drops over-connected hubs (common-name directors, mass-registration addresses). "
       "Benchmarked, leakage-free held-out test across 29 real German corporate-group cohorts: three-proximity "
       "beats a name-similarity baseline, mean recall@100 0.72 -> 0.84 and recall@50 0.62 -> 0.83; on "
       "structure-poor (pure-sector) cohorts it matches the baseline (graceful, never worse)."),

 ("h", "5. Causal genes & the cascade (risk/exposure decoder)"),
 ("p", "A causal gene is a small, inspectable, MUTABLE unit of causal structure: an edge-rule (shock to "
       "commodity C hits cluster X on plane P, signed, lagged, strength alpha) or a clustering lens. A local LLM "
       "GENERATES candidate genes from priors + news (it names the plane two clusters share and proposes the "
       "shock); data CALIBRATES them. LLM = generator, data = selector. A gene is a flagged PRIOR until an "
       "outcome confirms it."),
 ("p", "Propagation is a signed, time-delayed, saturating diffusion on the graph. Discrete-time state:"),
 ("eq", "x_i(t+1) = d * x_i(t)  +  clip( sum_j w_ij * x_j(t - tau_ij) )  +  s_i(t)"),
 ("p", "w_ij = signed transfer (gamma), tau_ij = per-edge lag, clip = saturation (bounded response), d = decay; "
       "buffers (inventory) are leaky integrators with a threshold - they absorb a shock, then release it, "
       "giving both the delay and the tipping point. The linear v0 is exactly Leontief input-output "
       "propagation - total exposure to a shock vector s is the Leontief inverse / Neumann series:"),
 ("eq", "exposure = (I - A)^{-1} s  =  sum_{k>=0} A^k s        (A = inter-sector technical coefficients)"),
 ("p", "Stability is guaranteed when the spectral radius (branching ratio) rho(A) < 1 - the rigorous answer to "
       "'does it blow up'. This is the Dynamic-Hawkes lineage: gamma is the anticipation strength of the latent-"
       "modulated kernel. The output is PROBABILISTIC: a shock event e has a market-priced probability P(e) "
       "(prediction markets, where they exist), so expected exposure is"),
 ("eq", "E[ impact_i ]  =  sum_e  P(e) * effect(e -> i | genes)"),
 ("p", "P(e) is calibrated and uncertainty-quantified for upstream macro shocks; the gene effect is a prior. We "
       "propagate AND display the uncertainty (wide bands) rather than emit false precision."),
 ("p", "TWO CLOCKS. Fast clock: simulate x(t) on current parameters - cheap, live, sparse, no learning. Slow "
       "clock: learn the parameters theta = {w_ij, gamma, alpha, kernels} from a client's OUTCOME data by "
       "gradient descent on a differentiable implementation (JAX autodiff):"),
 ("eq", "theta* = argmin_theta  sum_t  L( f_theta(shock_t), observed_outcome_t )"),
 ("p", "Until that outcome stream exists, theta are transparent priors (from the LLM + the input-output table). "
       "The learning loop is gated on the data, by design."),

 ("h", "6. What is implemented vs designed (honest)"),
 ("b", "IMPLEMENTED & verified on real German data: the substrate (5,305,330 companies, 1,996,310 officers, "
       "949,108 addresses + GLEIF firms + local businesses); embeddings + cosine k-NN; Louvain communities; the "
       "three-proximity lead-gen with coverage-adaptive fusion + the 29-cohort benchmark; national structural "
       "lead-gen; SME emergent-cluster lead-gen; v0 cascade (LLM-prior genes + latent landing + market P x "
       "effect); structural provenance; the macro-prior layer (29 prediction-market events)."),
 ("b", "DESIGNED / next: the full dynamic cascade (explicit buffers/lags/saturation) with a real input-output "
       "matrix replacing the LLM-prior magnitudes; national-scale embeddings + clustering; supply-chain/product "
       "enrichment; the JAX-learned calibration of theta (gated on client outcome data)."),

 ("h", "7. How we differ (Palantir / Databricks / credit bureaus)"),
 ("b", "Credit bureaus (Schufa, Creditreform): static records + scores. We provide a connected, emergent, "
       "causal graph."),
 ("b", "Databricks: a generic lakehouse/ML platform - no domain ontology, no pre-mapped world, no causal layer. "
       "We can run on it; not a competitor."),
 ("b", "Palantir: an ontology platform you bring your data to and HAND-MODEL; it queries the present. We (1) "
       "arrive with the world already mapped (a bank spends months/EUR building that ontology; we hand it over), "
       "(2) our ontology is EMERGENT - communities + LLM-generated genes, including links nobody declared - not "
       "hand-built, (3) propagate shocks FORWARD (anticipation, not a query), (4) run local + open + auditable + "
       "~EUR 50/mo vs enterprise + cloud + consulting."),
 ("b", "Honest: Palantir's operational/governance maturity and enterprise scale are far ahead. We are a focused "
       "intelligence ENGINE - we win on coverage, emergent + causal structure, on-premises privacy, and cost; "
       "not on platform breadth."),

 ("h", "8. Deployment, packaging, privacy"),
 ("p", "Runs entirely on-premises on open models - no data leaves the client (decisive under GDPR / banking "
       "secrecy). Single staged entry point (pipeline.sh: ingest / encode / structure / genes / leadgen / "
       "cascade / eval). Next packaging step is a docker-compose (FalkorDB + model sidecars + the pipeline) for "
       "a single RAM-heavy server (~EUR 50/mo); client production runs on the client's own infrastructure."),

 ("h", "9. Honest limitations"),
 ("b", "LLM-generated causal relationships are inspectable PRIORS, not verified causality, until calibrated."),
 ("b", "Register sector tags are name-inferred (a transparent proxy); officer-name links need entity resolution "
       "before being trusted (common names over-link)."),
 ("b", "Cascade magnitudes are priors until calibrated; all outputs are probabilistic with visible uncertainty "
       "- no false precision (a standing rule)."),
]

pdf = FPDF()
pdf.set_auto_page_break(auto=True, margin=15)
pdf.set_margins(17, 15, 17)
pdf.add_page()
for kind, text in D:
    if kind == "title":
        pdf.set_font("Helvetica", "B", 17); pdf.multi_cell(0, 8.5, text); pdf.ln(1)
    elif kind == "sub":
        pdf.set_font("Helvetica", "I", 10); pdf.set_text_color(90, 90, 90)
        pdf.multi_cell(0, 5.5, text); pdf.set_text_color(0, 0, 0); pdf.ln(2)
    elif kind == "h":
        pdf.ln(1.5); pdf.set_font("Helvetica", "B", 12.5); pdf.multi_cell(0, 6.5, text); pdf.ln(0.8)
    elif kind == "p":
        pdf.set_font("Helvetica", "", 10); pdf.multi_cell(0, 5.1, text); pdf.ln(1.6)
    elif kind == "b":
        pdf.set_font("Helvetica", "", 10); pdf.multi_cell(0, 5.1, "-  " + text); pdf.ln(1.2)
    elif kind == "eq":
        pdf.set_font("Courier", "", 9); pdf.set_fill_color(244, 244, 244)
        pdf.multi_cell(0, 5.0, "    " + text, fill=True); pdf.ln(1.8)
out = "docs/Ash_Nazg_Technical_DeepDive.pdf"
pdf.output(out)
print("wrote", out)
