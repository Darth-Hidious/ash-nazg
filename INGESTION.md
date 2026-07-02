# Ash Nazg — Differentiated Ingestion (the edge)

*Synthesized from a 4-way paper sweep, 2026-06-22. The thesis: different data types need different ingestion pipelines; generic RAG fails here. The edge is doing each lane PROPERLY — grounded, structured-first, provenance-stamped, bitemporal — which generic pipelines skip. All lanes feed ONE spine: FalkorDB (graph+vectors), shared entity resolution, PROV-O provenance, a model router, and a hard grounding gate.*

**This is grounded in working systems, not theory:** ODKE+ (9M pages, 19M facts, 98.8% precision, batch+stream); Graphiti/Zep (bitemporal KG on FalkorDB); FinReflectKG (all S&P 100 10-Ks); AuditFlow (symbolic verification — removing it drops accuracy 82%→18%).

## Cross-cutting patterns — apply to EVERY lane (the real moat)
1. **Grounding gate (AEVS):** every triple/edge must restore to a verified source span or it's dropped → hallucination near zero. Non-negotiable.
2. **LLM proposes, code verifies — never LLM arithmetic** (AuditFlow): deterministic/symbolic checks own numbers, taxonomy, validation.
3. **Structured-first:** never LLM-extract what's already machine-readable (XBRL, registries). Parse it; reserve the LLM for narrative.
4. **Entity resolution spine:** GLEIF/LEI authoritative anchor (Tier 0) → embedding+cross-encoder (Tier 1) → LLM adjudicator only in the uncertainty band (Tier 2). Correlation clustering (NOT transitive closure). Explicit, auditable MERGE/MODIFY/SPLIT actions. Corporate identity is hierarchical & time-varying — parent/subsidiary/shell are *distinct* nodes, not dupes.
5. **Bitemporal, invalidate-don't-delete (Graphiti):** every fact carries valid-time (world) + transaction-time (when learned). Contradictions close validity intervals; nothing overwritten. Answers "true as of date X."
6. **Atomic decomposition (ATOM):** split docs into minimal self-contained facts before extraction → +exhaustivity, +run-to-run stability.
7. **Provenance (PROV-O) on everything:** source, activity, agent/model+version, time, derived-from, confidence, validation status.
8. **Batch vs stream split:** hot path (ingest, dedup, ER, edge invalidation) streams for freshness; expensive work (causal discovery / PCMCI, community + embedding recompute) batched on as-of-date graph slices.
9. **Consensus = confidence:** N runs / multi-model agreement → confidence; disagreement → low-conf → drop or queue.

---

## Lane 1 — News / unstructured text → causal event graph
**Papers:** Constructing Causal KGs from News (arXiv 2305.09359); GraphRAG-Causal (2506.11600); ATOM dynamic temporal KG (EACL-Findings 2026); AEVS anchored grounding (MDPI 2026); Neon entity-interaction (2411.12449); EventRAG (ACL 2025); Causal News Corpus / CASE-2022 (2209.03891); "Can LLMs Infer Causality from Text?" (2505.18931 — best ~0.48 F1, the precision warning).
**Pipeline:** ingest+timestamp → atomic decomposition → event/entity detection + disambiguation-first → LLM proposes causal candidates → **grounding/verification gate** → cross-doc coref / canonicalization → dual-time write (GraphRAG-Causal FalkorDB layout) → DIAL-KG governance loop (soft-deprecate stale).
**Different:** event-centric (nodes are events, edges are event→event), temporality first-class, **cross-document coreference is THE hard problem**, causality mostly *implied* and often disputed.
**Gotchas:** LLM causal hallucination (the dominant risk), correlation≠causation, coref errors compound, extraction instability, staleness/retractions.

## Lane 2 — Financial & regulatory documents
**Papers:** FinReflectKG (2508.17906); FinTagging (2505.20650); AuditFlow (2606.03031); REFinD (2305.18322), E-NER (2212.09306); Docling (2408.09869); Structure-First-Reason-Next (2601.07754); FAITH hallucination eval (2508.05201); OpenOwnership BODS v0.4 + GLEIF LEI.
**Pipeline — TWO tracks:** (a) **structured track** — XBRL/iXBRL → typed `FinancialFact` nodes (concept qname, value, unit, period, CIK), NO LLM; (b) **narrative track** — Docling layout/table parse → Item-aware + table-atomic chunks → schema-guided LLM triples + span provenance + embeddings. Bridge via XBRL qnames (number↔explanation). Deterministic numeric & taxonomy verification. LEI/CIK entity resolution. Bitemporal ownership.
**Different:** partly already structured (parse, don't LLM); numeric precision load-bearing (units/scale/sign/period); tables carry the payload; legal-entity identity is the hard problem; audit/provenance mandatory.
**Gotchas:** LLM-as-calculator; fine-grained GAAP concept linking fails; scale/sign/unit errors; table fragmentation; entity over-merge; restatement drift.

## Lane 3 — Entity resolution (shared spine, called out)
**Papers:** Ditto (2004.00584); Pre-trained Embeddings for ER (PVLDB'16 / VLDBJ'25); SC-Block (ESWC 2024); TriBERTa (2411.10629); ComEM match/compare/select (2405.16884); LLMs-for-ER (2401.03426); Incremental Record Linkage (PVLDB'7) / FAMER; Splink (Fellegi–Sunter, auditable).
**Pipeline:** normalize (legal-suffix strip, transliteration) → dual-channel blocking (hard IDs + ANN embeddings) → cross-encoder pair scoring → **LLM only in the uncertainty band** → correlation clustering (+ cannot-link from conflicting LEIs) → explicit auditable MERGE/MODIFY/SPLIT against canonical nodes.
**Different:** corporate identity is hierarchical & time-varying; needs *external structure* (GLEIF parent/child), not just name similarity; multilingual suffixes, M&A renames, intentional obfuscation.
**Gotchas:** over-merge via transitivity (one false edge collapses a giant component), subsidiary collapse, arrival-order/threshold drift, LLM position-bias/inconsistency.
**Build:** 3-tier resolver on a GLEIF spine; append-only `IdentifierClaim` evidence (replayable, reversible); version-pin models so centrality/causal math sits on a stable graph.

## Lane 4 — Streaming / temporal + numeric time-series
**Papers:** Zep/Graphiti (2501.13956 — bitemporal on FalkorDB, the reference design); ODKE+ (2509.04696) / Saga (2312.09424); TG-RAG (2510.13590); OAKS freshness benchmark (2603.07392); CausalStock + GS-Fuse Granger-gated event↔price fusion (2605.28520); PCMCI+/Tigramite (2306.08946); news→series→causal (PMC9374167).
**Pipeline — two lanes → one bitemporal graph:** *text lane* — immutable Episodic node (t_ref) → extract → entity resolution → temporal resolution (valid_from/valid_to) → contradiction check → write edge with 4 stamps (valid + transaction time); superseding facts close the old edge (**invalidate, never delete**). *Numeric lane* — series points as observation nodes keyed to the SAME canonical entity IDs, native timestamps; an alignment/resampling layer maps event valid-times onto the series clock so events become exogenous variables for Granger/PCMCI. Stream the hot path; batch causal discovery + recompute.
**Different:** bitemporality, invalidation-over-overwrite, incremental ER (stable IDs across time), numeric anchored to entities on a shared clock.
**Gotchas:** late/out-of-order arrival (separate valid vs transaction time to fix history without breaking audit), dedup/entity drift, concurrency on edge invalidation, **causal leakage from misaligned timestamps** (enforce cause-precedes-effect + bootstrap-confidence the causal graph), recompute cost.

---

## Model layer — a pluggable ROUTER (model-agnostic)
Not one model — route per task, models swap freely behind one interface:
- **Bulk extraction (the firehose):** fast local non-reasoning — **Gemma 4 12B** (~71 tok/s read, ~31 tok/s out, on-box, `:8080`).
- **Hard reasoning / causal hypotheses / prediction:** **Nemotron-3-Ultra** (1M ctx) or **Claude** (frontier).
- **Code generation** (the signal-discovery / weaver loop writes code): **GLM 5.2** (coding-specialized, near-frontier) — `glm` MCP already connected.
- **Embed / rerank / vision:** the `nvidia-build` MCP.
- **Consensus across 2–3 models = confidence** (per the cross-cutting pattern).
