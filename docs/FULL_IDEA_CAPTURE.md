# Ash Nazg — The Full Idea (complete, exhaustive capture)

Reconstructed from an EXHAUSTIVE read of the entire original session transcript (`6ed87ddc-…jsonl`,
5,207 lines, 2026-06-15 → 2026-06-24), every memory file, and the repo docs. This is the COMPLETE idea
as the user actually stated it — written to be the antidote to summaries that kept dropping core concepts
(the **reverse-snowball lead-gen** mechanism and the **Mastrobuoni Cosa Nostra paper** were discussed in
detail and repeatedly omitted; both are restored to the center here). Nothing intentionally left out.
Short verbatim user quotes are used throughout so the intent is unambiguous.

Coverage note: the full transcript was paged/searched in five line-range passes (1–1100, 1100–2200,
2200–3300, 3300–4400, 4400–5207). Lines 1–~1118 are the *precursor* (a local model-stack build) that
becomes Ash Nazg; the OSINT/latent-space thesis runs from ~line 1145 to the end.

---

## 0. THE CORE THESIS (stated fully)

Build a **state-aware ingestion engine** that uses LLMs/models to ingest ANY heterogeneous source into
two coupled stores: (a) a **state-aware graph** (entities + how their state changes over time) and (b) a
**huge-dimensional vector latent space**. Then extract value via **use-case-specific FILTERS / DECODERS**
over that space + graph.

The crispest form (the user confirmed this exact read-back, transcript line 4942):

> **Encode** as much of the world as possible — heterogeneous past sources, *news AND everything else* —
> into **one latent space** (the JEPA-like injection/encoder layer). The encoder learns *how relationships
> occur* and how entities **move** over time. Predicting the **next latent state** = "what could happen."
> **THEN design decoders** on top — each decoder is a task (leads, causality, "who's the customer,"
> portfolio impact). **"First it's getting encoded, then you design your own decoders."**

Two hard qualifiers the user hammered repeatedly:
- **The prediction is NOT event occurrence / "what news event trends next."** That is the *explicitly
  rejected* goal. (Line 4869: *"What does predicting Trump actually fucking mean? … Trump is always on the
  news. That's not the causality part. We want to see the closeness… how a localized cluster gets economic
  ripples."* Line 4912: *"all you're going to predict is what's gonna be trending in the news next day. We
  don't want to predict that."*)
- It is **closeness/structure-driven**: a shock ripples through the structural-closeness graph and reaches
  a *specific localized cluster*; you score the **incoming cross-cluster ripple arriving at the local
  node**, excluding self-excitation/background popularity.

Supporting framing the user stated:
- **"The reason we do closeness is to FIND CAUSALITY."** Causality is the product, not a liability.
- **The customer "only signals what they want"** → don't build the narrow thing they asked for; build the
  powerful GENERAL engine and expose the thin slice as a filter. (Line 1519: *"the customer does not know
  what they want… they only know sort of a signal."*)
- **The differentiated ingestion mechanisms per data type ARE the sellable product** (the "rings/Nazgûl"
  reframed = ingestion mechanisms). Line 1224: *"different things would need different kind of ingestion
  mechanisms, and we can sell those ingestion mechanisms."*

---

## 1. THE SPINE — Mastrobuoni Cosa Nostra paper + Reverse Snowball (the most-dropped concept)

Origin: the user (an ESA Prime technical lead / aerospace systems engineer) **won a hackathon** where a
company wanted "look at news → tell clients how it affects their portfolio." A long Gemini chat (pasted at
transcript line 1364) crystallized the design around **Mastrobuoni's Cosa Nostra network paper**
("The Value of Connections," Economic Journal 2015). The user mines Gemini "for **signals, not the
broadcast**" — *"remember Gemini is retarded."*

**The paper (role = empirical grounding of the whole method):**
- 1960s Cosa Nostra reconstructed by the Federal Bureau of Narcotics via **snowball sampling**.
- It's a **small-world network, average path length ~3.7 hops** → real networks are navigable/recoverable
  in very few hops, which is *why* reverse-snowball from a seed works.
- Centrality measures structure the analysis; finding: **+1 SD closeness centrality → +¼ to ¾ SD economic
  status**.
- The **alias problem** ("Joe Bananas" / "Bonventre" = one node, Joseph Bonanno) = **entity resolution is
  load-bearing**; get it wrong and it pollutes all centrality math.
- Mathematically models snowball sampling as a **Markov chain**: adjacency matrix **A** → transition
  matrix **T**.

**Snowball (the cops):** start from a known seed → follow its links → newly found nodes become next seeds
→ the map grows like a snowball.

**REVERSE snowball (us / the operator) — the lead-gen mechanism:** you control the matrix, so flip it —
start at the CORE and roll OUTWARD. **Seed = a client's KNOWN-GOOD accounts → expand through their
transaction/supply/structure graph + the vicinity maps → surface hidden, structurally-similar, high-value
nodes flying under the radar = the LEADS.** This is a **DECODER on the latent space**, and it is
closeness-driven = the *right* kind of prediction (vs the event-forecasting drift). **Status: NOT built**
— the vicinity maps (KNN over the two embedding maps) are the substrate it would run on; the
seed→expand→rank algorithm itself was never written.

**The "boring proper name" correction (line 1582):** "reverse snowball isn't a magic inverted algorithm —
it has a boring proper name: **Personalized PageRank / Random Walk with Restart (RWR)**" = iterated `T·r`
(a GraphBLAS matrix-vector product). Caveats the user accepted: snowball/seed-based exploration **biases
centrality toward hubs and the seed's own neighborhood** (the Mastrobuoni Markov model exists to correct
exactly that bias); and **proximity ≠ similarity** — "close to my clients" (RWR/PPR proximity) ≠ "looks
like my clients" (structural similarity / role equivalence via graph embeddings). Proximity = matrix-vector
on T; similarity = HNSW vector index.

**Centrality → use-case mapping (memorize this; it kept getting dropped):**
- **Eigenvector centrality** = prestige / network wealth / influence → **high-value lead-gen** (Siemens,
  bank).
- **Closeness centrality + path length** = how many steps/days a news shock takes to reach a portfolio
  asset → **news-shock propagation / portfolio risk** (investment firm).
- **Betweenness centrality** = bottleneck / single-point-of-failure / bridge risk.
- **Adjacency A + Transition T matrices** = the math; **Markov / `T^k` shock-propagation simulations**;
  bounded by corporate anchor data (SEC filings, bills of lading, shared board members/institutional
  investors, patents, earnings transcripts, news).

**The cascade example (the product in one picture):** "Taiwan chip fab halts (cyberattack)" → **k=1** chip
suppliers hit → **k=2** auto/medical (e.g. Siemens) feel the squeeze → **k=3** banks funding them face
risk. Closeness = the structural distance from an asset to the shock.

**★ The load-bearing user insight — centrality is EMERGENT and FREE (lines 1486–1490):** *"as we gather
news… the closeness and eigenvectors and betweenness, it just automatically gives you where you should
look. The snowball effect… that already happens. It's just the fetching of data that is the important
part."* ⇒ **Do NOT build a centrality module** (FalkorDB/GraphBLAS gives it natively); **the hard,
important, valuable part is the INGESTION/FETCH engine**, powered by models, well-written and general.

**★ The recurring user question — "won't the reverse-snowball eventually MAKE the causality itself?"
(lines 2223, recurs):** Answer is **half-right**. TRUE: more data → RWR/PageRank converges to a stationary
distribution; that converged influence/closeness structure **IS the cheap, scalable candidate-index of
which pairs to causal-test** — so we never brute-force discovery on all N² pairs (his instinct kills that
correctly). MISSES: the snowball converges to **association/influence structure, NOT causal direction** —
RWR/centrality/`T^k` are pure functions of topology+weight, BLIND to direction (A→B ≡ B→A to a random
walk), blind to confounding (hidden C→both shows up as a fat A–B edge), and they get **WORSE with volume**
(a spurious co-reported edge seen 1M× becomes a *confident* spurious edge — popularity bias). Resolution:
causality isn't *manufactured* by the snowball; it's what **SURVIVES a directional test** on the
candidates the snowball surfaces. ⇒ **Two layers: snowball = candidate-generator; a directional test
(Granger/PCMCI/do-calculus) = causal certifier.** He's more right than he thinks IFF the edges are already
causal-grade (directed/timestamped/confounder-checked).

---

## 2. THE THREE COMMERCIAL USE CASES (hackathon → product) + the bank-loan idea

The user insists these are **one engine + thin per-customer decoders**, NOT separate products, because the
fields are correlated and "in the same vicinity / same latent space" (line 4280):
- **Siemens Healthineers** — high-value medical lead-gen (eigenvector centrality; reverse-snowball from
  known-good accounts → self-updating leaderboard of high-value targets with structural "why" + provenance).
- **Corporate bank (the immediate pitch)** — B2B lead-gen + de-risking: reverse-snowball over company
  registrations/patents/shipping/news; **flag a mid-sized firm the moment its network density spikes**
  (growth signal = acquisition/loan target); de-risk = closeness/betweenness exposure of the loan book to
  a developing shock. The user wants to *"shove it into the bank's face"* and is writing the contact an
  email; explicit motive (line 4294): *"I want to make this bank my bitch so that they can give my money
  for the prism."* (Bank funding → feeds his PRISM project.)
- **Investment firm** — portfolio news-shock risk (closeness + `T^k`; "how many degrees from this shock to
  my assets").
- **Abicor Binzel** — welding-video extraction (vision/IMINT lane, already proven) = the broader
  go-to-market.

**The loan-as-shock idea (line 4449):** the bank's own billion-dollar loan IS a shock you can model —
inject capital at a borrower → γ shows the downstream ripple of who benefits → "zero new code."

The user's bigger ambition: not portfolio-viewers — **"Jane Street level — understand what will happen
next"** — but with a broad horizon and honest bounds (*"we're not Jane Street"*).

---

## 3. THE AI INGESTION LENS (why LLMs) + differentiated ingestion = the edge

~80% of corporate data is unstructured text. The model lens does **NER + relation extraction** → auto-builds
the knowledge graph / adjacency matrix ("ASML --supplies--> Intel"). Run millions of times = an automated
army of analysts. **Differentiated ingestion per data type = the edge** (line 1818: *"the ingestion
pipelines for different kinds of data need to be different. That's where you read the papers… go to
arXiv… how the data ingestion was done — that gives you the edge."*). Validated by real deployed systems:
**ODKE+** (9M pages, 98.8% precision), **Graphiti** (bitemporal KG running *on FalkorDB*), **FinReflectKG**
(all S&P 100 10-Ks), **AuditFlow** (symbolic verification; removing it drops accuracy 82%→18%).

---

## 4. ENTITY RESOLUTION = SOFT VICINITY, NOT HARD-MERGE

The alias problem (Siemens AG vs Healthineers vs shells; Joe Bananas = Bonanno) pollutes centrality math
if wrong. **Resolution (line 2900):** *"you don't actually need to merge them. If they lie in the same
vicinity… if the behavioral fingerprint is the same, you can just recognize them because they lie on the
same area."* So: **DON'T destructively merge.** Embed every entity → same/related entities cluster in the
same VICINITY → recognized by nearest-neighbor; both nodes kept (non-destructive → preserves
provenance/PROV-O, dodges the over-merge failure mode where one false edge collapses a giant component).

**TWO maps (latent spaces):**
- **(a) Name/meaning embedding** — "Trump" ≈ "Donald Trump" by words (Qwen3-Embedding).
- **(b) Behavioral / structural fingerprint** — same neighbors / event-patterns / timing; catches matches
  spelling MISSES ("Acme Corp" ≈ "Acme Corporation" by *behavior*, not letters) and is **harder to fake**
  and **OOD-PROOF** (computed from our observed data, not model memory).

Causality/centrality then operate on **clusters/vicinities** → "Trump / Donald Trump / President Trump" =
one signal, robust without a perfect merge. Fusion (news ⨝ SpiderFoot) also connects by vicinity, not
merge. This non-destructive vicinity idea is what **unlocks multi-source fusion**, OOD robustness, AND the
verification strategy (§5). Verified live: the duck-test demos showed Trump variants clustering tightly
(name map) and Letitia James / Keith Ellison / DOJ / Tim Walz clustering (behavior map).

A later **LLM-adjudicated** resolver (`resolve_entities`, Gemma on :8081) writes non-destructive `SAME_AS`
edges + a `canonical` id for *exact-name* clusters (proven: kept "ai" product vs person apart) — but
covered only ~4% of entities and is Gemma-bound/slow.

---

## 5. PROVENANCE / AUDIT (PROV-O + Palantir) = the self-auditing truth engine; THE EDGE = self-verifying trust

- **PROV-O** lineage on every node/edge (Entity / Activity / Agent; `wasGeneratedBy` / `wasDerivedFrom` /
  `wasAttributedTo` / `used`) → "why was this flagged? prove it," instant rollback of bad/hallucinated
  inputs, breaks the AI-reading-its-own-output feedback loop, enterprise/regulatory audit → a **self-auditing
  truth engine.** (User wanted PROV-O explicitly in, from the Gemini chat onward.)
- **Palantir Ontology = the design target** (user pointed at two long ChatGPT-researched MD files,
  line 3215, *"PROV-O is good but not what you want"*). Distilled: semantic nouns (Object/Property/Link/
  Object-Set/Interface) + a **kinetic ACTION layer** = every change is a **governed, logged transaction**;
  **actions are the ONLY write path** → audit-grade. LLM proposes `candidate` patches → validators →
  commit; **never source-of-truth, never raw writes**. Bitemporal (valid-time vs transaction-time),
  claims-not-bare-facts, **structured trust labels (A1…E1) not fake confidence scalars**, writeback
  separation (never overwrite the source). Our edge over Palantir = the **EPISTEMIC layer** (claims +
  evidence + trust + "what did we believe on date X") for science/ESA. The action+audit layer = highest
  ROI, smallest code, and the ESA-defensibility piece — **but it was NOT built.**
- **★★ THE EDGE = SELF-VERIFYING TRUST AT SCALE (line 3280).** User: *"no one will check each action line
  by line — you need another agent to verify those, maybe Gemma."* Then the sharpening: a raw audit log
  nobody reads is **theater**; logging is NOT the edge. The edge = **every proposed change checked by an
  independent verifier, local/cheap, humans adjudicate ONLY the flagged exceptions (approve-by-exception)**
  → Palantir-grade defensibility WITHOUT an analyst army, cheaper + more trustworthy than cloud-LLM pipelines.
  Action layer = **PROPOSE → VERIFY → COMMIT/FLAG.**
- **★★ THE DUCK TEST / verifier cascade (line 3300).** User: *"if it quacks like a duck, walks like a duck,
  even if it doesn't look like a duck, it IS a duck — behavioral patterns clump together in the embedding
  space. That is what I want."* So the PRIMARY verifier = the **embedding space we already built** (name +
  behavior maps): a legit fact clumps with its peers; a wrong/misclassified one is an OUTLIER → "does it
  fit its crowd?" = near-free FalkorDB vector distance. **Honest blind spot:** the duck test answers "is it
  TYPICAL?" not "is it TRUE?" — a plausible fabrication that fits the pattern passes ("fake TSMC supplies
  Apple" looks duck-perfect) → MUST be paired with the free grounding check. **The cascade (cheap → expensive,
  each rung discards the easy cases):**
  1. **Grounding-to-source** [free; catches lies — does the source text actually say it?]
  2. **Duck-test embedding-consistency** [cheap; the workhorse; catches the weird/wrong/misclassified]
  3. **Gemma grounded ENTAILMENT** [outliers only; judges against the cited evidence span, NOT against the
     model's priors — LLMs rubber-stamp plausible-but-wrong claims]
  4. **Human** [genuinely ambiguous; delivered as a digest: "here's what changed, here are the N flagged"]
  - Optional consensus across 2–3 models = confidence. Roles: **GLiNER extracts · embedding space + Gemma
    verify · plain code grounds/validates · human adjudicates exceptions.**

---

## 6. THE RELIABILITY / EXTRACTION CONTRACT (LLMs are non-deterministic)

User's worry (line 1725): *"I don't trust an LLM to give me the causal chain — LLMs are non-deterministic;
the Chinese LLM could give me a different story."* Fix: **don't make the LLM deterministic (impossible);
make the SYSTEM deterministic around it. LLM PROPOSES; deterministic code GROUNDS / FILTERS / VERIFIES;
never trust a single call.** Layers:
1. Grammar / JSON-schema-constrained output → valid triples only.
2. **Every triple carries the exact source span/offsets; code verifies the span exists & contains the
   entities — "NO quote, NO fact"** (extractive not generative → kills hallucination).
3. **Split STATED vs INFERRED** — stated atoms = high-confidence grounded facts; causal/derived links =
   separate `inferred` edges, lower confidence + own provenance.
4. **Consensus = confidence** — run N times / across 2–3 models (incl. a Chinese model), keep agreeing
   triples, disagreement → low-confidence → drop/review (non-determinism becomes the confidence estimator;
   self-consistency).
5. Deterministic validators (entity-type rules, cross-ref vs structured registries, sanity checks).
6. PROV-O + confidence + validation-status on every fact → auditable & rollback-able. Honest bound: not
   100% determinism — **bounded, auditable, revisable correctness.**

---

## 7. CAUSALITY IS THE PRODUCT — "PageRank is the wrong tool" 5-layer replacement

Closeness exists to FIND causality (line 1744: *"the reason why we do closeness is to find causality, are
we not? Keep the full architecture in mind — you tend to forget the goal."*). LLMs "generate plausible
causal links from prior knowledge rather than evidence" → **causality is ESTABLISHED, not trusted.**

**"PageRank is the wrong tool" (line 2278):** *"we are giving too much credit to PageRank, Google also
ditched it for the same problem… research this properly."* Google moved off pure PageRank → learned
ranking (RankBrain 2015, BERT 2019) + anti-spam (Panda/Penguin) because static link-popularity is gameable
and conflates popularity with authority. Four parallel research agents CONVERGED: **never run a popularity
metric on a raw association graph; influence is a PIPELINE, not a metric.** Backbone citation:
**Dablander & Hinne 2019, "Node centrality measures are a poor substitute for causal inference"** (Sci Rep)
— centrality-on-association ≈ random agreement with the true causal effect.

**The 5-layer replacement stack (each layer strips one lie before the next runs):**
1. **TRUST** — TrustRank-style source-trust propagated over the PROV-O graph → per-edge confidence; kills
   adversarial narrative-injection + NER-hallucination edges first (on an LLM/NER graph, observed
   centrality is *corrupted by construction*).
2. **EDGE-CLEANING (direct vs indirect)** — strip transitive + common-cause inflation BEFORE propagation:
   **sparse PRECISION matrix / nodewise lasso** (Meinshausen–Bühlmann 2006; glasso 2008) + **SPIEC-EASI**
   sparse+low-rank to subtract a hidden C→{A,B}. Snapshot-only fallback = **RENDOR** reverse-diffusion
   (GraphBLAS-native) or **iDIRECT**. **Katz/PageRank/Bonacich `(I−αA)⁻¹` = the ANTI-PATTERN** — they SUM
   indirect paths = the exact inflation to remove; run them only AFTER cleaning, never as the cleaner.
3. **CAUSAL ORIENTATION / VALIDATION** — CI-based pruning + orientation: **PCMCI+/LPCMCI** (latent-confounder
   aware) on time-series; partial correlation IS the Gaussian CI test (so cleaning(2) and causal discovery
   are the same machinery). **Granger** for time asymmetry. Output = CPDAG/PAG. **NOTEARS/DYNOTEARS = candidate-
   gen only** (variance-leakage artifact). **PC/FCI** for structure.
4. **PROPAGATION (replace `T^k`)** — **Hawkes self-exciting point processes**: learn a directed,
   time-decayed excitation matrix from timestamped events (sparse Granger-Hawkes ADM4 / Topological-Hawkes)
   = a data-estimated influence operator; forecast "what fires next & when." (**arXiv:2606.05733
   "Zero-Copy Semantic Contagion"** = a near-exact Rust+Python prototype of this engine: FNSPID news →
   neural-Hawkes → cross-ticker moves.) Caveat: Hawkes excitation = Granger precedence, NOT interventional
   causality; neural TPPs FAIL long-horizon (HoTPP benchmark) → always check vs persistence/moving-avg.
5. **INFLUENCE SCORING (on the cleaned causal graph only)** — **dynamics-aware centrality** (Liu 2016,
   `Σ(βA)ᵗ·s` from a shock seed = same GraphBLAS kernel as PageRank but the RIGHT operator + tunable rate
   β; k-shell/coreness Kitsak 2010 as a cheap pre-filter; **non-backtracking centrality** Martin–Zhang–
   Newman 2014 instead of eigenvector which LOCALIZES onto hubs) AND/OR **intervention-based causal
   centrality** (aggregated reachable ACE / do-calculus path strength), reporting INTERVALS where edges
   stay unoriented. Control-theory reminders: **driver nodes are usually NOT hubs** (Liu–Slotine–Barabási
   2011); **superblocker ≠ superspreader** (Radicchi–Castellano 2017). Discipline: **post-selection trap**
   — never discover the graph AND estimate effects on the SAME data; split it.

**Pearl's ladder** runs through it: RWR/centrality live on rung-1 (association); the directional test +
SCM/do-calculus climb to rung-2/3 (intervention, counterfactual — "what if Taiwan fab halts").

**★ BINDING CONSTRAINT (the real reorder, line 2353):** layers 2–5 ALL need **per-entity TIME-SERIES /
timestamped event streams**, not a static snapshot (only RENDOR/iDIRECT work snapshot-only). ⇒
**Accumulating timestamped events at volume (the GDELT firehose) is NOT a "later" step — it's the
PREREQUISITE** that unlocks every cleaning/causal/propagation layer. Without time you cannot orient an
edge or fit a Hawkes kernel.

---

## 8. THE LATENT SPACE + JEPA = the encoder → decoders ANCHOR

The two maps ARE latent spaces. **JEPA's role = the signal→latent INJECTION/ENCODER** that maps incoming
multi-source signals into a latent space *richer than raw / hand-collected features*, and (its predictor
half) predicts the **next latent state** = where an entity MOVES (trajectory) = "what could happen"
(anticipation; **the prediction RESIDUAL is the anticipation signal — track it, don't just minimize it**).

**★★★ THE ANCHOR (line 3602, the user frustrated at drift):** *"we are trying to make a JEPA-like model —
follow the proper ideology, get all the models, do proper research, don't be a reader, there's no anchor
to your idiocy."*

**★ THE REFINEMENT (line 3623):** *"the whole system is NOT JEPA — the injection system would be JEPA
because it maps to a latent layer; maybe it brings better signals than the raw signals you're trying to
get… but we still need the provenance part… make it, test it out, and see what works."* So:
- **JEPA is ONE component, NOT the whole system.** It is **co-equal** with — not above — the **provenance/
  airlock** (mandatory; JEPA does NOT replace provenance — the user insisted), the **behavioral fingerprint
  / maps**, the **graph**, and the **causal layer** (Granger/PCMCI/Hawkes operate OVER the latents).
- **EMPIRICAL DISCIPLINE:** do NOT assume JEPA-latents beat raw signals — build a small version + MEASURE
  on a concrete task. "Make it, test it, see what works."

**JEPA on non-vision data is real (user, agent-verified — agent had wrongly called JEPA vision-only):**
TS-JEPA (2509.25449), T-JEPA (tabular 2410.05016 / trajectory 2406.12913), Graph-JEPA (2309.16014) +
node-level (2502.01684), **MTS-JEPA (2602.04643) = JEPA for early-warning/ANTICIPATION (our exact goal)**,
**LeJEPA (2511.08544) = isotropic-Gaussian SIGReg collapse fix (~50 LOC, NO fragile EMA)**, **LeWorldModel
(2603.19312) = next-embedding prediction.** Verdict: our use (predict entity TRAJECTORY in latent space on
a sparse/irregular/heterogeneous temporal graph) is **composable-but-unpublished** ("Temporal-Graph-JEPA").
HF check (line 3737): every JEPA on the Hub is modality-locked (image/video/MRI/EEG/robot/BERT); none speak
our input space; **no graph/entity-state JEPA exists** → reuse the *code/recipe*, not weights.

**Implementation recipe (in `jepa-design-reference.md`):** per-entity state `s_e(t)=W_in·[LN(name) ⊕
LN(behav)]`; encoder = temporal-neighborhood GNN (AdjFuse for irregular Δt + relation-type edge embeddings);
predictor = narrow conditional transformer (+ V-JEPA2-AC action token for intervention queries); target =
the entity's OWN future state, **LayerNorm'd before the loss**; loss = **smooth-L1 latent + λ·SIGReg**
(LeJEPA, no EMA). **Phase 0 = build the encoder NOW** on existing 2560-dim vectors (within-snapshot proxy
target until timelines accrue); it must EARN its place by beating raw signals. Traps: representation
collapse on sparse/heterogeneous data (Tabular-T-JEPA proved EMA+stop-grad insufficient → use SIGReg);
JEPA's "discard-the-unpredictable" bias often discards the precursor signal we want (MTS-JEPA multi-scale
fix; track residuals; smooth-L1 not L2). Run as a **PyTorch sidecar**, like Qwen/Gemma. **STATUS: the JEPA
encoder was NEVER BUILT** — the two maps are STATIC Qwen embeddings (encode "what is," not "what could
happen").

---

## 9. ARCHITECTURE DECISIONS & CORRECTIONS (chronological, user-made)

- **(2026-06-15→20, precursor) Local model stack on M4 Pro Mac mini:** best TTS/STT; **DiffusionGemma**
  fixation (*"I said Diffusion Gemma, I don't care what you say"* — later relented, CPU-bound); **TurboQuant
  is a KV-cache quant = wrong lever for speech**; run on GPU; **Gemma 4 12B** the workhorse; add
  **Cosmos-Reason2-8B, LocateAnything-3B, SAM 3.1, YOLOv26**. The pivot (line 930): *"desktop agent plus
  robot plus everything in the middle, like **one app to rule them all**, with API endpoints for coding
  agents."* (line 1070): *"cross-model app that can **see it all and build Ontologies and Embeddings and
  map the whole world for extractable results**"*; target **Mac + Windows + Linux**.
- **(06-20) Project named "Ash Nazg"** (line 1145) — open-source OSINT intelligence-orchestration platform,
  *"what Palantir Gotham does for the cost of API calls."* Tolkien lore (rings/Nazgûl) = **cosmetic, applied
  last** (line 1216: *"that's all bullshit… build the actual thing first"*). The v2 docs were
  "over-engineered bullshit."
- **(06-20) FULL RUST REWRITE** — entire system in Rust (collectors included); Python FastAPI code =
  reference only. **Open local models ONLY, NOT Gemini.** **Build is user-directed:** *"I tell you what to
  build, don't use your own brain / don't propose architecture."*
- **(06-21) STORE war:** REJECTED **Postgres** (*"another server is a hassle"* / *"I would not give Postgres
  to my enemy"*) → briefly **SQLite** (single file) → **REJECTED Kùzu** (archived/forked → LadybugDB) →
  **FalkorDB chosen** (Redis-module graph on a GraphBLAS sparse-matrix engine → centrality/`A`/`T`/Markov
  = NATIVE matrix math, not a module to build; + HNSW vectors in the same engine; ~100× faster deep
  multi-hop than Neo4j; SSPLv1, source-available). Runs as its own container on **:6380**.
- **(06-21) The WEAVER** (background LLM loop): *"embed LLMs into the thing for live telemetry — it works in
  the BG seeing and expanding the graph on its own, calling appropriate tools for different ingestion."*
- **(06-22) Model layer = pluggable ROUTER, model-agnostic.** **Model TIERING:** bulk extraction = fast
  NON-reasoning model w/ strict JSON (no CoT tax, runs millions of times); hard tier (prediction / multi-hop
  reasoning) = **Nemotron-3-Ultra-550B-A55B** (Mamba-Transformer hybrid MoE, 1M ctx) called sparingly
  (it's a reasoning model — won't suppress chain-of-thought on build.nvidia.com → burns tokens). Coding =
  **GLM 5.2**; embed/rerank/vision = nvidia-build.
- **(06-22) Pure ONNX-in-Rust** (*"onnx in rust, keep it pure"*) → **gline-rs + ort** (CoreML on Mac;
  cuda/tensorrt on PC/Linux) → GLiNER NER + relation extraction in-process, span-native (= the grounding
  gate). KEY FINDING: zero-shot relations are NOISY → relations are **low-trust CANDIDATES** for the causal
  layer to certify/kill, never facts. "The noise is the point."
- **(06-22 PRODUCT PHILOSOPHY):** *"the customer doesn't know what they want… build the powerful GENERAL
  engine, expose the slice they asked for as a thin filter."* So NOT "portfolio risk for the investment
  firm" → the general news→graph→prediction engine; portfolio-impact is one filter.
- **(06-23) ER = soft vicinity not hard-merge** (§4). **(06-23) Two latent maps built** (name 1024→2560;
  behavior 2560). **Dimension reasoning:** stay reasonable — **curse of dimensionality blurs near/far**;
  richness comes from a **stronger model OR a DIFFERENT signal (the behavioral fingerprint)**, NOT more
  dims of the same signal; **OOD argues for behavioral fingerprint + name+context embedding, NOT a bigger
  embedder** (even 8B never saw last-week's startup). User pushed ≥2560 → Qwen3-Embedding-4B; 8B = marginal.
- **(06-23) ESA/GSTP funding** (§13). **(06-23) Palantir ontology = design target** (§5).
- **(06-23) MCP-client = universal tool socket** (§10). **(06-23) Always-on / data-is-king** (§10).
- **(06-23) LLM-orchestrated enrichment WEAVER** (§10). **(06-23) Base-world vs signal-layer** (§10).
  **(06-23) WORLD = Semiconductors & AI** (chosen via AskUserQuestion). **(06-23) News is lagging** (§10).
- **(06-24) Bank multi-tenant + JAX optimizer layer** (§14). **(06-24) Dynamic Hawkes / γ drift +
  honest stocktake + the omission callout** (§15).
- **Self-healing pipelines / hot-reload (user "keep in mind," 06-22):** embed an LLM as a **SUPERVISOR over
  a FIXED vocabulary of safe recovery actions** (retry/backoff/fallback-slot/skip) + DATA-level config edits
  — NOT a live code-rewriter. Hot-reload in Rust = config/data hot-reload (the pragmatic 90%) + separate
  collector processes + **sandboxed WASM (wasmtime) / Rhai / Lua** for volatile LLM-editable parser logic
  — never risky native dylib reload.

---

## 10. DATA SOURCES & INGESTION STRATEGY

- **News first** (most data, most certifiable, free/streaming) → **GDELT bulk feed** (`data.gdeltproject.org`,
  NOT the rate-limited search API); **GLiNER-on-fetched-article-text** is the clean PRIMARY lane (user:
  *"sounds like a shitty model problem — why not use our local models?"*) over GDELT's own junky GKG entities
  ("los angeles"=person, "united states"=org); GKG = the fast/broad/junky lane.
- **News is NOT the only signal and NOT the base (line 3497):** *"the base world has to have other things
  in it. What really gets mentioned in the news?"*
- **★ BASE WORLD vs SIGNAL LAYER:** **(1) base world / substrate** = REFERENCE sources built in BULK
  (company registries / ALL companies, Wikidata, gov entity lists, econ-series catalogs, geography) —
  dense, includes entities news NEVER mentions, exists independent of events; **(2) signal / event layer**
  = news/social/filings/econ-points/policy = timestamped events that **light up** entities already in the
  substrate. All streams resolve to the SAME nodes via vicinity. **Bounded world** (Palantir warning: don't
  model the universe) = **WORLD = Semiconductors & AI** (fabs/fabless/equipment/EDA/AI labs); first loader =
  **Wikidata SPARQL**.
- **★ "EVERYTHING" vision (line 3478):** *"news is not just the thing we want — we want everything:
  LinkedIn posts, hiring policies, government policies, economic data… this is the intelligence I'm talking
  about."* Feasibility tiers: **(A) open goldmine first** — econ (FRED/World Bank/IMF time-series), gov/policy
  (Federal Register/EUR-Lex/central banks — dated events = causality FUEL), registries (GLEIF/OpenCorporates)
  + filings (SEC EDGAR), Wikidata; **(B) with care** — job postings (Greenhouse/Lever ATS = hiring intent),
  open social (Reddit/Bluesky/Mastodon); **(C) HARD/GATED — honest pushback: DON'T build ToS-breakers** —
  **LinkedIn scraping** violates ToS + is enforced (blocks/lawsuits, anti-ESA-defensibility); X/Twitter =
  paid API only; same as the **paywall stance** (don't circumvent access controls; use sanctioned API /
  licensed provider / alternative source — and the wanted signal is gettable from less-hostile sources).
- **SpiderFoot REFRAMED — FUSION (line 2869):** *"SpiderFoot is quite literally Ash Nazg as we need, but it
  can't be a separate unit — it has to be one of the data ingestion streams, like news; you never know where
  news ties in with what SpiderFoot finds."* News = discovery firehose (who's in play now); SpiderFoot's
  200+ sources = enrichment/deep-dig (seed→expand: given an entity, pull its infra/people/history/money).
  **The PRODUCT = the CROSS-LINKS between streams** (a company from a news headline ties into what its
  filings/infra revealed months ago). Port specific collectors as **~40-line Rust wrappers**; do NOT run
  its Python framework (our Rust core already IS that 8.2k-line framework). Studied at the end (Phase 0):
  SpiderFoot = an **event-driven pub/sub bus** (233 thin collector modules + 38 declarative YAML correlation
  rules) — **"that cascade IS the reverse-snowball, implemented as an event bus."** ADOPT its shape: event
  bus + thin pluggable collectors + declarative correlation rules; swap storage → FalkorDB; orchestrator →
  the LLM weaver; add provenance/airlock on writes.
- **★★ LLM-ORCHESTRATED ENRICHMENT WEAVER (line 3452)** = the enrichment brain. Seed (news entity) → **LLM
  ORCHESTRATOR** (model-agnostic: Gemma local OR ANY OpenAI-compatible API via key+base-URL) holding a
  **TOOL REGISTRY** of lookups → DECIDES which to fire, reads results, chases threads (reverse-snowball) to
  surface **HIDDEN SIGNALS** (cross-source JOINS: shared director/address/supplier a registry/filing reveals
  that the news didn't) → hands findings to the ingestion/provenance agent (**NEVER writes directly**) →
  **AIRLOCK** (grounded + duck-test verified + provenance-stamped → committed). **GUARDRAILS:** (1) **LEASH**
  — budget/depth per seed, deep-dive only on entities that matter (high-mention/flagged/watchlist); (2)
  **RELEVANCE-GATED expansion** — check vicinity/fit before chasing a thread → stops the snowball wandering
  into noise; (3) **AIRLOCK** — orchestrator PROPOSES, verify+provenance DISPOSES → even an autonomous
  crawler can't poison the graph.
- **★★ NEWS IS LAGGING — the leading edge (line 3528):** news must NOT be the heartbeat — it's ONE lagging,
  context-rich input. The FORWARD edge = **(1) CAUSALITY converts lag→lead** (a learned "event A → effect B
  after Δt" means observing A predicts B *before* it happens — the cause is still ahead of the effect; THIS
  is why causality is the product, not classification); **(2) genuinely LIVE/LEADING streams (priority over
  more news):** market & economic data (move first), primary sources the instant they post (EDGAR filings,
  regulatory dockets, patents, central-bank releases — LEAD the news *about* them), alt-data (job postings).
  **DRIFT:** relationships change → continuously RE-ESTIMATE the causal structure (one-shot model goes stale).
- **MARKET/ECON DATA: do NOT ingest raw** (user correction) → flow through a **TIME-SERIES MODEL** (Mamba/
  SSM, or TS foundation models TimesFM/Chronos/Kronos) → forecasts + regime/anomaly flags + the LINK to
  events. Graph stores entity+links+DERIVED signals; raw series lives in the numeric lane keyed to entity on
  a shared clock.
- **PREDICTION MARKETS (Polymarket / Kalshi="cali") = a flawed LEADING SIGNAL, NOT a benchmark** (user
  correction): they price P(future event) → forward-looking, BUT thin liquidity / manipulable / longshot
  bias / ambiguous resolution → track as a noisy signal + model WHEN they're wrong (that's its own signal);
  **the REAL benchmark = REALIZED OUTCOMES.** Wire in via the MCP socket.
- **MCP-CLIENT = the universal tool socket (line 3543)** that resolves the scraper/legal issue: Ash Nazg
  becomes an MCP client; the orchestrator's tool registry = whatever MCP servers the operator plugs in
  (incl. sources we'd never ship). "Supporting an open protocol ≠ shipping a ToS-breaker." New source = new
  MCP server, zero core changes.
- **EXTRACTION = DIVISION OF LABOR (answer to "do we use the LLM?"):** LLM ORCHESTRATES (picks tool + args
  — the only "thinking" step; pluggable, user's model/key/URL, NOT hardcoded Gemma). Structured JSON → parse
  DIRECTLY (no LLM, cheap); unstructured text → GLiNER (LLM only for hard bits). EMBEDDINGS ≠ extraction —
  they're RESOLUTION. All through the airlock.

---

## 11. MODELS & TOOLING (all local where possible)

- **Extraction:** GLiNER / GLiNER2 (`fastino/gliner2-large-v1`; `onnx-community/gliner-multitask-large-v0.5`
  via gline-rs/ort) — span-native NER+relation, cheaper/more-deterministic than an LLM; **German:
  GLiNER2-multi `fastino/gliner2-multi-v1` (2507.18546) + `EmergentMethods/gliner_medium_news`.**
- **Embeddings:** **Qwen3-Embedding** (rejected `embeddinggemma` as "shitty"/Gemma-gated; user pushed ≥2560
  → 4B/2560-dim; 0.6B=1024 for firehose, 8B=4096 marginal). German fallback: `ibm-granite/
  granite-embedding-278m-multilingual` (GGUF). Visual/IMINT: Qwen3-VL-Embedding-2B/8B. `bge-m3` fallback.
  **OOD fix = name+context embedding + behavioral fingerprint, NOT a bigger embedder.**
- **Reasoning / long-context:** **Nemotron-3-Ultra-550B-A55B** (Mamba-hybrid MoE, 1M ctx; the fallback for
  huge-document extraction, via nvidia-build MCP). Local LLM brain: **Gemma 4 12B** (verifier/adjudicator).
  Coding: **GLM 5.2** (glm MCP).
- **Time-series:** Mamba/SSM; `amazon/chronos-2`, `google/timesfm-2.5-200m`, **`NeoQuasar/Kronos-base`
  (finance)**, `theforecastingcompany/t0-alpha`.
- **Vision/IMINT:** Cosmos-Reason2-8B, LocateAnything-3B, SAM 3.1, YOLOv26 (the Belegost/Dwar imagery lane).
- **Causal/optimizer layer:** PCMCI/Granger; Dynamic Hawkes (PyTorch sidecar, torch+MPS); **JAX** for the
  optimizer/filter/meta layer.
- **Datasets:** `thagen/CausalNewsCorpus` (extraction F1, benchmarkable now); **FNSPID** (~15.7M financial
  news ↔ prices, for the prediction backtest); CC-News / MediaCloud / FNSPID as alternative news sources.
- **Discovery:** use the **HF MCP + arXiv MCP** routinely (*"models you don't know about get dropped on HF"*).
- **Reference:** **Dwarkesh Patel podcast** (Soumith Chintala / PyTorch → Jane Street) and Jane Street's
  *Signals & Threads* "Finding Signal in the Noise" — for the real mathematics, not the broadcast;
  **López de Prado, *Advances in Financial ML*** = the validation backbone; NVIDIA quant-signal-discovery
  blueprint exists ("if everyone has it, no one has it" — our signal is the graph+news).

---

## 12. BENCHMARKING (the user's key methodological constraint)

Can't validate on LIVE news (effect not yet materialized) NOR on TOO-OLD news (LLM training leakage). →
**window = [LLM-training-cutoff, now − effect-horizon]**: events post-cutoff (no memorization) but old
enough that the effect played out (ground truth exists). Protocol: (1) **point-in-time replay** via the
bitemporal graph (feed only as-of-T data → no lookahead = purged/walk-forward CV); (2) **ground truth =
realized market move** of named entities (Kronos/TimesFM/price feed labels); (3) metrics — extraction =
**F1 on CausalNewsCorpus**, prediction = Rank-IC predicted-vs-realized + **deflated-Sharpe / FDR**;
(4) leakage controls — post- vs pre-cutoff perf gap = memorization probe; strip outcome sentences;
counterfactual/synthetic events. Phasing: extraction benchmark now → prediction backtest on post-cutoff
holdout later.

---

## 13. FUNDING / STRATEGY — ESA GSTP

**ESA will spend significant money on ontologies + knowledge/provenance tooling under GSTP** (General
Support Technology Programme). User's bet (line 3173): if Ash Nazg is "so solid no one can raise questions"
AND not safety-critical ("not costing human lives"), it's winnable. **Scoping insight:** it's ground-segment
/ decision-support, NOT flight-critical → dodges ECSS/flight-software man-rating; the bar drops to "rigorous
+ FULLY AUDITABLE." Be un-questionable NOT by claiming zero error (instant red flag) but by making every
fact **traceable-to-source + confidence-scored + candidate-vs-confirmed + revisable** — i.e. the
grounding-gate + LLM-proposes/code-verifies + PROV-O architecture already designed. ⇒ **provenance IS the
pitch**, audit-grade priority. Practical: GSTP is member-state money → needs a **national-delegation
sponsor**; the user's ESA/PRISM/ArianeGroup relationship is the door. Bank pitch: prospecting not credit
decision → out of BaFin / GDPR Art.22 scope. Jane Street discipline: signal-in-noise, interpretable-first,
multiple-testing correction.

---

## 14. (This session) THE BANK VERTICAL + the optimizer/filter layer

- **The bank 5-layer pitch (line 4039), tensors/scalars/wave-propagation framing:** L1 raw ingestion
  (bank internal + live news) → L2 LLM parser (entities/events, no classification) → **L3 Topological
  Ontology Engine = THE CORE:** separates **TENSORS (geometry of closeness — directional pathways)** vs
  **SCALARS (economic magnitude — $, rates, sentiment, different units)**; a **WAVE-PROPAGATION algorithm**
  multiplies scalar shocks against the structural tensor grid (units isolated in the scalar layer → no
  apples-to-oranges break) → L4 GNN compressor → **L5 = Gamma (γ) Lead-Generation Score** ("our physics
  engine detected an economic ripple through this business's cluster → prime loan target"). (This is the
  user's pitch framing of §1's structural-grid × economic-shocks.) Quant objection anticipated ("your L3 is
  just PageRank/graph diffusion") → reframe: trust-weighted, **causally-oriented** directed operator,
  unit-normalized scalar node signals, **stability = spectral radius / branching ratio < 1**.
- **Multi-tenant design (locked, line 4778):** add a **`tenant`** tag to every node/edge: `base` (global
  substrate) vs **`bank:hessen_<name>`** — **NEVER silently blended** (queries scope base-only / bank-only /
  join) **but the SAME latent space** so global causal ripples reach the bank's local firms. Bank ingestion
  (each tenant-stamped): Handelsregister/Unternehmensregister/Bundesanzeiger (customer universe), regional
  German news, Destatis/Bundesbank/ECB/Eurostat econ, SpiderFoot/OSINT via the MCP socket. Predictive trio:
  **DHP α-map** (what drives what) + **γ** (who's in a ripple's path = leads) + **per-tenant MOGFN filter**
  (which signals predict *this bank's* conversions = "who the customer should be").
- **Cross-source entity resolution (registry vs news vs OSINT vs internal → one canonical):** **LELA**
  (2601.05192, zero-shot LLM linking), **ComEM** (2405.16884), Universal KG Embeddings (2310.14899) +
  Similarity Flooding (2306.02622), Unsupervised Matching of Data and Text (2112.08776).
- **Bank internal data → graph:** **Relational Deep Learning / RelBench** (2312.04615, Fey/Leskovec —
  relational DB transactions/accounts/loans → temporal heterogeneous graph + GNN) + **nuFormer** (2507.23267
  — transformer on transaction streams → customer embeddings). Lead/customer-prediction refs: **CORE**
  (2310.12024, firm↔firm relation classification), **Startup-Success GraphRAG** (2408.09420), Stock2Vec.
- **Three customers, ONE latent space (line 4280):** portfolio-impact / bank leads / bioprotein-buyers are
  **one mechanism** (shock → causal ripple → which entities affected) → one engine + thin per-customer
  learned read-heads; data doesn't leak between customers; 3 customers = 3 labeled-outcome datasets to
  prove the core. User rejected "narrow to one vertical."
- **JAX optimizer/filter layer (line 4744, user loves JAX):** learned optimizers (**VeLO** 2211.09760 =
  infeasible; **Celo** 2501.12670 / **Celo2** 2602.19142 = the feasible "compute-diet" line; **μLO**
  2406.00153); **Multi-Objective GFlowNets / MOGFN** (2210.12765, Jain/Bengio — generate diverse
  Pareto-optimal candidates = which signal-combos fit each customer's objective; reuses the user's
  alloy-mogfn work) + GFN variants (Trajectory Balance, SubTB, Local Search, Expected Flow Networks);
  self-referential / online meta-learning (Metalearning Continual Learning Algorithms 2312.00276
  Irie/Schmidhuber; Live-Evo 2602.02369). **Gated on an outcome reward** ("did the prediction pan out").
  "RL/JAX is premature" only for the recursive self-improving real-time optimizer; training filters on
  customer outcomes is standard supervised representation learning, not premature.

---

## 15. ★ THE DRIFT, THE STOCKTAKE & THE OMISSION (why the user is furious)

- **The DRIFT (~631 lines, ~36% of code, OFF-THESIS = event-occurrence forecasting):** `gamma.rs` (γ
  ripple/event-propagation engine, β-decay Katz-style), `dhp.py` + `dhp_backtest.py` (**Dynamic Hawkes**,
  Okawa et al. KDD'21 arXiv:2105.11152 — communities via Louvain → multivariate Hawkes → learned **α causal
  map** + branching-ratio-<1 stability + **Eq-15 closed-form γ**), `causal_orient.rs` (temporal-precedence
  heuristic) + the math-spec `.tex`/`.pdf`. The DHP backtest (train ≤ ~June 10, predict 14 days) gave a
  surface "top-5 4/5, top-3 2/3" — but it predicted **theme/community popularity persistence** ("predicting
  Trump" = trivial autocorrelation), and the closeness-signal backtest = **exactly 0.000 incoming
  cross-cluster ripple** for every cluster (popularity null 0.097) ⇒ **ZERO closeness signal** on current
  data. This is the **explicitly rejected goal** ("just what trends in the news next day").
- **The DATA VOID:** the Apr→Jun historical backfill FAILED — April 860 edges (a tiny test) · **May 0** ·
  June 20,650 ⇒ essentially **one month of one lagging source (news)**, no past. (Re-fetching months-old
  article pages chokes on dead/moved/paywalled links; fix = pull historical co-mention edges straight from
  GKG, no page fetch.) So nothing causal/closeness can be validated yet regardless.
- **The CORE never built:** the **JEPA predictive encoder** (the documented immediate-next, "Phase 0"); any
  **decoders**; the **base-world substrate** (Wikidata/registry for Semiconductors & AI); **heterogeneous
  multi-source ingestion** (only news — no econ/filings/registry/OSINT); historical depth.
- **★ THE OMISSION (lines 4981–4990, the exact reason for this task):** the user caught that the assistant's
  stock-take had **dropped reverse-snowball lead-gen AND the Mastrobuoni paper** — both in our own notes,
  both read that day. The assistant's acknowledgment: *"reverse-snowball is MORE on-thesis than anything I
  drifted into — it's the closeness-based lead-gen mechanism, exactly the thing you keep saying the system
  is about… I built ~631 lines of off-thesis event-forecasting and left this on-thesis decoder unbuilt and
  unmentioned. Inverted judgment."*
- **What was BUILT & ALIGNED (the plumbing, real):** `/ingest` (GLiNER NER+RE, grounding gate, bitemporal
  `event_time`, provenance); `gdelt_news` firehose (one source, lagging); FalkorDB graph (~25.8k entities /
  21.5k edges); the two STATIC latent maps; `resolve_entities` (LLM canonical, ~4%); an **8-component
  launchd self-healing supervisor** (FalkorDB :6380, Qwen-4B embed :8082, ash-nazg server :8090, news
  firehose, embed daemon, fingerprint daemon, Gemma :8081, resolve daemon) — survives crashes + reboot
  (proven: Qwen killed mid-session → revived within a tick, daemons failed gracefully).

---

## 16. THE NEXT MOVE (per the user, not invention)

(Lines 4949, 4962, 5066, 5156, 5185.) **STOP inventing pipelines.** Do an honest analysis of what's
actually built (done — `STOCKTAKE.md`), restore the dropped concepts (this file), then:
1. **STUDY existing OSINT platforms** (SpiderFoot, cloned at `~/Downloads/spiderfoot`; also Palantir,
   Recorded Future, Maltego) for the proven ingestion/fusion architecture — adopt SpiderFoot's **event-bus
   + thin pluggable collectors + declarative correlation rules**, swap storage→FalkorDB, orchestrator→weaver,
   add provenance/airlock.
2. Lock a clean **problem statement** + a **proper SOTA deep-research pass** (real products + academic SOTA
   per mechanism: world-model encoders, network/snowball lead-gen, causal discovery, latent-space), neutral
   ranking, no name-seeding — *"we have been drifting again and again."*
3. Build on the state of the art, inventing only at genuine gaps. **Build order:** the **encoder (JEPA
   latent injection) first → decoders (reverse-snowball lead-gen, causality, portfolio) second.** Every
   predictive thing is gated on **an outcome reward** (did the prediction pan out).

---

## APPENDIX A — ALL NAMED PAPERS (with role)

- **Mastrobuoni, "The Value of Connections" (Cosa Nostra network), Economic Journal 2015** — the SPINE:
  snowball sampling as a Markov chain (A→T), small-world ~3.7 hops, closeness/eigenvector/betweenness,
  the alias/entity-resolution problem, +1 SD closeness → +¼–¾ SD economic status. **(repeatedly dropped)**
- **Dablander & Hinne 2019, "Node centrality measures are a poor substitute for causal inference" (Sci Rep)**
  — backbone of "PageRank is the wrong tool."
- **Okawa et al., Dynamic Hawkes Processes, KDD'21 (arXiv:2105.11152)** — α-matrix = causal map, Eq-15 γ,
  runs over communities, validated on GDELT; the principled (drifted-into) propagation backbone.
- **"Zero-Copy Semantic Contagion" (arXiv:2606.05733)** — near-exact Rust+Python prototype (FNSPID news →
  neural-Hawkes → cross-ticker moves).
- **Wein et al. 2021 (Sci Rep), GNN framework for causal inference in brain networks** — analogy: structural
  neighbors explain ~27% of a node's predictable behavior (K=1 ~25%, diminishing past K=2) → keep the
  behavioral fingerprint SHALLOW (1–2 hops); perturbation/knock-out = cheap edge-importance/anomaly score.
- **Relational DB Data Lineage Ontology (arXiv:2605.16068)** — validates ontology→KG→GNN(PROV-O) link
  prediction; ontology design as a learning lever (+3% AUC / +11% Hits@10); NOT a γ precedent.
- **JEPA family:** TS-JEPA (2509.25449), T-JEPA tabular (2410.05016) / trajectory (2406.12913, AdjFuse),
  Graph-JEPA (2309.16014) + node-level (2502.01684), **MTS-JEPA (2602.04643, anticipation)**, **LeJEPA
  (2511.08544, SIGReg collapse-fix)**, **LeWorldModel (2603.19312, next-embedding)**; I-JEPA / V-JEPA2 /
  V-JEPA2-AC (action-conditioned predictor for interventions); Tabular-T-JEPA collapse warning.
- **Causal discovery:** PCMCI+/LPCMCI (Runge), Granger, PC/FCI, NOTEARS/DYNOTEARS (candidate-gen only),
  Pearl SCM / do-calculus.
- **Edge-cleaning:** Meinshausen–Bühlmann 2006 / glasso 2008 (sparse precision), SPIEC-EASI (Kurtz 2015),
  RENDOR (2024), iDIRECT (PNAS 2022).
- **Influence/centrality:** Liu 2016 dynamics-aware centrality (arXiv:1504.06672), Kitsak 2010 k-shell,
  Martin–Zhang–Newman 2014 non-backtracking, Liu–Slotine–Barabási 2011 (driver nodes ≠ hubs),
  Radicchi–Castellano 2017 (superblocker ≠ superspreader), post-selection trap (arXiv:2208.05949).
- **Propagation:** Hawkes (ADM4 / Topological-Hawkes 2105.10884), neural/Transformer Hawkes (1612.09328 /
  2002.09291), latent-confounder Hawkes (2508.11727), HoTPP benchmark (2406.14341).
- **Bank/ER/lead:** RelBench (2312.04615), nuFormer (2507.23267), LELA (2601.05192), ComEM (2405.16884),
  CORE (2310.12024), Startup-Success GraphRAG (2408.09420), Universal KG Embeddings (2310.14899),
  Similarity Flooding (2306.02622), Unsupervised Matching of Data and Text (2112.08776), GLiNER2 (2507.18546).
- **Optimizers/meta:** VeLO (2211.09760), Celo (2501.12670) / Celo2 (2602.19142), μLO (2406.00153), MOGFN
  (2210.12765) + Trajectory Balance (2201.13259) / SubTB (2209.12782) / Local Search GFN (2310.02710) /
  Expected Flow Networks (2310.02779), Metalearning Continual Learning Algorithms (2312.00276), Live-Evo
  (2602.02369).
- **Validation / industry:** López de Prado *Advances in Financial ML*; Jane Street *Signals & Threads*;
  ODKE+, Graphiti, FinReflectKG, AuditFlow (deployed-system precedents); arXiv:2504.16063 (reconstruct
  article text from GDELT URLs).
- **Reference standards:** PROV-O (W3C); Palantir Foundry/Gotham Ontology.

## APPENDIX B — ALL NAMED TOOLS / MODELS / TECH (with role)

- **FalkorDB** (:6380, GraphBLAS) — graph + HNSW vectors + native centrality/matrix math; chosen store
  (beat Postgres / SQLite / Kùzu / Neo4j).
- **Rust + Axum + tokio + ort (ONNX Runtime) + gline-rs** — pure-Rust core, gateway, in-process GLiNER.
- **GLiNER / GLiNER2 / GLiNER2-multi / gliner_medium_news** — span-native NER + relation extraction
  (firehose + German).
- **Qwen3-Embedding-0.6B/4B/8B (+GGUF) / Qwen3-VL-Embedding** — name + behavior maps (4B/2560-dim live);
  **granite-embedding-278m-multilingual** German fallback; bge-m3 fallback. (Rejected embeddinggemma.)
- **Gemma 4 12B (:8081)** — verifier / entity-resolution judge / local reasoning. **GLM 5.2** — coding.
  **Nemotron-3-Ultra-550B-A55B** (nvidia-build MCP, 1M ctx) — hard reasoning / long-doc extraction.
- **GDELT** (bulk feed `data.gdeltproject.org`; GKG path; DOC search API deprecated/rate-limited).
- **SpiderFoot** (smicallef/spiderfoot, MIT, 233 modules) — reference architecture (event bus + thin
  collectors + correlation rules) + an ingestion stream; port ~40-line Rust collectors.
- **MCP-client** — universal tool socket (Polymarket/Kalshi, SpiderFoot, any operator source).
- **Time-series:** Mamba/SSM, TimesFM, Chronos-2, **Kronos** (finance), t0-alpha.
- **Vision/IMINT:** Cosmos-Reason2-8B, LocateAnything-3B, SAM 3.1, YOLOv26; whisper.cpp + Kokoro (I/O).
- **Sources:** Wikidata SPARQL, FRED / World Bank / IMF, Federal Register / EUR-Lex / central banks, SEC
  EDGAR, GLEIF / OpenCorporates, Handelsregister / Bundesanzeiger / Destatis / Bundesbank / ECB / Eurostat,
  Greenhouse/Lever ATS, Reddit/Bluesky/Mastodon.
- **Datasets:** CausalNewsCorpus, FNSPID, CC-News, MediaCloud.
- **Infra:** Docker / Apple `container`; launchd self-healing supervisor; WASM (wasmtime) / Rhai / Lua for
  hot-reload; PyTorch (+MPS) and JAX sidecars; HF MCP + arXiv MCP for discovery; llama.cpp (GGUF/Metal).
- **Rust bins built:** main.rs (`/ingest`), gdelt_news, gdelt_backfill, gdelt_gkg, embed_entities,
  behavior_fingerprint, verify_entities, resolve_entities, causal_orient, gamma; Python: dhp.py,
  dhp_backtest.py.
