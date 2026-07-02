# Ash Nazg — SOTA Brief: how to solve this ROBUSTLY (Phase 0)

Grounded in `FULL_IDEA_CAPTURE.md` + `PLAN.md`. Neutral SOTA pass (HF papers, no name-seeding). Each
section: the SOTA, then the **adopt-vs-build** call. The point is robustness, not novelty.

## ★ Cross-cutting robustness principles (the real answer)
These recur across every mechanism and are how we avoid the drift/popularity traps we already hit:
1. **Never trust a single run or a single model — ensemble + report confidence.** (bootstrap causal
   discovery; consensus across models for extraction; multi-strategy entity matching.) Robustness = bagging + uncertainty.
2. **Every prediction must beat a dumb baseline** — persistence / moving-average / popularity. (The
   Temporal-Graph-Benchmark lesson, and exactly the "predicting Trump" trap.) Report **lift**, never a raw score.
3. **Predict DEVIATIONS from each entity's own baseline, not absolute levels** — robust to popularity/autocorrelation.
4. **Candidate-generate cheap, validate expensive** (two layers everywhere): blocking before LLM matching;
   snowball/skeleton before causal orientation; structural prefilter before GNN.
5. **Handle hubs/heterogeneity explicitly** — degree-aware re-weighting; topological-distribution-shift fixes.
6. **Confounder-aware causal** — the user's exact worry (spurious co-reporting edges); use latent-confounder methods.
7. **Leakage-free evaluation** — point-in-time replay, post-cutoff window, cluster precision/recall.

---

## 1. Reverse-snowball lead-gen = robust LINK PREDICTION (Phase 2 decoder; Siemens + bank)
SOTA says embedding-KNN alone is NOT robust. **Link prediction depends on THREE factors** (Revisiting
Link Prediction, 2310.00793): **local structural proximity + global structural proximity + feature
proximity** — combine all three. GNN-LP degrades under **topological distribution shift**; fix with
**Topological Concentration / ATC + edge re-weighting** (2310.04612) → handles the hub-vs-sparse problem
we already saw. **KGAT** (1905.07854) = high-order relations via attention (lead-gen-as-recommendation).
- **ADOPT:** reverse-snowball score = **structural proximity (local+global, the closeness/snowball) ×
  feature proximity (our name+behavior vicinity), degree-re-weighted** to kill hub bias. Seed = known-good
  accounts; rank hidden similar nodes; validate as **lift over a structural-only baseline.** NOT KNN alone.

## 2. Causal / shock-propagation (Phase 4 decoder; investment firm) — the robustness-critical one
- **Bootstrap PCMCI+ with bagging + majority-voting + confidence** (Debeire & Runge, 2306.08946) — the
  core robustness move: never trust one causal-discovery run; bootstrap → precision/recall + confidence.
- **Latent-confounder-aware** discovery (2306.00624 temporal→contemporaneous; **RLCD** 2312.11001
  causally-related hidden vars; 2411.19556 differentiable latent-hierarchical) — directly answers
  "spurious co-reporting edges / hidden common cause."
- **Arrow** (2605.07204, 2026) = **foundation model for zero-shot causal discovery** (skeleton + topo
  order) → cheap candidate generator (NOT the validator).
- Evaluate on **CausalTime / CausalDynamics** realistic benchmarks; keep the **Dablander-Hinne** caveat
  (centrality ≠ causal effect) front and center.
- **ADOPT:** PCMCI+ (bootstrapped, confidence-scored) + latent-confounder variant for orientation; Arrow
  as cheap candidate skeleton; Hawkes only for the propagation step, always vs persistence baseline. This
  needs the per-entity time-series depth (Phase 1) — it cannot run on a snapshot.

## 3. Entity resolution (Phase 1 foundation; load-bearing for reverse-snowball)
- **Blocking-based** retrieval before LLM matching (CE-RAG4EM, 2602.05708) = scalability/robustness — no N² LLM calls.
- **ComEM** (2405.16884) match/compare/select compound = multi-strategy robustness; **LELA** (2601.05192)
  zero-shot LLM linking; **ReFinED** (2207.04108) efficient one-pass linking at scale.
- **Entity-centric eval** (2404.05622): cluster precision/recall, microclustering — measure ER robustly.
- **ADOPT:** our cascade is already right — **block (cheap candidates) → embedding+structural sim →
  LLM-adjudicate only the ambiguous (ComEM-style) → cluster, not hard-merge (vicinity)**; measure with
  cluster precision/recall. Add blocking + the eval harness (we have neither yet).

## 4. The encoder (Phase 3; heterogeneous temporal-graph world model)
- **Always beat persistence/moving-average** (Temporal Graph Networks, 2411.03596 + TGB) — the baseline
  trap, formalized.
- **Self-supervised deviation learning** (ST-SSDL, 2510.04908): forecast **deviations from historical
  prototypes**, not levels — robust + exactly the fix for our popularity collapse.
- **TS2Vec** (2106.10466) hierarchical contrastive = robust universal time-series representation (numeric lane).
- Dynamic-graph anomaly detection: **CARE** (2409.09770, multi-view heterogeneous), **GeneralDyG**
  (2412.16447, temporal ego-graphs, generalizable).
- **ADOPT:** the JEPA/contrastive encoder must (a) predict **deviation** signals, (b) be benchmarked
  against persistence, (c) earn its place vs the static maps on a concrete task — or we don't ship it.

---

## Net verdict — the robust solution shape
Build the **ingestion engine** (SpiderFoot's event-bus + thin collectors + correlation rules, on FalkorDB,
with provenance/airlock) as the spine. Every analytical layer follows the same robust recipe: **cheap
candidate-gen → ensemble-validated, confidence-scored, baseline-beating, deviation-based readout.** Map to
the build: Phase 1 (substrate + blocking ER + eval harness) → Phase 2 (reverse-snowball LP decoder, lift
over structural baseline) → Phase 3 (deviation-predicting encoder) → Phase 4 (bootstrapped confounder-aware
causal + Hawkes propagation) → Phase 5 (leakage-free validation). No layer ships without beating its baseline.
