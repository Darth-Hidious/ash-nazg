# Cascade / Shock-Propagation Engine — Design (the "wave propagation" layer)

Captured 2026-06-25 from the design conversation, before drift. This is the model that turns a news/commodity
shock into "which firms are exposed, with what sign, how much, and when" — on the German firm graph. It is the
risk/exposure decoder (the second product alongside lead-gen).

## The object: a signed, time-delayed, saturating diffusion on the graph
NOT a transformer. The user specified the requirements precisely; each maps to a component:

| phenomenon (user's words) | component |
|---|---|
| "raises margins for X, lowers for Y" | **signed edges** — a commodity-up shock is **+ for producers/sellers, − for consumers** of it; the sign = the firm's role in the chain |
| "each has its own limit to perturbation" | **saturation** — bounded node response (clip / tanh), not linear-forever |
| "ripple hits downstream a bit later" | **delay kernel** per edge (the lag) |
| "they have stock on hand" | **buffer = leaky integrator + threshold** — inventory absorbs the shock, releases it only when depleted; gives BOTH the delay AND the tipping point |
| "addition of two or three cascades" | **superposition** — in the calm regime shocks add; near a buffer's depletion or a saturation limit they INTERACT (two individually-harmless shocks together tip a node). Catching that compound case is a selling point. |

Plus per node: **susceptibility / exposure** (how much firm i is hit by commodity c = its input/cost share).

## The TWO CLOCKS (the core insight — do not conflate)
- **Fast clock — STATE, every tick.** News → structured shocks → propagate the system forward on the CURRENT
  graph with CURRENT parameters → updated exposure per firm. This is *running* the model, not learning it.
  Cheap: sparse propagation is O(edges), sub-second even at millions of edges. **Live now. No JAX needed**
  (JAX/GPU only buys speed). Auditable.
- **Slow clock — PARAMETERS, as evidence accrues.** Edge transfer coefficients, decay/lag kernels,
  commodity→sector exposures are NOT fixed, but move slower, in TWO distinct ways:
  - **Re-estimated from fresh data** — IO table when Destatis republishes, commodity exposure from new trade
    data, edge weights from recent news co-movement. = just **re-run the (idempotent) pipelines**. No JAX.
  - **Learned by gradient** — fit transfer functions/kernels to OBSERVED outcomes (did flagged firms actually
    move?). **This is where JAX earns its place**: write the propagation DIFFERENTIABLE in JAX, backprop the
    prediction error into the parameters, learned optimizer does continual updates. = the "improves on its own" loop.

## HONEST GATE (hold this line)
Simulation goes live now; **gradient learning only switches on once there is an outcome stream**. Coefficients
cannot truly self-tune before we have labels — until then they are HEURISTICS seeded from the IO table. Do not
promise self-learning before the data flows; promise it *plugs in the moment it does*. (Consistent with the
whole project: trained models gated on outcome data.)

## Decoupling — what makes "just change it in the system" literally true
Parameters live in a STORE (in the graph / a config) SEPARATE from the engine. The engine reads current values
every tick; the updaters — a pipeline (re-estimate) or the JAX learner (gradient) — write new values
independently. Same engine, swappable parameters. This is also what keeps it auditable for the bank.

## Staging (simplest correct thing first)
- **v0 — plain, interpretable.** Linear input–output propagation: the sector IO table (Destatis/WIOD, free) IS
  the transfer operator; a price/supply shock flows through technical coefficients. Gives exposed firms + sign
  + rough magnitude, today, fully interpretable. Plain sparse math, no JAX. Proves the cascade + the demo.
- **v1 — add time.** Discrete signed diffusion with decay + per-edge lags + node buffers:
  `x(t+1) = decay·x(t) + Σ signed_edge·x(t−lag) + shock`, clipped (saturation). This is exactly the
  Hawkes/decay-kernel structure already prototyped (the γ-engine, see [[dynamic-hawkes-gamma]]) — now on real edges.
- **v2 — learned operator.** Once outcomes exist, fit a GNN / neural operator (the FNO idea) to LEARN the
  transfer functions and kernels. Structured learned propagator on the graph, not a generic sequence model.
  Built DIFFERENTIABLE in JAX so v1→v2 is config, not a rewrite; runs on v0 heuristic params until labels arrive.

## Where transformers / Mamba / LLMs fit — and don't
- **NOT as the propagation core.** A vanilla transformer ignores the graph + the sign/conservation physics,
  needs labelled cascades we don't have, and is a black box — a bank needs the auditable *why this firm*. Wrong tool.
- **YES at the front.** The LLM's real job: read messy news → a STRUCTURED shock (which commodity/firm, sign,
  rough magnitude, confidence). That feeds the engine. ("Tell it to write the code" = the LLM *implements* the
  simulator; it is not the model.)
- **Mamba/SSM, one honest fit:** a state-space model literally IS a leaky integrator with state → a natural
  learned form for the per-node buffer/lag dynamics in v2.

## Division of labour (one line)
**LLM reads → structured propagation model cascades → learned operator refines (later, with data).**

## Data needed to start v0 (the current gap)
We have the firms (3.4M-company register + local businesses) but NOT yet: (1) **sector tags** for register
companies (the register has no business purpose → name-infer / OSM-category match / Wikidata); (2) the German
**input–output table** (Destatis/WIOD, free); (3) **commodity→sector exposure** (USGS/BGS use + UN Comtrade).
News shock source = GDELT (already ingesting) + commodity prices.

## MVP bootstrap models (Hugging Face — run v1/v2 BEFORE the bank's data; all pretrained/zero-shot)
The bank's outcome stream later swaps these priors for the JAX-learned operator. Each pretrained piece sits at
the EDGES; the propagation CORE stays our structured, auditable engine. (Neutral download-ranked picks, 2026-06-25.)
- **Commodity / shock time-path:** amazon/chronos-2 or chronos-bolt-* (Apache-2.0, zero-shot TS foundation model,
  CPU-friendly). Forecasts the SHOCK INPUT's trajectory (e.g. a commodity price), NOT firm impact -> feeds the
  engine's source term. (Finance-specific alt: NeoQuasar/Kronos.)
- **News -> structured shock (sign/magnitude/confidence):** mrm8488/distilroberta-finetuned-financial-news-
  sentiment-analysis (EN) + nojedag/xlm-roberta-finetuned-financial-news-sentiment-analysis-european (DE/EN/FR,
  for German news), alongside the local Gemma for extraction.
- **Sector tagging** (the v0 prerequisite; register has no business purpose): Qwen embeddings / GLiNER2 zero-shot.
- **Propagation coefficients + signs:** LLM knowledge-prior (Gemma/Qwen: "does a tantalum spike help/hurt sector
  X, roughly how much?") + the IO table. The honest stand-in for learned-from-outcomes until labels exist.
- Caveat: Chronos forecasts a SERIES, not the graph; it knows nothing about which firms are exposed. Division of
  labour holds: forecast model = shock trajectory; structured engine = propagation; FinBERT/Gemma = news->shock.

## Prep / build sequence
1. (after the register ingest finishes — avoid write contention) tag firms->sectors (Qwen/GLiNER); pull the
   German IO table (Destatis/WIOD); build commodity->sector exposure (USGS/Comtrade + LLM prior).
2. v0 cascade: linear IO propagation, plain/interpretable, run a real Tantalum->electronics->... demo.
3. v1: wire Chronos (shock trajectory) + FinBERT/Gemma (news->shock) + dynamic engine (decay/lags/buffers).
4. v2: JAX differentiable engine; learner activates when bank outcomes arrive.

## EMERGENT STRUCTURE — not just sectors (user, 2026-06-25; core to the thesis)
"Behavioral mapping" = companies clumping together BY THEMSELVES — emergent structure, not an imposed taxonomy.
- **Sector = the prior (imposed); emergent cluster = the posterior (discovered).** The NACE/keyword tag is a
  cheap first guess; the data reveals the real groupings, which merge/split/CROSS sector lines. Where the two
  DISAGREE is the signal.
- Two mechanisms, both already in hand:
  1. **Community detection on real edges** (shared officers, addresses, ownership; later supply links) —
     modularity clustering (Louvain/Leiden) finds groups denser inside than out. Emergent, unlabeled.
     FalkorDB/GraphBLAS does this ~free at our scale.
  2. **Latent clustering** of the behavioral fingerprint (n.behavior = firm embedded by its crowd) — similar
     crowds land together, often cutting across sectors (e.g. auto-suppliers regardless of metal/electronics/logistics).
- For LEAD-GEN: "firms like my client" should mean SAME EMERGENT CLUSTER, not same NACE code.
- For the CASCADE: a shock rides the emergent community (who actually depends on whom); sector/IO is only the
  coarse backbone. The emergent graph is the real propagation topology.
- Caveats: clusters are only as real as the edges (supply-chain edges would sharpen them — the deeper ingestion);
  a cluster is a SET until the LLM reads/labels it ("regional automotive-suppliers"); name-keyed officers over-link
  (entity resolution needed). 
- NOT YET DONE: run community detection on the 5.3M graph + LLM-label the clusters; feed cluster id into both decoders.

### The FORMAT of clustering (user, 2026-06-25 — load-bearing correction)
SMALL firms (the bank's universe, the long tail) DO NOT cluster via explicit edges. Shared directors/addresses
light up only for BIG firms (a few people on hundreds of boards); a Bäckerei or 5-person workshop shares a
director with no one — national_leadgen returns nothing for them. Small firms cluster by POSITION in the
behavioral/contextual LATENT space — same role/niche, dense regions, ZERO explicit link. That is THE mechanism
for the long tail; directorate edges are a big-firm sideshow.
- VERIFIED (emergent_cluster.py on 1978 OSM local businesses, embeddings only, no labels used to form): butchers,
  funeral directors, hearing-aid shops, tattoo studios, Sanitätshäuser, furniture, bookmakers each self-clustered.
- METHOD note: naive kNN + connected-components (union-find) produces ONE GIANT BLOB from the dense generic core
  (hairdresser+supermarket+bakery chain together). Fix = MODULARITY community detection (Louvain/Leiden), not
  threshold-union-find; + richer per-firm CONTEXT to spread the core apart.
- DEPENDENCY (why enrichment matters): clusters are only as sharp as the context encoded per firm. name+city alone
  = mushy; name+sector+activity+products+supply-role = tight, real clusters. Enrichment is the FUEL of small-firm
  clustering, not a nice-to-have. Big firms cluster by visible edges; small firms cluster by encoded context.

## News-event causality rides the SAME structure (user, 2026-06-25)
News is not only a shock INPUT — news events form CAUSAL CHAINS: one event precipitates the next
(Tantalum spike → firm X warns on margins → supplier Y cuts guidance). CONSTRAINT: that chain must propagate
WITHIN THE SAME graph structure — the next related event should surface at structurally-connected nodes.
- This is the closeness-driven causality thesis applied to EVENTS — NOT the rejected "predict trending news"
  (popularity, "Trump"). It is structure-CONSTRAINED: used for propagation + validation, not popularity.
- The LLM is essential HERE: linking event→event causality, its direction, and the entities requires reading
  the text — you cannot get it from co-occurrence counts. So: LLM extracts events + causal links + maps them to
  graph nodes; the structured engine constrains/predicts where the chain goes; when subsequent news appears at
  the predicted structurally-near nodes, the structure is VALIDATED (and the γ/anticipation gets a signal).
- => couples the NEWS cascade and the FIRM cascade on ONE fabric. The news pipeline (GDELT, already live) is both
  the shock source AND the validation stream for the propagation.

## CAUSAL GENES — the generative layer (user, 2026-06-25)
A CAUSAL GENE = a small, composable, MUTABLE unit of candidate causal structure: an edge-rule ("shock to
commodity C hits clusters X,Y on plane P, lagged, strength α") OR a CLUSTERING LENS ("group by garment-lifecycle,
not NACE"). The LLM is the GENERATOR — Evolver/Mutator over causal structure, not molecules: it holds the priors
(how/why connected, on what PLANE), reads news, emits diverse variants cheaply.
- Example: c5 (clothes+laundry+dry-cleaning) — embedding found the proximity; the LLM names the PLANE ("garment
  lifecycle") and proposes planes the embedding lacks (cotton-price shock hits all 3 via input cost; fashion-trend
  shock hits retail-clothes not the launderette). Each = a gene.
- LOOP: LLM proposes genes (priors, cheap, many) -> DATA calibrates + selects (bank outcomes + news-validation fit
  each gene's coefficients: γ = propagation/anticipation strength [see dynamic-hawkes-gamma], α = edge weight /
  value signal) -> genes that predict survive, rest mutate/die. LLM = generator, data = selector. Same TWO-CLOCK:
  generate now on priors, calibrate when bank data flows. (Generative-diverse-candidates = GFlowNet/MOGFN/Evolver-Mutator lineage.)
- DISCIPLINE (or it's the AI-hallucinated-causality liability): an LLM gene is a HYPOTHESIS, not verified causality.
  Generate cheap, VALIDATE expensive — not trusted until data/structure confirms it predicts. Unvalidated = flagged prior.
- NOW vs GATED: NOW = LLM labels emergent communities (names the plane) + proposes candidate cross-cluster genes as
  priors. GATED on outcome data = γ/α calibration closes the evolutionary loop (fitness = predicts outcomes).

## News-conditioned propagation, prediction-market priors, extensible properties (user, 2026-06-25)
- **Centrality is NEWS-CONDITIONED, not static.** A global eigenvector-centrality number is the wrong object;
  importance is relative to the shock. Use PERSONALIZED propagation: restart vector = the news-hit nodes →
  "who's central GIVEN this shock," not in the abstract. (= the RWR restart we already use; news plugs in there.)
- **Prediction markets (Polymarket) = calibrated, uncertainty-quantified priors for the UPSTREAM SHOCK SOURCES
  only** (elections, tariffs, rates, big commodities). NO market for long-tail firm consequences. So: markets
  price P(shock); LLM genes carry the downstream effect; bank data calibrates. Free public API → wireable as the
  macro-prior layer. Do NOT design as if markets cover the long tail.
- **Conditional / probabilistic causality:** expected impact = Σ P(event)·effect(event→node | gene). Output is
  "if event Y (market 30%) fires → firm X ~60% margin pressure → ~18% expected, ± band." Probabilistic by design.
- **RISK to hold the line on:** stacking uncertainties (market prob × LLM effect × UNVALIDATED gene) = confident
  nonsense / false precision (the liability the user hates). RULE: propagate AND SHOW uncertainty; validate the
  chain against outcomes. Probabilistic cascade is only honest with visible error bars + genes that earned coefficients.
- **Extensible property schema (α, β, γ, + new):** property graph allows adding any property with no migration —
  adding is FREE, the trap is that. Constraint = EARNING: each new property needs a generator AND a validator or
  the schema rots. New property = new latent dimension; keep only if it predicts. (generate-cheap/validate-expensive.)
- **SpiderFoot = the continuous ENRICHER** (web/OSINT footprint: site→products/tech/people/linked entities) → sharpens
  the latent vectors + relationships (enrichment = the fuel). Precision: it's a digital-footprint enricher, NOT a
  supply-chain oracle; supplier/customer links still need web-scrape + news relation-extraction + trade data.

## Status
Designed, not built. Lead-gen decoder is built+benchmarked; this cascade is the second decoder. Next concrete
step: v0 = pull the IO table, tag firms→sectors, run a real Tantalum→electronics→… cascade as the first demo;
lay out the v1 JAX differentiable engine so the learner slots in later.
