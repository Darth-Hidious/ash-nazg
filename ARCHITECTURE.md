# Ash Nazg — Architecture

*Plain-language design doc. No codenames; names are cosmetic and come last. This is what we are actually building and why each piece exists. Last updated 2026-06-22.*

---

## 0. What it is (north star)

**Ash Nazg is a causal intelligence engine.** It ingests the world's unstructured text (news first, then filings/trade/registries), turns it into a **state-aware knowledge graph + vector embeddings**, **discovers and validates causal structure**, and uses that to **predict what happens next** — exposing each customer's request as a thin *filter* on top of one general engine.

The single sentence: *organizations need to know how a stream of external events causally affects something specific they care about, in their own context — and there is no affordable, auditable engine that ingests events into a causal graph and answers "what does this mean for me, and what comes next."*

**Causality is the product.** Centrality, closeness, and the transition-matrix powers `T^k` are not the goal — they are the *machinery for measuring causal influence and propagation* on a causal graph. We never lose this thread.

**Product stance:** the customer signals what they want but doesn't know the full thing. We build the powerful general engine and expose the slice they asked for. The investment firm's "news → portfolio impact" is *one filter*; the engine is bigger.

---

## 1. The core loop (the "weaver")

A long-lived background process. The graph's own topology is the telemetry that drives it:

```
graph topology  ──►  "what to learn next, from where"  ──►  fetch (ingestion tool)
      ▲                                                            │
      │                                                            ▼
   re-shape  ◄── write (verified, w/ provenance) ◄── validate ◄── extract (LLM proposes)
```

- The **graph is the planner** (high-influence + low-coverage + structural gaps decide where to look).
- The **LLM is the hands and the hypothesis generator** (fetch routing, extraction, candidate causal edges).
- **Deterministic + statistical code is the judge** (verifies every fact and every causal claim).
- Every step emits **live telemetry** (SSE/WebSocket + `tracing` spans) so the graph can be watched growing.

---

## 2. Layer 1 — Ingestion (fetch)

**The hard, important part of the system.** Most of the engineering lives here; the analytics fall out of the graph for free.

- **News first** — chosen by "most data, most certifiable": GDELT (100+ languages, 15-min cadence, back to 1979), plus financial/regulatory news. Highest-volume, free, streaming, and the most general substrate for prediction.
- **Then pluggable mechanisms** — SEC EDGAR / Companies House / OpenCorporates (entities), bills of lading (supply chains), patents, earnings transcripts, sanctions feeds. **Each ingestion mechanism is a registered, LLM-callable tool — and the sellable unit.** Different customers = different mechanisms on the same core.
- **Two modes:** streaming (Kafka-style, for live news) + batch (bulk filings). Production reference systems run ~150–250K facts/day this way at <2 hr latency.
- **Registry**: each mechanism exposes a schema the weaver's LLM can call to expand a given entity.

---

## 3. Layer 2 — Extraction (the reliability contract)

LLMs are non-deterministic and hallucinate causality from priors (confirmed in the literature). So: **the LLM proposes; deterministic code grounds, filters, and verifies. We never trust a single call.**

1. **Constrain the shape** — grammar / JSON-schema-constrained decoding → always valid triples.
2. **Ground every fact to a verified source span** — the model returns the exact quote + offsets; code checks the span exists and contains the entities. **No quote → no fact.** Extraction is *extractive, not generative*. This kills hallucination.
3. **Split STATED vs INFERRED** — stated atoms (grounded) are high-confidence facts; any causal/derived link is a separate edge labeled `inferred`, lower confidence, its own provenance.
4. **Event canonicalization** — collapse "the cyberattack" / "the incident" / "the breach" into one event variable (required upstream module; without it the causal matrix is noise).
5. **Entity resolution** — "Siemens AG" vs "Siemens Healthineers" vs shell co. → one node (embedding + clustering → deterministic MERGE/MODIFY). Wrong here = all centrality math polluted. Non-optional.
6. **Consensus = confidence** — run extraction N times and/or across 2–3 models (incl. a Chinese model). Keep triples that agree; disagreement → low confidence → drop or queue. Non-determinism becomes the confidence estimator (self-consistency).
7. **Model tiering** (tested live via the nvidia-build MCP):
   - **Bulk news→triples:** a fast **non-reasoning** model with strict JSON. Runs millions of times; no chain-of-thought tax.
   - **Hard reasoning (prediction, multi-hop, hypotheses):** `nvidia/nemotron-3-ultra-550b-a55b` (Mamba-Transformer hybrid MoE, 1M ctx, top US open-weight). Called sparingly. Note: it will *not* suppress its CoT on the build.nvidia.com endpoint — wrong tool for the firehose, right tool for the apex.
   - Local: Gemma 4 12B (`:8080`, OpenAI-compatible) for cheap on-box work.

---

## 4. Layer 3 — Store (FalkorDB)

One engine for graph **and** vectors, no SQL server to babysit.

- **Why:** FalkorDB stores the graph as a **sparse adjacency matrix** and runs queries as **GraphBLAS matrix multiplications** → our centrality/propagation math is *native*. Plus an **HNSW vector index in the same engine** (cosine-similarity + traversal together). ~100× faster deep multi-hop than Neo4j; horizontally scalable. Runs as its own container on `:6380` (separate from the user's existing Redis on 6379).
- **Rejected:** Postgres (server to manage), Kùzu (archived/forked → LadybugDB in 2026), SQLite (doesn't scale to planet-volume), multi-store stacks (too much weight).
- **State-aware:** nodes carry entities *and* how their state changes over time (not static facts).
- **Schema (logical):** `Entity` (company/person/place/product), `Event` (canonicalized), edges = relations + **causal edges** (typed, directed, with strength/confidence), embeddings, provenance.
- License: SSPLv1 (source-available, self-hostable; flagged because we care about sovereignty).

---

## 5. Layer 4 — Provenance (PROV-O)

Every node/edge is auditable and reversible. (Full distilled reference kept in memory: `prov-o-reference.md`.)

- **3 classes:** `Entity` (article, fact, edge), `Activity` (extraction run, ingest job), `Agent` (news org, or `SoftwareAgent` = the model/pipeline).
- **5 MVP edges:** `WAS_GENERATED_BY`, `USED`, `WAS_ATTRIBUTED_TO`, `WAS_ASSOCIATED_WITH`, `WAS_DERIVED_FROM` + timestamps. Answers: which source, which model+version, when, derived from what.
- Each fact also carries **confidence** (from consensus) and **validation status**.
- **Load-bearing schema decision:** a property graph can't attach an edge to an edge. To give a fact like `(A)-[:SUPPLIES]->(B)` lineage, either reify the assertion as its own `Entity` node (full, queryable lineage) or stash provenance in FalkorDB edge properties (lighter, less queryable). Decide per edge type.
- Payoff: explainability ("why was this flagged?"), rollback of bad/hallucinated inputs, and breaking AI-reading-its-own-output feedback loops.

---

## 6. Layer 5 — Causal discovery & validation (the heart)

This is what makes causality *established*, not *trusted* — and it's the moat.

1. **Candidate causal edges** — the LLM proposes directed cause→effect links (grounded to spans). These are **hypotheses**, not facts (literature: LLMs "generate plausible causal links from prior knowledge rather than evidence").
2. **Validate on the data:**
   - **Time-series causality** (our core, since it's events→outcomes over time): **Granger causality**, **PCMCI**, **DYNOTEARS** (time-lagged dynamic graphs) — does A's history actually predict B beyond B's own past?
   - **Structure discovery:** **PC / FCI** (constraint-based), **NOTEARS** (continuous-optimization DAG). Hybrid PC-NOTEARS for direction + effect size.
   - **Directed event-event relation prediction** (CRIM-style) for news events specifically.
3. **Output:** tested causal edges with **direction + strength + confidence**, written back with provenance. Correlation-only or LLM-imagined links are demoted or dropped.

---

## 7. Layer 6 — Graph analytics (influence + "where to look")

All computed *on the validated causal graph*, and all native to FalkorDB's matrix engine.

- **Personalized PageRank / Random Walk with Restart** = the rigorous name for "reverse snowball." Seed the walk on a known-good set `s`; the stationary score `r = c·s + (1−c)·T·r` ranks every node by **causal-influence proximity** to the seeds. PPR *is* literally the influence score of the seed on each node. Used for lead-gen ("find structural twins of my best customers") and for steering the weaver.
- **Centrality** = causal-influence read-outs: **eigenvector** (influence/capital), **closeness + path-length** (how fast a shock causally propagates), **betweenness** (bottleneck / single point of failure).
- **Propagation:** `T^k` over causal edges = how a shock travels k causal hops.
- **CRITICAL caveat:** snowball/seed-based exploration **biases centrality toward hubs and the seed neighborhood.** A graph built by snowballing from our customers will over-surface the obvious near nodes. Must correct for sampling bias (the way the source mafia-network paper modeled it) — do not trust raw centrality from a seed-sampled graph.
- **Proximity ≠ similarity:** PPR finds nodes *close to* the seeds; structural/embedding similarity finds nodes that *look like* the seeds. Lead-gen wants both; they are different computations.
- **Later option:** GNNs that integrate PPR (PPNP/APPNP; temporal: Zebra) if learned node features beat hand-built ones — not needed for MVP.

---

## 8. Layer 7 — Prediction ("what happens next")

Causal propagation + counterfactuals, under hard statistical discipline (the Jane Street lessons).

- **Mechanism:** propagate a shock through validated causal edges (`T^k`) + run **counterfactuals via a Structural Causal Model** (Pearl's ladder: association → intervention → counterfactual — *"what if the Taiwan fab halts?"*).
- **The discipline that makes predictions real (not self-deception):**
  - **Time-correct validation** — **walk-forward / purged-and-embargoed cross-validation**. NEVER random k-fold (it leaks the future into the past on time series).
  - **Multiple-testing correction is the #1 risk** (Jane Street: "don't duplicate hypotheses across groups"). We will test thousands of graph-derived signals → control **False Discovery Rate (Benjamini–Hochberg)** and use the **Deflated Sharpe Ratio** (discounts a result by how many things were tried). Skip this and the engine hallucinates alpha.
  - **Capacity control (Occam):** regularized linear + gradient-boosted trees first; deep nets only when data volume earns it.
  - **Concept drift / regime change:** recency-weighting, online/streaming **Bayesian updating** (= our state-aware ingestion), change-point detection, interpretable models so we can intervene when the distribution shifts.
- **Time-series model horizon (we are NOT Jane Street — no microsecond latency, no 4,000-GPU need):** Mamba / state-space models (linear scaling in sequence length) and time-series foundation models (TimesFM, Chronos, Moirai) are viable, lighter bets. The graph gives us structure JS doesn't have.

---

## 9. Layer 8 — Use-case filters (the product surface)

One engine; per-customer = a **seed + a filter + an ingestion mechanism**. Exposed as API endpoints for coding agents.

| Customer | Filter / read-out | Seed | Extra ingestion |
|---|---|---|---|
| Investment firm | closeness + `T^k` propagation from a news event → each holding | the portfolio | real-time news, 8-Ks, earnings |
| Corporate bank | PPR reverse-snowball (lead-gen) + betweenness (de-risk) | known-good clients | registries, bills of lading, patents |
| Siemens Health | eigenvector + growth velocity (high-value leads) | existing accounts | hospital expansions, NIH grants, bonds |

API surface: OpenAI-compatible `/v1/chat/completions` + custom `/ingest`, `/query`, `/locate`, `/see`, `/predict`, `/explain` (provenance read-out).

---

## 10. Tech stack

- **Core / orchestrator / API:** Rust + Axum (full rewrite; the old Python FastAPI is reference only).
- **Store:** FalkorDB (graph + HNSW vectors, GraphBLAS) on `:6380`, via a Rust redis/Cypher client.
- **LLMs:** local Gemma 4 12B (`:8080`); `nvidia-build` MCP for the Nemotron tier + embed/rerank/vision.
- **Observability:** `tracing` + SSE telemetry stream.
- **Cross-platform** (Mac / Windows / Linux): the portable backbones are llama.cpp/GGUF (local models) + ONNX Runtime (vision/aux models) + the FalkorDB container — no OS-specific code in the core.

---

## 11. Honest bounds & risks

- **No 100% determinism.** Goal = bounded, auditable, revisable correctness — every fact grounded, scored, traceable, reversible.
- **Causal inference from observational data is hard** — Granger/NOTEARS assume things (linearity, stationarity); confounders exist. Treat causal edges as *strength + confidence*, never certainties (Pearl: predictions carry intervals + alternatives, or you go mad like Denethor).
- **Sampling bias** in any seed-built graph (Section 7 caveat).
- **The moat is the validation discipline + data coverage + provenance — not the graph.** The graph and ingestion get us to the starting line; the disciplined causal prediction is the billion-dollar part. The public NVIDIA quant blueprint trusts the model and accepts on a threshold — we don't; that's our edge.

---

## 12. Build order (incremental — one piece at a time)

1. ✅ **Core skeleton** — Rust + Axum + FalkorDB, `/health` + `/status`, schema live. *(done)*
2. **Graph write ops** — typed node/edge upsert + PROV-O stamping (decide reify-vs-edge-properties).
3. **Ingestion mechanism #1 (news/GDELT)** + the registry.
4. **Extraction reliability contract** — constrained output → span-grounding → consensus → entity resolution → write.
5. **Event canonicalization + candidate causal edges.**
6. **Causal validation layer** (Granger/PCMCI first — easiest on the news time series).
7. **Analytics** — PPR/centrality/propagation read-outs (with bias correction).
8. **Prediction + validation discipline** (purged CV, FDR/deflated-Sharpe).
9. **Use-case filters + API surface.**
10. **Live telemetry / UI.**
