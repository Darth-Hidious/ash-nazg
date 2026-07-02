# Ash Nazg — Slide-Generation Prompts

How to use: paste the **MASTER STYLE** block once at the top of your slide/image tool (or prepend it to each
prompt). Then feed one **SLIDE PROMPT** at a time. Equations are given in LaTeX (most tools render it; if not,
the plain form is in brackets). Keep the deck honest — the framing here matches what we can actually defend.

---

## MASTER STYLE (prepend to every slide)
> Design language for a single cohesive deck: a refined, technical **intelligence-engine** aesthetic — a cross
> between a quant research note and a mission-control display. **Dark** near-black slate background (#0b0f14)
> with very subtle grid/texture. **One** accent: warm amber (#f59e0b) for signal/emphasis; a secondary muted
> teal (#2dd4bf) for data/positive, restrained red (#e1485f) for negative only. Off-white text (#e7e5e4),
> muted grey (#8b95a1) for secondary. Typography: refined serif for titles (Fraunces/Spectral feel), clean
> geometric sans for body (Space Grotesk/Archivo feel), precise **monospace only for equations**. Diagrams:
> schematic node–link graphs, flow arrows, glowing nodes, thin connective lines — never clip-art or stock
> photos. Equations rendered large and clean. Generous negative space, left-aligned, asymmetric, editorial.
> **Avoid:** rainbow gradients, glassmorphism, 3D bevels, neon-on-black cliché, centered everything, icon-above-
> every-heading. 16:9.

---

## SLIDE 1 — Title
> Title slide. Large serif title **“Ash Nazg”**, subtitle **“A local, auditable causal world-model engine —
> encode the world, discover its structure, propagate the shock.”** Bottom-left small caps tag: *“StartMiUp · AI
> for Mittelhessen — winning system.”* Visual: a faint, elegant node–link graph dissolving from dense clusters
> on the left into a single glowing amber node on the right (suggesting many signals → one prediction). Minimal,
> cinematic, lots of negative space.

## SLIDE 2 — The problem
> Slide titled **“Signals lag. Decisions don’t.”** Three short stacked lines: *news, filings, prices tell you
> what already happened* → *we need a forward, traceable map of what’s about to matter and to whom.* Visual: a
> timeline with events as dots; a dashed amber arrow projecting forward past “now”. Editorial, restrained.

## SLIDE 3 — The thesis (the pipeline)
> Slide titled **“Encode → Structure → Propagate → Decode.”** A left-to-right horizontal flow of 4 labeled
> stages with thin arrows: (1) Encode heterogeneous data into one latent space; (2) Emergent multi-lens
> structure; (3) Causal propagation (learned); (4) Task decoders (leads, exposure). Caption: *“One engine;
> the inputs change, the machinery doesn’t.”* Schematic, amber arrows, each stage a clean module box.

## SLIDE 4 — Coverage = the moat (substrate)
> Slide titled **“We mapped the long tail nobody maps.”** Three big monospace stats: **5,305,330 companies ·
> 1,996,310 officers · 949,108 addresses** (the complete German register). Subline: *“credit bureaus sell static
> scores; Bloomberg maps the big listed firms; nobody maps the SME long tail as a connected graph.”* Visual: a
> vast faint point-cloud of tiny nodes, a few lit amber. Sense of scale.

## SLIDE 5 — Encoding: the latent fabric
> Slide titled **“The latent space *is* the fabric.”** Show the equation prominently:
> $$\mathrm{sim}(i,j)=\frac{\langle v_i, v_j\rangle}{\lVert v_i\rVert\,\lVert v_j\rVert}$$
> [cosine similarity]. Caption: *“each firm = two vectors (what it looks like / what it does); nearness =
> relationship even with no explicit edge.”* Small note: *“approx. k-NN via HNSW in ~O(log N) over millions.”*
> Visual: two vectors in a faint high-dim space, a cone of nearest neighbours highlighted.

## SLIDE 6 — Emergent structure (not imposed)
> Slide titled **“Firms cluster themselves.”** Equation (modularity, maximised by Louvain):
> $$Q=\frac{1}{2m}\sum_{ij}\Big[A_{ij}-\frac{k_i k_j}{2m}\Big]\delta(c_i,c_j)$$
> Caption: *“communities emerge from the data, cutting across official sector codes — labelled by an on-prem
> LLM, not by hand.”* Visual: a node–link graph resolving into ~5 colored clusters with emergent labels
> (e.g., “Shipping”, “Waste”, “Bakeries”). Glowing cluster blobs.

## SLIDE 7 — Many lenses, one world
> Slide titled **“Different relationship vector → different world.”** Show two side-by-side small graphs of the
> *same* nodes: left clustered by **activity** (what they do), right re-clustered by **causal exposure** (what
> they react to). Caption: *“2,560-dim space holds many overlapping clusterings; we design the relationship
> vector for the question — and can compose them.”* Arrow/toggle between the two. Clean, symmetric comparison.

## SLIDE 8 — Decoder I: reverse-snowball lead-gen
> Slide titled **“Seed your best clients → find their hidden twins.”** Equation (personalized PageRank / RWR
> fixpoint) and the fusion:
> $$r=(1-\alpha)\,s+\alpha P r,\qquad \mathrm{score}(c)=w_a\widehat{\mathrm{RWR}}+w_b\widehat{\mathrm{beh}}+w_c\widehat{\mathrm{lat}}$$
> Caption: *“three proximities — close-to, acts-like, looks-like — fused, hub-reweighted. Not k-NN alone.”*
> Tiny honest footnote: *“held-out recall@100 0.72→0.84 on corporate-group cohorts.”* Visual: a few seed nodes
> glowing, ranked leads pulled toward them.

## SLIDE 9 — Decoder II: the cascade
> Slide titled **“A shock that ripples — signed, delayed, saturating.”** Two equations: the dynamic form and
> its linear (Leontief/DebtRank) limit:
> $$x_i(t{+}1)=d\,x_i(t)+\operatorname{clip}\!\Big(\sum_j w_{ij}\,x_j(t-\tau_{ij})\Big)+s_i(t)$$
> $$\text{exposure}=(I-A)^{-1}s=\sum_{k\ge0}A^k s,\qquad \rho(A)<1$$
> Caption: *“producers gain, consumers lose, from the same event; stability when spectral radius < 1 — the
> same algebra as financial contagion (DebtRank).”* Visual: a wave propagating across the firm graph, nodes
> lighting teal (gain) / red (loss) in expanding rings labeled “1st / 2nd / 3rd order”.

## SLIDE 10 — Probabilistic, with its uncertainty shown
> Slide titled **“Probability × effect — never false precision.”** Equation:
> $$\mathbb{E}[\mathrm{impact}_i]=\sum_e P(e)\,\mathrm{effect}(e\to i\mid \text{genes})$$
> Caption: *“market-priced P(event) (prediction markets) × the propagated effect; outputs carry visible error
> bars, not point forecasts.”* Visual: a ranked bar chart of exposed firms with wide confidence whiskers; a
> small market-odds chip feeding in.

## SLIDE 11 — The split: LLM draws the map, data puts the numbers
> Slide titled **“The LLM never decides a magnitude.”** Two columns. Left, **LLM / ontology** → the causal
> *map*: directed signed edges (e.g., `energy —(−)→ auto`, `semis —(+)→ machinery`) — *direction + sign only*.
> Right, **data / regression** → the *magnitudes*, sign-constrained:
> $$\hat A=\arg\min_{A\in\mathcal{S}}\ \lVert Y - X A^\top\rVert,\quad \operatorname{sign}(A_{ij})=\operatorname{sign}^{\mathrm{LLM}}_{ij}$$
> Caption: *“semantic causality is where LLMs are strong; quantification is where they hallucinate — so we
> separate them. The map is the cold start; the numbers are learned.”* Visual: a sketchy hand-drawn map on the
> left hardening into a precise weighted graph on the right.

## SLIDE 12 — The flywheel (and where it runs)
> Slide titled **“It learns the operator from how the world reacted — on your premises.”** Two clocks side by
> side: **fast** = simulate $x_{t+1}=f(A,x_t)$ (live); **slow** = learn the operator from reaction pairs:
> $$A:\ x_{t+1}\approx A\,x_t,\qquad \theta^\star=\arg\min_\theta\sum_t \mathcal L\big(f_\theta(\text{shock}_t),\,y_t\big)$$
> Caption: *“the client’s own data trains the operator, in the client’s building — nothing leaves. The longer it
> runs, the better it gets; a competitor can’t copy the reaction history.”* Visual: a circular flywheel diagram
> — reactions → learn A → predict → observe → reactions — sealed inside a building outline (on-prem).

## SLIDE 13 — The fabric grows itself (enrichment)
> Slide titled **“Look at a firm → the world fills in.”** Flow: *click/zoom* → *triaged OSINT crawl (web +
> SpiderFoot)* → *on-prem embed* → *new latent links* → *richer graph & ripple*. Caption: *“staggered, triaged,
> every datum provenance-stamped; the map densifies where it matters.”* Visual: one node sprouting new amber
> edges to neighbours that light up; a small “source: …” tag on each new edge.

## SLIDE 14 — The moat (honest)
> Slide titled **“The math is public. The moat isn’t the math.”** Four pillars as columns: **Coverage** (the
> long-tail graph) · **Flywheel** (operators calibrated on private reaction history) · **Integration** (one
> auditable pipeline) · **On-prem** (regulated buyers can run it). Caption: *“concede the algorithms are
> published; win on accumulation, coverage, and deployment a SaaS vendor structurally can’t match.”* Visual:
> four solid amber pillars on a dark base; a faint “published papers” watermark behind, deliberately greyed.

## SLIDE 15 — One engine, any modality (ESA / world model)
> Slide titled **“Swap the encoder, not the engine.”** Show the pipeline with the **encoder slot** highlighted
> and three plug-in chips: *text (firms/news)* · *transactions* · *Earth observation (frozen EO foundation
> models — Prithvi / Clay / TerraMind / Presto)*. Caption: *“we don’t build encoders or a physics twin; we’re
> the auditable connection + causal layer ESA is soliciting on top of EO models. ‘The Digital Twin says the
> flood happens; we say which firms, supply-lines and regions are exposed, and when the second-order effects
> land.’”* Visual: a satellite tile and a firm-graph feeding the same engine box.

## SLIDE 16 — Deployment & the ask
> Slide titled **“Local. Auditable. Capital-light.”** Three lines: *runs on the client’s premises on open
> models · every output traces to a source · pretrained encoders + a light learned layer (~€50/mo infra, no
> GPU training).* Then the ask line in amber: *“Pilot: give us a handful of seeds / a slice of your data — we
> deploy on-prem and the operator learns yours.”* Visual: a clean on-prem server glyph with a lock, an audit
> trail line, and a small flywheel — minimal, confident.

---

## Tips
- If the tool mangles LaTeX, paste the bracketed plain-text equation instead.
- Generate slides one at a time; keep the MASTER STYLE in context so they stay consistent.
- Keep the honest footnotes (recall numbers, “cold start”, “on-prem training”) — they read as rigor, not weakness.
