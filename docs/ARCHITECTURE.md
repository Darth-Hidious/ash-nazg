# Ash Nazg — What We're Building (canonical architecture)

Last updated 2026-06-25. **Supersedes the 2026-06-24 version**, which framed the moat as γ / Dynamic-Hawkes
*news-trend prediction* (predicting Trump/New York as "most active") — that was the DRIFT the user rejected:
predicting what trends in the news ≠ the goal. γ survives, but reframed (below): it's the cascade's propagation/
anticipation *coefficient*, calibrated from outcomes — NOT a news-popularity predictor.

## In one line
Encode the German economy into ONE graph + latent space (the moat = coverage), then run task-specific DECODERS
on top. The asset is the engine; the bank lead-gen is the first decoder, the risk-cascade the second.

## Infrastructure — what runs where
- **FalkorDB (:6380)** — the ONE graph + the latent vectors. The substrate everything reads/writes.
- **Model sidecars** — Qwen-Embedding (:8082) makes vectors; Gemma-12B (:8081) is the LLM (gene-generation,
  cluster labeling, news→shock extraction, entity resolution). Local, open models.
- **ash-nazg Rust server (:8090)** — ingestion + API + the always-on pipeline; kept alive with the daemons by a
  launchd supervisor (8 components, self-healing ~30s).
- **Our always-on engine + dev** → a Hetzner box (~64 GB RAM, CPU serving); rent a GPU on-demand for batch
  embedding (~€50/mo + the odd ~$20 GPU burst). **Bank production runs on the BANK'S premises** (local, open
  models, nothing leaves = the privacy moat). This server is OURS, not the bank's.

## The stack (bottom → top), with honest status

**1. SOURCES → ingestion (the moat = coverage).** tenant-labeled (base vs bank, never blended); structural
   provenance (:Source + [:WAS_DERIVED_FROM]).
   - OffeneRegister dump → :Company 5.3M + :Officer 2M (interlocking) + :Address 949k (shared). [BUILT, robust/idempotent/re-runnable]
   - GLEIF → :Firm (LEI'd firms + ownership). [BUILT]
   - OSM/Overpass → :LocalBiz (the SME long tail; sector + location). [BUILT Darmstadt; national = next]
   - News (GDELT) → shock SOURCE + relationship discovery (X supplies Y) + cascade-validation stream. [pipeline exists]
   - Polymarket → calibrated P(macro shock) priors, with uncertainty (upstream shock sources only). [DESIGNED, free API]
   - SpiderFoot + scrapers → continuous ENRICHMENT (products, customers, web footprint) = the FUEL that sharpens
     vectors & clusters. [DESIGNED]

**2. ENCODE → the latent fabric.** Per firm: n.embedding (name+sector = "looks-like") + n.behavior (structural
   crowd = "acts-like"), via Qwen. The latent space IS the fabric — closeness = relationship with no explicit edge.
   [BUILT for GLEIF+OSM; national region-first = next]

**3. EMERGENT STRUCTURE (not imposed).** Louvain community detection on the latent k-NN → emergent communities
   (firms clump by what they ARE, across sector codes). Sector tag = cheap prior; community = the posterior.
   SMALL firms cluster here (the long-tail mechanism); BIG firms also show explicit edges (officers/ownership).
   [BUILT on OSM: 143 communities; national = next]

**4. CAUSAL GENES → the generative layer.** The LLM generates causal genes: names the "plane" a cluster connects
   on + proposes shock edges (commodity→cluster, sign/lag/magnitude). Evolver/Mutator over causal structure.
   Calibrated by data: γ = propagation/anticipation strength, α = edge weight. LLM = generator, data = selector.
   [v0 BUILT (priors); γ/α calibration GATED on outcomes]

**5. DECODERS → task heads on the substrate.**
   - **Lead-gen (reverse-snowball):** small firms by latent/community clustering; big firms by explicit edges
     (officers/ownership); three-proximity fused (close-to / acts-like / looks-like) + sector scope + same-community.
     Output: ranked leads + "why" + provenance. [BUILT + benchmarked: beats latent baseline on ownership cohorts]
   - **Cascade / risk-exposure:** signed + delayed + saturating diffusion. Shock (news/commodity × Polymarket P)
     enters at news-hit nodes → PERSONALIZED propagation (restart = the shock, not static centrality) → exposed
     firms with sign/lag/magnitude + propagation-path "why", probabilistic with error bars. TWO CLOCKS: fast =
     state simulation (live, no JAX); slow = params (pipeline re-estimate OR JAX gradient). [v0 BUILT: genes + latent landing]

**6. LEARNING → self-improvement.** JAX differentiable engine + learned optimizer calibrates γ/α/leg-weights from
   the BANK'S conversion outcomes (which leads converted; which exposed firms actually moved). The "improves on its
   own" loop. LLM/heuristic priors until the data flows. [GATED on bank outcome data]

## The flow (what goes where, one line)
sources → FalkorDB (tenant + provenance) → embed → latent fabric → Louvain communities → LLM causal genes →
[shock × Polymarket P] cascade → exposed firms;  [bank's good clients] → lead-gen → leads + why;
[bank outcomes] → JAX calibrates γ/α/weights → loop.

## Code map (this session's build, on disk in ~/Downloads/ash-nazg)
- Ingestion: register_ingest.py (5.3M register), gleif_ingest/ownership/address/sector.py, local_ingest.py (OSM),
  register_sector.py; bin/gdelt_news.rs + gdelt_backfill.rs (news firehose). Provenance in src/main.rs.
- Encode: gleif_embed.py, local_embed.py, gleif_behavior.py; bin/embed_entities.rs, behavior_fingerprint.rs.
- Emergent: louvain_cluster.py (communities → n.community); emergent_cluster.py (the format demo).
- Genes/cascade: gene_label.py (LLM planes+genes), cascade_v0.py (shock → chain → latent landing); dhp.py (γ, to be
  reframed as the cascade coefficient, NOT news-trend prediction).
- Decoders: leadgen3.py (three-proximity, region scale), national_leadgen.py (structural, 5.3M), eval.py (benchmark).
- Docs: CASCADE_DESIGN.md, POSITIONING.md, PLAN.md, OVERNIGHT_PROGRESS.md.

## Always-on supervisor (launchd, ~30s self-heal) — still valid
FalkorDB :6380 · Qwen embed :8082 · ash-nazg server :8090 · GDELT news firehose · embed daemon · fingerprint
daemon · Gemma :8081 · resolve daemon (LLM canonical entity resolution).

## Honest status snapshot
- BUILT: substrate (5.3M register + GLEIF + OSM), provenance, robust pipelines, embeddings (GLEIF/OSM), emergent
  communities (OSM), lead-gen (three-proximity, benchmarked), v0 cascade + causal-gene generator, entity resolution.
- NEXT (no new external data): national embeddings region-first, national Louvain, wire Polymarket, real German IO
  table, SpiderFoot/scraper enrichment (the fuel).
- GATED on the bank's data: JAX-learned γ/α/weights, the self-improving loop.

## Discipline (runs through all of it)
Outputs are probabilistic with VISIBLE uncertainty (no false precision); every claim is sourced; LLM genes are
PRIORS not facts until data validates; new properties (α,β,γ,…) are cheap to add but must EARN their place by
predicting. NO news-popularity forecasting (the rejected drift). See CASCADE_DESIGN.md, POSITIONING.md.
