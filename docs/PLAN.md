# Ash Nazg — Problem Statements + Build Sequence

Grounded in `FULL_IDEA_CAPTURE.md`. One shared engine (encode the world → predictive latent → decoders);
each client = a **decoder** on it. Mechanism per the Mastrobuoni reverse-snowball framework; causality is
the goal; centrality is emergent (don't build a centrality module — the ingestion engine is the hard part).

---

## PART A — The three client problem statements

Each: **who · the pain · the mechanism (which part of the engine) · the output · how we'd know it works.**

### 1. Siemens Healthineers — high-value medical lead-gen
- **Pain:** wastes spend chasing low-yield healthcare leads; wants high-value accounts (hospital groups,
  networks) with real purchasing power + stability, before competitors.
- **Mechanism:** **reverse-snowball from their known-good accounts** + **eigenvector centrality**
  (prestige/network-wealth) over a healthcare entity graph → hidden, structurally-similar high-value nodes.
- **Output:** a self-updating, ranked leaderboard of high-value targets, each with the structural **"why"**
  (who they're tied to, why they score high) + full provenance.
- **Success:** lift vs their current targeting — do surfaced leads convert / are they genuinely high-value.

### 2. Corporate bank — B2B lead-gen + de-risking
- **Pain:** wants to land high-value corporate clients before rivals (traditional research is
  backward-looking); and de-risk the existing book.
- **Mechanism:** reverse-snowball from the bank's known-good clients over registrations/patents/shipping/
  news → flag a mid-sized firm the moment its **network density spikes** (growth signal) = acquisition
  target. **De-risk** = closeness/betweenness exposure of the book to a developing shock.
- **Output:** ranked acquisition targets (with the ripple/closeness "why") + a de-risk view (which current
  clients are structurally exposed to a shock, and how many hops away).
- **Success:** acquisition lift + earlier de-risk warnings vs the bank's own conversion/loss history.

### 3. Investment firm — portfolio news-shock risk
- **Pain:** news moves at tweet-speed; can't quantify how a shock structurally propagates to the portfolio.
- **Mechanism:** **closeness centrality + path-length + T^k/Hawkes propagation** — given a shock at node X,
  how many steps/days to each holding; "what-if" stress sims.
- **Output:** a live portfolio stress map — for any breaking shock, which holdings are in its path, how
  soon, with the traceable propagation chain.
- **Success:** did flagged holdings actually move after the shock (realized-outcome backtest); lift over
  naive correlation.

**Shared underneath all three:** encode-the-world ingestion → graph + latent space → entity resolution →
provenance/audit → causal layer. The three clients are **decoders**; the engine is built once.

---

## PART B — The build sequence (honest, encode→decode, research-first)

Reality check (from `STOCKTAKE.md`): we have ingestion(news-only) + graph + static embeddings + partial
entity-resolution + always-on supervisor. We do NOT have: base-world, multi-source, historical depth, the
encoder, or any decoder. ~1/3 of code is event-forecasting **drift** (DHP/γ) — set aside, not deleted.

### Phase 0 — GROUND IT (research, no building) ← we are here, "begin"
- Study **existing platforms** (SpiderFoot, Maltego, Recorded Future, Palantir) — the proven
  ingestion/fusion/correlation architecture. Don't reinvent it.
- **SOTA academic pass** per mechanism (network/reverse-snowball lead-gen + link prediction; entity
  resolution; causal discovery; latent world-models / JEPA; graph shock-propagation), neutral ranking.
- **Deliverable:** a SOTA brief with explicit **adopt-vs-build** calls. Anti-drift rule: build on the SOTA,
  invent only at genuine gaps.

### Phase 1 — THE ENCODE SUBSTRATE (a real world + clean identity)
- **Base-world substrate** for the chosen world: Wikidata / GLEIF registries / EDGAR / FRED → dense entity
  population + **structured economic links** = the REAL closeness (not noisy news co-occurrence).
- **Fix historical depth** (the backfill failed): pull GDELT's own co-mention entities for fast history;
  keep the GLiNER firehose for the recent high-value window.
- **Entity resolution at scale** — the alias problem is load-bearing for reverse-snowball; finish the
  vicinity + LLM-adjudicated resolver across sources.
- **Provenance/audit** done properly (PROV-O + an action/write-gate layer).

### Phase 2 — FIRST DECODER = reverse-snowball lead-gen  (serves Siemens + bank; buildable on what we have)
- Seed = known-good accounts → expand via graph + vicinity (name+behavior) + structural similarity →
  rank hidden similar high-value nodes → with the path "why" + provenance. Eigenvector / structural-sim score.
- First demonstrable client value, and **validatable**: lift over baseline targeting.

### Phase 3 — THE ENCODER (JEPA Phase 0)
- The predictive latent injection — encode entity states + predict next-latent (trajectory) = richer
  signal than the static maps. Must EARN its place vs static embeddings on a concrete task. Upgrades the
  space the decoders read.

### Phase 4 — CAUSAL / PROPAGATION DECODER  (serves the investment firm)
- News/econ shock → closeness/T^k/Hawkes propagation to a target portfolio. The 5-layer causal pipeline
  (trust → edge-clean → orient → propagate → score). **Repoint the DHP drift** from event-occurrence
  forecasting to shock-propagation-to-a-target. Needs Phase 1's historical depth.

### Phase 5 — VALIDATION / BENCHMARK
- Window methodology: post-LLM-cutoff but effect-materialized; realized outcomes = ground truth;
  point-in-time replay via the bitemporal graph. Per-decoder lift (lead-gen lift first; shock-propagation
  hit-rate second). No claiming a validated prediction before this passes.

---

## What "begin" means now
Execute **Phase 0**: study SpiderFoot's actual architecture (proven ingestion/fusion), then the neutral
SOTA pass per mechanism, then write the SOTA brief with adopt-vs-build calls. Build only after that.
