# Competitive Moat — Ash Nazg / PANTA Exposure

**Honest competitive + defensibility brief.** Scope: (A) how incumbents actually build causal/network/propagation models and where the white space is; (B) the defensible algorithmic edge, grounded in real papers; (C) Earth-observation world-model fit for the ESA angle, capital-light.

Author: research synthesis, 2026-06. Sources are primary where possible (papers, methodology notes, product docs, model cards). **No invented benchmarks.** Where a claim is uncertain or proprietary/secret, it is flagged as such.

> One-line thesis under test: *frozen open encoders per modality → shared latent → emergent multi-lens structure → signed/delayed/saturating shock propagation with transition operators **learned from observed reactions** → auditable, on-prem.* The honest question this brief answers: which parts of that are genuinely white space, which are commodity, and what actually makes it hard to copy.

---

## 0. Bottom line up front

- **The math is public.** Every component (factor exposure, graph message-passing, Hawkes timing, DebtRank contagion, multi-view embeddings) is published and largely commodity. Do **not** claim a secret formula — it is a liability under technical review and it is false.
- **The defensible thing is the *composition* + the *data flywheel* + the *coverage* + the *deployment model*, not any single algorithm.** Specifically: (1) SME long-tail coverage assembled from local/OSINT registers nobody else bothers to assemble; (2) transition operators *calibrated on an accumulating private history of observed reactions*; (3) the integration of emergent multi-lens clustering + semantic causality + signed/timed propagation into one auditable pipeline; (4) on-prem/auditable deployment for regulated buyers (banks, index houses, ESA).
- **We are not first to the *concept*.** Two 2026 papers (DeXposure-FM; "Zero-Copy Semantic Contagion") are strikingly thesis-adjacent. The idea is in the air. This *strengthens* the "edge = flywheel + coverage + integration, not novelty" framing and *kills* any "no one has thought of this" pitch.
- **For ESA: do not build another EO encoder.** ESA already co-funds the encoders (TerraMind = IBM+ESA; Major TOM = ESA Φ-lab). The fundable, differentiated contribution is exactly the **connection + emergent-structure + propagation layer on top of frozen EO encoders**, framed as complementary to (not competing with) physics-based Digital Twin Earth.

---

## A. How incumbents actually build causal / network / propagation models — and the white space

### A.1 Quant funds (Jane Street, Two Sigma, Renaissance, Citadel, DE Shaw, Millennium)

**Honest split of public vs secret.** Almost everything specific these funds do is secret — there is no credible public description of Renaissance's Medallion signals, Citadel's microstructure models, or Jane Street's pricing. What *is* public is (a) the general toolkit they are known to use, and (b) the published methods of quants who left to write/teach (chiefly Marcos López de Prado, and WorldQuant's published alpha library).

Publicly attested practice:
- **Alternative data + statistical arbitrage.** Funds are widely reported to use satellite imagery, credit-card panels, transaction data, and news/social sentiment as alpha sources; the core stat-arb machinery is cointegration/mean-reversion across baskets. This is industry-common, not proprietary insight. (Trade press; no methodological primary source — flagged as reputational, not technical, evidence.)
- **Correlation-network / hierarchical structure as a *portfolio* tool, publicly.** López de Prado's **Hierarchical Risk Parity (HRP)** — *"Building Diversified Portfolios that Outperform Out-of-Sample"* (2016) — builds a hierarchical tree by clustering the **correlation matrix** (correlation → distance → single-linkage dendrogram), then allocates down the dendrogram. This is the clearest *public* example of a quant using graph/network structure on assets. It is **descriptive structure for diversification, not a learned dynamic propagation operator.**
- **Causal (not associational) investing — the closest public articulation to our thesis.** López de Prado, *Causal Factor Investing* (Cambridge Elements, 2023) and the CFA Institute primer *Causality and Factor Investing* argue that standard factor models are **associational**: they fit return co-movement without a causal graph, and are therefore "biased, unstable, and unprofitable out of sample" absent causal structure. He advocates DAGs, do-calculus / interventions, and natural experiments. **This is a manifesto, not a productized system** — and crucially it is about *factor attribution*, not entity-level shock propagation across a long-tail firm graph.
- **Formulaic alpha libraries, public.** Kakushadze, *"101 Formulaic Alphas"* (2016, WorldQuant) publishes 101 explicit short-horizon signals — evidence that the *signal layer* is heavily commoditised and crowded.

**Takeaway:** quant funds prove the *value* of causal + network thinking but (i) keep specifics secret, (ii) operate on the *liquid, listed, deeply-instrumented* universe, (iii) productise nothing for third parties, and (iv) do not touch SME long-tail or on-prem-for-others. Their world and ours barely overlap in coverage.

### A.2 Risk / index vendors

**MSCI Barra factor risk models (e.g., USE4).** Daily style and industry factor returns are estimated by **cross-sectionally regressing** asset returns on asset-level style/industry exposures; the time series of these factor returns builds a **factor covariance matrix** (~60 factors → <2,000 independent elements, a large dimensionality reduction). Refinements: Eigenfactor Risk Adjustment (de-bias the covariance eigenvalues) and Volatility Regime Adjustment. **Characterisation:** linear, *static* factor structure, listed-equity universe, covariance-as-risk. No learned dynamics, no semantic/LLM causality, no SME long tail, no shock *propagation* — risk is a quadratic form, not a cascade. (Source: *Barra US Equity Model (USE4) Methodology Notes*, MSCI, 2011.)

**Bloomberg SPLC (supply-chain).** A relationship graph over **100,000+ public and private companies with 500,000+ unique relationships** back to 2006, built from filings, company reports and earnings-call transcripts; a **proprietary algorithm estimates the cost/revenue each side derives from a relationship**, and "relationship exposure" ranks suppliers by % of costs and customers by % of revenue. **Characterisation:** this is the incumbent closest to our *graph* — but it is a **descriptive, mostly-static exposure graph with hand-engineered exposure scores**, not a *learned, signed, delayed, saturating* propagation operator, and its universe is corporates, not the SME long tail. It tells you *who is connected and how much*, not *how a shock will dynamically ripple and when*.

**S&P / Kensho — event-impact analytics (closest to "learned-from-reactions").** The original Kensho (≈2014–2017) let analysts ask *"what historically happens to asset X after event-type Y?"* — an **event study over historical analogues** (forecasting post-event moves in minutes that previously took analysts days). Today's Kensho (an S&P company) is mostly NLP infrastructure: **NERD** (named-entity recognition + disambiguation, linking text entities to S&P Capital IQ / Wikidata), **Scribe** (transcription), Classify/Link, and an "LLM-ready API." **Characterisation:** the classic event-study capability *is* the conceptual cousin of "learn the transition from reactions" — but it is **statistical retrieval over historical analogues, not a learned dynamic operator on a graph**: no propagation across an entity network, no emergent multi-lens structure, no signed contagion, and the universe is again listed/large-cap with structured data. (Sources: S&P Global / Kensho product pages; Kensho R&D pages.)

### A.3 Palantir Foundry ontology — one paragraph

Palantir Foundry's **Ontology** models the enterprise as **Objects** (with properties), **Links** (typed relationships), and an **Action layer** (write-backs / "kinetics" that turn analytical conclusions into governed, audited operational decisions). It is the gold standard for *auditable, decision-grade* semantic graphs and for tying model output to logged actions. But the ontology is **human-curated and operational**, not emergently *learned* from data; links are declared, not discovered by multi-lens clustering; and there is **no native shock-propagation / contagion simulator** — propagation is whatever an analyst or downstream model encodes. Foundry is the right mental model for our *auditability / action layer*, and a non-competitor for the emergent-structure + learned-propagation core.

### A.4 The white space (specific and honest)

Map each incumbent against the five thesis pillars:

| Pillar | Quant funds | MSCI Barra | Bloomberg SPLC | Kensho/S&P | Palantir Foundry | Academic contagion (DebtRank etc.) |
|---|---|---|---|---|---|---|
| **SME long-tail coverage** (private, sub-scale firms) | No (liquid/listed) | No (listed equity) | Partial (corporates, some private) | No (listed/large) | Only what client loads | No (interbank/large FIs) |
| **Emergent multi-lens clustering** (structure discovered, multiple relationship vectors) | Internal/secret; HRP = single corr-lens | No (fixed factors) | No (declared supplier/customer edges) | No (entity links, not clusters) | No (curated ontology) | No (one exposure network) |
| **LLM-semantic causality** (cause inferred from unstructured text) | Secret; sentiment yes, causal graph no | No | Edges from text, scores hand-engineered | NERD links entities, not causes | No (human-defined) | No |
| **Transitions LEARNED from observed reactions** | Implicit in alphas; not a graph operator | No (static covariance) | No (static exposure scores) | Statistical analogues, not a learned operator | No | No (edges = known exposures, not learned) |
| **Timing — *when* n-order effects land** | Secret | No | No | Event windows, not a timing kernel | No | Mostly static/equilibrium |
| **Signed contagion** (amplify vs dampen, saturating) | Secret | No (variance only) | No | No | No | Yes, but on *known* edges |
| **On-prem / auditable for 3rd parties** | N/A (internal) | Vendor SaaS | Terminal SaaS | SaaS/API | Yes (their strength) | N/A (research) |

**The unoccupied intersection:** *SME-long-tail coverage* **×** *emergent multi-lens clustering* **×** *LLM-inferred semantic causality* **×** *transition operators learned from an accumulating reaction history* **×** *signed/timed propagation* **×** *on-prem/auditable*. **No incumbent occupies more than ~2–3 of these columns.** Bloomberg SPLC owns "relationship graph"; Barra owns "exposure"; Kensho owns "event reactions"; Palantir owns "auditable action layer"; academia owns "signed contagion math." **Nobody composes all of them on the long tail, on-prem.** That intersection is the honest white space — narrow, real, and defensible by integration rather than by any one trick.

---

## B. The defensible algorithmic edge (math is public — be honest)

Each pillar below is grounded in real, retrievable papers, with the *published gap* stated plainly.

### B.1 Learned graph transition operators calibrated on outcomes
**Canonical, mature, commodity:**
- Sanchez-Gonzalez et al., *"Learning to Simulate Complex Physics with Graph Networks"* (2020), arXiv:2002.09405 — the **encode-process-decode** Graph Network Simulator (GNS): learn a per-edge/per-node update that rolls dynamics forward.
- Pfaff et al., *"Learning Mesh-Based Simulation with Graph Networks"* (MeshGraphNets, 2020), arXiv:2010.03409.
- Rossi et al., *"Temporal Graph Networks for Deep Learning on Dynamic Graphs"* (TGN, 2020), arXiv:2006.10637 — memory + temporal message passing on event-driven dynamic graphs (directly relevant: events arrive, node states update).

**The published gap we exploit:** these operators are proven for *physical* systems with known governing dynamics (fluids, meshes, particles). Applying an **encode-process-decode learned transition operator to an *entity/firm reaction graph*, calibrated against *observed* market/credit/news reactions** (i.e., the operator is fit to "what actually rippled after past shocks"), is only just emerging in finance:
- *DeXposure-FM* (Shu et al., 2026), arXiv:2602.03981 — a temporal graph-tabular **foundation model for inter-protocol credit exposure / systemic-risk forecasting** in DeFi. Closest published "learned exposure operator," but DeFi-only and with on-chain (known) edges.
- *"Zero-Copy Semantic Contagion"* (Murjani, 2026), arXiv:2606.05733 — **multivariate Neural Hawkes over a continuous-time graph of financial news → stock returns**, zero-copy Rust engine, FNSPID corpus. **This is the single most thesis-adjacent published artifact** (news → semantic contagion → returns, Rust). Treat as prior art / validation, not as a moat-killer: it does not do SME long-tail, multi-lens emergent structure, signed saturating cascade, or on-prem productisation.

> Edge is honest and narrow: not "we invented learned graph operators" (we did not) but "we calibrate one on a reaction history nobody else has assembled for the long-tail universe."

### B.2 Designed / learned "relationship vectors" (multi-view / multiplex embeddings) and lens composition
- Yu et al., *"Heterogeneous Graph Representation Learning with Relation Awareness"* (R-HGNN, 2021), arXiv:2105.11122 — relation-specific node representations + cross-relation message passing (= multiple "relationship vectors," then fused). Direct formal grounding for "one embedding per designed lens, then compose."
- Shen, Wang & Kang, *"Beyond Redundancy: Information-aware Unsupervised Multiplex Graph Structure Learning"* (InfoMGF, 2024), arXiv:2409.17386 — separates view-shared vs view-unique signal across a **multiplex** graph; the principled way to *combine lenses without double-counting* (the real risk in naive multi-lens fusion).
- Ke et al., *"Rethinking Multi-view Representation Learning via Distilled Disentangling"* (2024), arXiv:2403.10897 — view-consistent vs view-specific disentangling.

**Published gap:** multiplex/multi-view literature targets node classification / link prediction benchmarks. **Designing the lenses to be *semantically meaningful* (sector, ownership, geography, behaviour, supply) and *composing* them as the substrate for downstream *propagation*** — rather than for a static prediction — is an integration choice the literature does not make for us. Commodity components, non-obvious assembly.

### B.3 Hawkes / Dynamic-Hawkes timing kernels — *when* n-order effects land
- Hawkes (1971) — foundational self-exciting point process (each event raises the intensity of future events; the decay kernel sets *timing*).
- Mei & Eisner, *"The Neural Hawkes Process"* (2016), arXiv:1612.09328 — continuous-time LSTM self-modulating intensity (events can also *inhibit*).
- Zuo et al., *"Transformer Hawkes Process"* (2020), arXiv:2002.09291 — attention-based long-range temporal dependence.
- **Okawa et al., *"Dynamic Hawkes Processes for Discovering Time-evolving Communities' States behind Diffusion Processes"* (2021), arXiv:2105.11152** — the exact backbone in our memory: triggering-kernel parameters become *time-evolving community states* rather than static. This is the math link between "latent state" (JEPA/cluster) and "how/when influence propagates."

**Published gap:** Hawkes literature models *event timing* on social/seismic/neural streams; it rarely sits *on top of a learned firm graph* where the kernel is **modulated by a latent emergent-cluster state** to schedule *signed, multi-hop economic* cascades. That coupling (Dynamic-Hawkes timing × learned graph operator × signed contagion) is the integration thesis, not a new theorem.

### B.4 Calibrated signed contagion (DebtRank with learned edges)
- Battiston, Puliga, Kaushik, Tasca & Caldarelli, *"DebtRank: Too Central to Fail? Financial Networks, the FED and Systemic Risk"* (Scientific Reports 2, 541, 2012), nature.com/articles/srep00541 — feedback-centrality contagion measure; introduced "too-central-to-fail." The reference model for distress propagation on a financial network.
- Sharma et al., *"Representation Learning in Continuous-Time Dynamic Signed Networks"* (SEMBA, 2022), arXiv:2207.03408 — GNN for **signed** dynamic links with balance theory (amplify/dampen as +/− edges that evolve).

**Published gap (this is the cleanest one):** DebtRank and its descendants assume **edges (exposures) are *known*** — taken from interbank liability data. **Learning the signed edges *from observed reactions* (which shocks empirically amplified vs dampened which neighbours), then running DebtRank-style propagation on the *learned* graph, on the SME long tail, is genuinely under-served.** Academia has the propagation math on known edges; nobody combines learned signed edges + long-tail coverage + auditable output.

### B.5 Honest verdict — edge vs commodity, and why it is hard to copy

| Component | Status | Why |
|---|---|---|
| Graph message-passing / learned operators | **Commodity** | Open code (PyG, GNS, TGN), well-known |
| Hawkes / Dynamic-Hawkes timing | **Commodity** | Open implementations, decades-old core |
| DebtRank-style signed contagion | **Commodity math** | Published 2012, widely reimplemented |
| Multi-view / multiplex embeddings | **Commodity** | Standard rep-learning |
| Frozen open encoders per modality | **Commodity (deliberately)** | The strategy *is* to ride these |
| **Lens design + composition for a propagation substrate** | **Modest edge** | Domain/integration judgement, not patentable |
| **Operators calibrated on accumulated private reaction history** | **Real edge (flywheel)** | The calibration data compounds and is not buyable |
| **SME long-tail coverage from local/OSINT registers** | **Real edge (coverage)** | Tedious to assemble; OSM/IHK/Handelsregister long tail nobody bothers with |
| **On-prem / auditable / tenant-isolated deployment** | **Real edge (go-to-market)** | Regulated buyers (banks, ESA) require it; SaaS incumbents structurally can't |

**What makes it hard to copy is NOT the math.** It is: **(1) the reaction-history data flywheel** — the longer the system runs, the more "shock → observed ripple" pairs accumulate, and that calibration corpus is proprietary and *cannot be bought*; **(2) coverage** of a long tail assembled from messy local sources; **(3) the integration** of five commodity parts into one auditable pipeline that a bank/index house/ESA will actually deploy; **(4) the on-prem/auditable posture** that the SaaS incumbents (Bloomberg, MSCI, Kensho) are structurally disinclined to match. A well-funded competitor could rebuild the algorithms in a quarter; they cannot rebuild a two-year reaction history or the long-tail graph overnight. **Be honest in any pitch: the moat is accumulation + integration + deployment, not secret sauce.**

---

## C. Earth-observation world-model fit (the ESA angle), capital-light

### C.1 Open pretrained EO / geospatial foundation models usable as **frozen encoders** (no training)

All below are open-weight and usable as feature extractors. Sizes/licences from model cards / papers; flag any "verify" items before quoting in a proposal.

| Model | What it encodes | License | HF ID / source | Paper (arXiv) | Notes |
|---|---|---|---|---|---|
| **Prithvi-EO-1.0** | HLS multispectral, multi-temporal (optical) | Apache-2.0 | `ibm-nasa-geospatial/Prithvi-100M` | 2310.18660 (Jakubik et al. 2023) | First IBM/NASA GeoFM; MAE ViT |
| **Prithvi-EO-2.0 (300M / 600M)** | Multispectral, **multi-temporal**, with **temporal + location embeddings** | Apache-2.0 | `ibm-nasa-geospatial/Prithvi-EO-2.0-300M`, `…-600M` | 2412.02732 (Szwarcman et al. 2024) | Strong default optical encoder; high downloads |
| **TerraMind-1.0 (base)** | **Multimodal any-to-any**: optical (S2) + SAR (S1) + DEM + land-cover; token- & pixel-level, "Thinking-in-Modalities" | Apache-2.0 | `ibm-esa-geospatial/TerraMind-1.0-base` | 2504.11171 (Jakubik et al. 2025) | **IBM × ESA** — ESA already backs this; pre-trained on TerraMesh (2504.11172) |
| **Clay** | Multi-sensor optical/SAR; geo+time-aware (DOFA-style wavelength encoding) | Apache-2.0 | `made-with-clay/Clay` | clay docs (DOI 10.57967/hf/1537) | Community GeoFM; `AutoModel`-compatible |
| **SatMAE** | Temporal + multi-spectral optical (MAE) | non-commercial (verify) | Stanford Sustainability Lab repo | 2207.08051 (Cong et al. 2022) | Early temporal+spectral MAE |
| **Presto** | **Pixel time-series**, multi-sensor (S1/S2 + meteo/topo); **very lightweight** | MIT | `nasaharvest/presto` | 2304.14065 (Tseng et al. 2023) | **Best fit for capital-light:** tiny, CPU-friendly, time-series native |
| **DOFA** | "Dynamic One-For-All": many sensors via **wavelength-conditioned hypernetwork** | (verify; open) | `XShadow/DOFA` (verify) | 2403.15356 (Xiong et al. 2024) | Handles arbitrary band sets — good for heterogeneous inputs |
| **AnySat** | **Any resolution/scale/modality**, JEPA-based, multimodal (GeoPlex) | open (verify) | `g-astruc/AnySat` (verify) | 2412.14123 (Astruc et al. 2024) | JEPA encoder; aligns with our JEPA framing |
| **Galileo** | Global+local multimodal RS features, self-supervised | open (verify) | nasaharvest / allenai (verify) | 2502.09356 (Tseng et al. 2025) | Strong recent multimodal SSL |
| **Copernicus-FM** | Sentinel-1/2/3/5P unified + metadata; hypernetwork | open (verify) | `wangyi111/Copernicus-FM` (verify) | 2503.11849 (Wang et al. 2025) | Broad Copernicus sensor coverage |
| **SpectralGPT / SpectralEarth** | Hyperspectral / spectral | open (verify) | (verify) | 2311.07113 / 2408.08447 | If hyperspectral needed |
| **Major TOM (+ embeddings)** | **Open global dataset + precomputed dense embeddings** of Earth | open (CC, verify) | `Major-TOM/*` | 2412.05600 (Czerkawski et al. 2024) | **ESA Φ-lab.** Ready-made global embeddings = zero-inference cold start |

Evaluation context worth citing for credibility (and honesty about the field's immaturity):
- **GEO-Bench-2** (Simumba et al. 2025), arXiv:2511.15658 — standardised GeoFM evaluation (ranks TerraMind, Prithvi, Clay, DINOv3, etc.).
- **"No One Knows the State of the Art in Geospatial Foundation Models"** (Corley et al. 2026), arXiv:2605.12678 — EO FMs *lack* standardised evaluation/reporting; comparisons are inconsistent. **Use this to argue that "yet another encoder" is low-value and a *layer that creates downstream decision value* is where the gap is.**

**Capital-light recommendation:** default to **Presto** (tiny, time-series, CPU) and **Prithvi-EO-2.0-300M** / **TerraMind-base** (richer, multimodal, GPU-inference only — no training) as frozen encoders; bootstrap with **Major TOM precomputed embeddings** to avoid even inference cost at cold start. All Apache-2.0/MIT for the primary picks → commercially clean.

### C.2 How "world models" / agentic systems over EO are currently framed

Three live framings, all primary-sourced:
1. **EO foundation models + downstream task heads** — the dominant paradigm: pretrain a big encoder, attach light heads for flood/fire/crop/change (Prithvi, TerraMind, Clay, Galileo).
2. **Physics-based Digital Twin Earth (ESA DTE)** — ESA's flagship: integrate EO products + physical models into pre-operational digital twins (hydrology, climate). **This is a strong, well-funded incumbent for *physical* prediction — do not compete with it on physics.**
3. **Agentic / reasoning-over-EO (emerging, 2025–2026)** — the **2025 ESA–NASA International Workshop on AI Foundation Models for EO** explicitly "envisioned the future of **agentic AI** in EO, with **multi-agent systems powered by EO foundation models and VLMs that dynamically reason and act on EO data**"; a **Second ESA–NASA workshop** (abstracts through Feb 2026) foregrounds agentic AI. ESA Φ-lab's *"Talking to Earth"* digital assistant points the same way. VLM-over-EO work (EarthMind, arXiv:2506.01667; EarthView/EarthMAE) is the research substrate. **The framing ESA is actively soliciting is precisely "a reasoning/connection/action layer on top of EO FMs."**

### C.3 Where our layer fits — honest assessment + strongest framing

**The fit is real but must be framed carefully.**

- **Why it's credible:** ESA already owns the encoders (TerraMind = IBM×ESA; Major TOM = Φ-lab) and is *explicitly soliciting* the agentic/connection layer above them. Building a frozen-encoder → cross-modal connection → emergent-structure → propagation layer is (a) exactly the stated gap, (b) capital-light (inference only, no GPU training), and (c) aligned with ESA's own roadmap language ("agentic," "reason and act on EO"). The "No One Knows the SOTA…" paper hands us the argument that *more encoders ≠ progress; downstream decision value is the gap.*
- **Where the honest risk is:** "causal propagation" over EO is **not** the same as in finance. Floods, fires, droughts have **real physics**, and ESA's physics-based DTE is a strong incumbent for *physical* forecasting. A *learned* graph operator that tries to out-predict hydrology will lose. **So do not frame our EO layer as a physical predictor.**
- **Strongest, defensible framing:** position our layer as a **cross-domain "reaction/exposure bridge"**, not a physics model: *take frozen EO embeddings (TerraMind/Prithvi/Presto) for places/assets, discover emergent multi-lens structure across heterogeneous EO **and non-EO** signals (economic, supply-chain, news), and learn how an observed event in one place/sector **propagates to downstream observable outcomes** elsewhere — auditable, on-prem, complementary to the physical Digital Twin.* In one line: **"ESA's Digital Twin tells you the flood will happen; our layer tells you which firms, supply lines, and regions are *exposed* and *when the second-order effects land* — learned from how past events actually propagated, and fully auditable."** That is differentiated (no incumbent connects frozen EO encoders to a learned cross-domain *exposure-propagation* layer), capital-light (frozen encoders), and on-thesis (same engine as the finance wedge, different modality plugged into the encoder slot).
- **What to *not* claim:** new EO encoders, physical-process prediction, or SOTA EO benchmarks. Claim: the **connection + emergent-structure + exposure-propagation layer**, reusing the identical engine that powers PANTA/bank wedges.

---

## D. One-paragraph honest "what we are and are not"

**We are** a domain-general engine that rides *open, frozen, pretrained encoders* (per modality) and owns a lightweight, **on-prem, auditable** layer that does three things others don't combine: discover **emergent structure** across multiple designed relationship lenses, infer **semantic causality** from unstructured text, and run **signed, delayed, saturating shock-propagation** with transition operators **calibrated on an accumulating private history of observed reactions** — across the **SME long tail** that the listed-universe incumbents ignore. **We are not** the owner of any novel theorem — every algorithm (factor exposure, GNN operators, Hawkes timing, DebtRank contagion, multi-view embeddings) is public and commodity, and at least two 2026 papers already prototype thesis-adjacent pieces; **we are not** a quant fund's alpha engine, a physics-based digital twin, or a better satellite encoder. **Our moat is not math but accumulation, coverage, integration, and deployment posture:** a reaction-history flywheel that can't be bought, a long-tail graph that's tedious to assemble, five commodity parts fused into one pipeline a regulated buyer will actually run on-prem, and a framing that slots cleanly into exactly the "agentic layer over EO foundation models" that ESA is currently soliciting. The right posture in every pitch is to **concede the math is public and win on the flywheel + coverage + auditability** — claiming a secret formula would be both false and a review liability.

---

### Appendix — key citations actually consulted (titles / authors / year / arXiv or venue)

**Finance / causality / networks**
- López de Prado, *Causal Factor Investing* (Cambridge Elements, 2023); *Causality and Factor Investing* primer (CFA Institute Research Foundation).
- López de Prado, *Building Diversified Portfolios that Outperform Out-of-Sample* (HRP), 2016.
- Kakushadze, *101 Formulaic Alphas*, 2016 (WorldQuant).
- MSCI, *Barra US Equity Model (USE4) Methodology Notes*, 2011.
- Bloomberg SPLC supply-chain documentation; *Bloomberg Supply Chain Analysis* (data-source descriptions).
- S&P Global / Kensho product & research pages (NERD, Scribe, event analytics).
- Battiston et al., *DebtRank: Too Central to Fail?*, Scientific Reports 2:541, 2012 — nature.com/articles/srep00541.

**Graph operators / timing / multi-view (block B)**
- Sanchez-Gonzalez et al., *Learning to Simulate Complex Physics with Graph Networks*, 2020 — arXiv:2002.09405.
- Pfaff et al., *Learning Mesh-Based Simulation with Graph Networks*, 2020 — arXiv:2010.03409.
- Rossi et al., *Temporal Graph Networks…*, 2020 — arXiv:2006.10637.
- Mei & Eisner, *The Neural Hawkes Process*, 2016 — arXiv:1612.09328.
- Zuo et al., *Transformer Hawkes Process*, 2020 — arXiv:2002.09291.
- Okawa et al., *Dynamic Hawkes Processes…*, 2021 — arXiv:2105.11152.
- Yu et al., *Heterogeneous Graph Representation Learning with Relation Awareness* (R-HGNN), 2021 — arXiv:2105.11122.
- Shen et al., *Beyond Redundancy: …Multiplex Graph Structure Learning* (InfoMGF), 2024 — arXiv:2409.17386.
- Ke et al., *Rethinking Multi-view Representation Learning via Distilled Disentangling*, 2024 — arXiv:2403.10897.
- Sharma et al., *Representation Learning in Continuous-Time Dynamic Signed Networks* (SEMBA), 2022 — arXiv:2207.03408.
- **Thesis-adjacent prior art:** Shu et al., *DeXposure-FM*, 2026 — arXiv:2602.03981; Murjani, *Zero-Copy Semantic Contagion*, 2026 — arXiv:2606.05733.

**EO foundation models (block C)**
- Jakubik et al., *Foundation Models for Generalist Geospatial AI* (Prithvi), 2023 — arXiv:2310.18660.
- Szwarcman et al., *Prithvi-EO-2.0*, 2024 — arXiv:2412.02732.
- Jakubik et al., *TerraMind*, 2025 — arXiv:2504.11171; Blumenstiel et al., *TerraMesh*, 2025 — arXiv:2504.11172.
- Cong et al., *SatMAE*, 2022 — arXiv:2207.08051.
- Tseng et al., *Presto*, 2023 — arXiv:2304.14065.
- Xiong et al., *DOFA*, 2024 — arXiv:2403.15356.
- Astruc et al., *AnySat*, 2024 — arXiv:2412.14123.
- Tseng et al., *Galileo*, 2025 — arXiv:2502.09356.
- Wang et al., *Copernicus-FM*, 2025 — arXiv:2503.11849.
- Hong et al., *SpectralGPT*, 2023 — arXiv:2311.07113; *SpectralEarth*, 2024 — arXiv:2408.08447.
- Czerkawski et al., *Major TOM embeddings*, 2024 — arXiv:2412.05600.
- Simumba et al., *GEO-Bench-2*, 2025 — arXiv:2511.15658; Corley et al., *No One Knows the SOTA in GeoFMs*, 2026 — arXiv:2605.12678.
- EarthMind, 2025 — arXiv:2506.01667.
- ESA Digital Twin Earth programme; ESA Φ-lab "Talking to Earth"; 2025/2026 ESA–NASA Workshops on AI Foundation Models for EO (agentic AI framing).

> **Uncertainty flags:** licences/HF IDs marked "(verify)" should be re-checked against the live model card before quoting in an ESA proposal. Quant-fund internal methods are *secret* — A.1 claims about specific funds are reputational (trade-press) not methodological. The two 2026 "thesis-adjacent" arXiv IDs were retrieved via Hugging Face paper search; confirm they resolve on arXiv before citing in a formal document.
