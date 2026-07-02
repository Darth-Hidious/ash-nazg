# Siemens Healthineers — Market & Customer Discovery — Slide-Generation Prompts

For **Julian Schepp · Specialty Lab Solutions** (Marburg / ex-Behringwerke). This deck presents the same engine
behind our StartMiUp-winning system, retargeted to *in-vitro diagnostics customer & market discovery*.

How to use: paste the **MASTER STYLE** block once at the top of your slide/image tool (or prepend it to every
prompt). Then feed one **SLIDE PROMPT** at a time. Equations are LaTeX (plain form in brackets if your tool
won't render). **Keep it honest** — every number below is either measured on the live demo or flagged as
illustrative. AI-invented figures are a liability under a buyer's scrutiny; we don't ship them.

> Defensible facts to anchor on (from the live dashboard): **2,557 organisations** mapped from OpenAlex ·
> **4 relationship lenses** (research / assay-technology / disease-target / bioproteomics-domain) ·
> **~19,000 edges per lens** · embeddings are **on-prem Qwen3, 2,560-dim** · held-out test recovered hidden
> known-customers **~7× better than random (recall@100)** · **10 bioproteomics subfields, ~350 concepts** in the
> ontology. Everything else is framed as roadmap or illustration.

---

## MASTER STYLE (prepend to every slide)
> Design language for one cohesive deck: a **clean clinical-diagnostics intelligence** aesthetic — the calm of a
> modern laboratory information system crossed with a research note. **Light** background: warm off-white
> (#f8fafc) with a barely-there hairline grid. **One** primary accent: Siemens **petrol/teal (#0e7490)** for
> signal, structure, and emphasis. Positive/rising = forest green (#15803d); negative/falling = restrained
> crimson (#be123c); secondary data = indigo (#4f46e5). Body text near-black slate (#0f172a); secondary muted
> slate (#64748b) — never pure black or grey-on-colour. Typography: **Google Sans** throughout (titles 600–700
> weight, body 400–500); precise **monospace only for equations and stats**. Diagrams: schematic node–link
> graphs, clustered point-clouds, signed flow arrows, thin connective lines, soft cluster blobs — never clip-art,
> never stock photos, never glossy 3D. Generous whitespace, left-aligned, asymmetric, editorial. **Avoid:**
> dark mode, rainbow gradients, glassmorphism, neon, gradient text on metrics, an icon above every heading,
> centred everything. 16:9.

---

## SLIDE 1 — Title
> Title slide. Large Google Sans title **“Market & Customer Discovery.”** Subtitle: **“Finding the labs,
> companies and clinics that need your reagents — beyond the people you already know.”** Bottom-left small-caps
> tag: *“Built for Siemens Healthineers · Specialty Lab Solutions · on-prem, auditable.”* Visual: a faint
> node–link graph that resolves from scattered organisations on the left into a few glowing petrol clusters on
> the right (many candidate accounts → a focused shortlist). Light, airy, lots of negative space.

## SLIDE 2 — The problem
> Slide titled **“Discovery shouldn’t end at your address book.”** Three short stacked lines: *your best leads
> today come from personal networks and existing accounts* → *but the world of clinical & research labs,
> diagnostics OEMs and biotech buyers is far larger* → *we need a map of who looks like your customers, who
> works on what you supply, and where demand is moving.* Visual: a small dense cluster of a few lit nodes
> labelled “known accounts”, surrounded by a vast field of faint un-lit organisations. Editorial, restrained.

## SLIDE 3 — The thesis (the pipeline)
> Slide titled **“Encode → Structure → Propagate → Decode.”** Left-to-right flow of 4 labelled module boxes with
> thin petrol arrows: (1) **Encode** every organisation into one latent space; (2) **Emergent structure** across
> multiple relationship lenses; (3) **Propagate** how a market event ripples; (4) **Decode** into shortlists —
> lookalike customers, exposed segments. Caption: *“One engine. For PANTA it was firms and supply shocks; for
> you it’s diagnostics organisations and demand. The inputs change, the machinery doesn’t.”* Schematic, clean.

## SLIDE 4 — The substrate
> Slide titled **“We mapped the diagnostics world from the open literature.”** Big monospace stat block:
> **2,557 organisations · companies · clinical & research labs · hospitals · institutes**, drawn from
> **OpenAlex** across 16 demand topics (hemostasis, coagulation, immunoassay, multiplex, point-of-care,
> infectious disease, oncology markers, …). Honest subline: *“public, free, no API key — and it already
> recovers your peers. The production version seeds with your own accounts and, optionally, your CRM.”* Visual:
> a wide faint point-cloud of tiny organisation-nodes, a handful lit petrol. Sense of scale and reach.

## SLIDE 5 — Encoding: Qwen, on your premises
> Slide titled **“Each organisation becomes a vector — computed in your building.”** Equation prominently:
> $$\mathrm{sim}(i,j)=\frac{\langle v_i, v_j\rangle}{\lVert v_i\rVert\,\lVert v_j\rVert}\quad\text{[cosine similarity]}$$
> Caption: *“We embed every org’s research-and-assay fingerprint with an on-prem Qwen3 model (2,560-dim) — three
> profiles each: what they research, how they test (assay technology), what they test for (disease & target).
> Nearness = relationship, even when no paper or contract links them directly. No data leaves your network.”*
> Visual: two fingerprint-vectors in a faint high-dimensional space with a highlighted cone of nearest
> neighbours. Small mono note: *“approx. k-NN; on-prem inference.”*

## SLIDE 6 — Emergent structure (not imposed)
> Slide titled **“Organisations cluster themselves into markets.”** Equation (modularity, maximised by Louvain):
> $$Q=\frac{1}{2m}\sum_{ij}\Big[A_{ij}-\frac{k_i k_j}{2m}\Big]\delta(c_i,c_j)$$
> Caption: *“Communities emerge from the data and are labelled by their most distinctive concept — coagulation,
> immunoassay, point-of-care, oncology markers — not by a hand-built taxonomy.”* Visual: a node–link graph
> resolving into soft petrol/indigo/green cluster blobs with emergent labels like *“thrombin generation”*,
> *“lateral-flow assays”*, *“troponin / cardiac markers”*.

## SLIDE 7 — Four lenses, one world
> Slide titled **“Same organisations — different relationship, different market.”** Show the *same* node set
> re-clustered four ways as small linked thumbnails: **Research profile · Assay technology · Disease & target ·
> Bioproteomics domain.** Caption: *“A 2,560-dim space holds many overlapping clusterings. Cluster by what they
> research and Roche sits near Abbott; cluster by assay technology and your point-of-care peers surface instead.
> We pick the lens that fits the question — live, in the demo.”* Visual: a 2×2 of the same graph re-coloured per
> lens, with a petrol toggle between them.

## SLIDE 8 — The bioproteomics ontology
> Slide titled **“Mapped onto a bioproteomics ontology.”** A clean three-level tree: **subfield → concept →
> organisations**, e.g. *Hematology & Coagulation → {thrombin, fibrinogen, von Willebrand factor, D-dimer} →
> 2,492 orgs*; *Immunology & Antibodies → {monoclonal, ELISA, epitope} → 2,795 orgs*. Caption: *“10 subfields,
> ~350 concepts. Click any concept and the candidate list filters to organisations working on exactly that —
> the language your portfolio is organised in.”* Visual: an indented ontology tree with petrol bars showing
> organisation counts per concept.

## SLIDE 9 — Decoder I: reverse-snowball discovery
> Slide titled **“Seed your known customers → surface their hidden twins.”** Equation (reverse-snowball:
> aggregate latent neighbours of the seed set, re-rank by shared evidence):
> $$\mathrm{score}(c)=\sum_{s\in\text{seeds}} \mathbf{1}\!\left[c\in \mathrm{kNN}(s)\right]\cdot \mathrm{sim}(c,s)$$
> Caption: *“Drop in Stago, Werfen, bioMérieux, your own accounts — the engine pulls the labs and companies that
> look and behave like them but aren’t in your pipeline yet.”* **Honest proof footnote (measured):** *“We hid
> half of a known customer cohort and asked the engine to recover them: ~7× better than random at recall@100,
> on-prem Qwen embeddings — it finds peers it was never told about.”* Visual: a few petrol seed-nodes glowing,
> ranked candidate nodes pulled toward them.

## SLIDE 10 — Evidence, not vibes
> Slide titled **“Every candidate carries its receipts.”** Caption: *“For each suggested account we show the
> shared concepts and the actual works that connect it to your seeds — so a rep can see *why* before making
> contact.”* Example callout (illustrative): *“Takeda surfaced next to your hemostasis accounts via shared work
> on thrombin generation and factor concentrates — here are the three papers.”* Visual: a candidate row
> expanding to reveal concept chips (e.g. *thrombin · factor VIII · coagulation*) and two or three linked paper
> titles with an OpenAlex ↗ mark.

## SLIDE 11 — Live enrichment
> Slide titled **“Click an organisation → its profile fills in, live.”** Flow: *select org* → *real-time lookup
> (Wikidata → web, disambiguated toward the company)* → *profile + source appears in the panel.* Caption: *“No
> empty cells. ‘Stago’ resolves to the hemostasis & thrombosis company, not a same-named genus — the lookup is
> biased toward the diagnostics business and every line is source-stamped.”* Visual: a detail drawer populating
> with an “About · live” paragraph and a small *source: …↗* tag.

## SLIDE 12 — Decoder II: demand & the news-causality chain
> Slide titled **“An event moves demand — signed, ordered, across segments.”** Show a worked chain (illustrative,
> LLM-drafted): *“Global shortage of key COVID-19 antibody reagents”* →
> **COVID assays ▼ (1st)** → **monoclonal-antibody supply ▲ (2nd)** → **TB testing ▼ (2nd)** →
> **microRNA / veterinary ▲ (3rd)**. Caption: *“A market event propagates through the diagnostics graph in 1st →
> 2nd → 3rd-order effects; the segments that *rise* are where to point sales.”* Visual: a wave crossing the
> segment graph, nodes lighting green (rising) / crimson (falling) in expanding rings.

## SLIDE 13 — The split: the model draws the map, the data sets the numbers
> Slide titled **“The model never invents a magnitude.”** Two columns. Left, **LLM / ontology** → the causal
> *map*: directed signed edges (e.g., `reagent shortage —(−)→ assay X`, `new screening guideline —(+)→ marker Y`)
> — *direction + sign only*. Right, **data / regression** → the *magnitudes*, sign-constrained:
> $$\hat A=\arg\min_{A\in\mathcal{S}}\ \lVert Y - X A^\top\rVert,\quad \operatorname{sign}(A_{ij})=\operatorname{sign}^{\mathrm{LLM}}_{ij}$$
> Caption: *“Semantic cause-and-effect is where models are strong; putting a number on it is where they
> hallucinate — so we separate them. The map is the cold start; the magnitudes are learned from real demand
> history.”* Visual: a sketchy hand-drawn arrow-map on the left hardening into a precise weighted graph on the
> right.

## SLIDE 14 — The flywheel (on your premises)
> Slide titled **“It learns from how your market actually reacted — inside your walls.”** Two clocks: **fast** =
> simulate the next state live; **slow** = learn the demand operator from observed reaction pairs:
> $$A:\ x_{t+1}\approx A\,x_t,\qquad \theta^\star=\arg\min_\theta\sum_t \mathcal L\big(f_\theta(\text{event}_t),\,y_t\big)$$
> Caption: *“Your own demand and win/loss history train the operator, in your building — nothing leaves. The
> longer it runs, the sharper the targeting, and a competitor can’t copy a reaction history they don’t have.”*
> Visual: a circular flywheel — events → learn operator → predict demand → observe outcome → events — sealed
> inside a building outline (on-prem).

## SLIDE 15 — The moat (honest)
> Slide titled **“The math is public. The advantage isn’t the math.”** Four columns: **Coverage** (the
> connected diagnostics graph, not a flat list) · **On-prem** (runs on open models in a regulated environment —
> nothing leaves) · **Flywheel** (operators calibrated on *your* private demand history) · **Auditable** (every
> candidate and every effect traces to a source). Caption: *“We concede the algorithms are published; we win on
> coverage, accumulation, and a deployment a SaaS vendor structurally can’t match.”* Visual: four solid petrol
> pillars on a light base; a faint greyed “published methods” watermark behind.

## SLIDE 16 — Deployment & the ask
> Slide titled **“Local. Auditable. Capital-light.”** Three lines: *runs on your premises on open models · every
> output traces to a source · pretrained encoders + a light learned layer — no GPU training, modest infra.* Then
> the ask in petrol: *“Pilot: give us a handful of seed accounts (and, if you like, a slice of demand data) — we
> deploy the discovery dashboard on-prem and the operator learns yours.”* Visual: a clean on-prem server glyph
> with a lock, an audit-trail line, and a small flywheel — minimal, confident.

---

## Tips
- If the tool mangles LaTeX, paste the bracketed plain-text equation instead.
- Generate slides one at a time; keep the MASTER STYLE in context so the deck stays consistent (and **light**, not
  dark — this is the inverse of the PANTA deck on purpose).
- Keep the honest markers (the ~7× recall, “illustrative”, “on-prem”, “cold start”): to a diagnostics buyer they
  read as rigor, not weakness.
- Slides 9–11 mirror exactly what the live dashboard does — demo them, then show the slide. The build *is* the
  proof; the deck is the narration.
