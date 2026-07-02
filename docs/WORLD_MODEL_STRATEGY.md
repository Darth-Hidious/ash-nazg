# Ash Nazg — World-Model Strategy (the through-line)

Captured 2026-06-25 (user). The commercial work (PANTA index exposure, bank SME lead-gen) is the WEDGE.
The ASSET is a domain-general world model.

## The thesis (one line)
Encode ANY heterogeneous data into a shared latent space; let the system DISCOVER connections and causal
structure ON ITS OWN; run causal/shock propagation over the discovered graph. Firms/news today; Earth-
observation tomorrow (ESA). Same engine, different inputs.

## The capital-light play (non-negotiable, given no GPUs/capital)
We do NOT out-train Google / Palantir / quant funds. We:
- take OPEN PRETRAINED ENCODERS per modality (text now; EO via Prithvi/Clay/SatMAE/Presto for ESA; any modality),
- and OWN the lightweight layer on top: CONNECTION + EMERGENT STRUCTURE (multi-lens relationship vectors) +
  CAUSAL PROPAGATION (transitions learned from observed reactions).
That layer is cheap (sparse graph ops + small learned operators), runs ON-PREM/auditable, and "connects on its
own" (emergent clustering + latent kNN + LLM-extracted causality + enrichment). The GPU-heavy part is free
(pretrained); our IP is the connective/causal tissue. Commercial wedges fund the general engine.

## "Makes connections on its own" — honest today vs later
- TODAY (cheap, real): emergent Louvain clustering, latent kNN fabric, multiple designed relationship vectors
  (activity, causal-exposure, ...), LLM semantic-causality extraction, live enrichment growing the fabric.
- LATER (gated on compute/data): fully self-supervised predictive encoder (JEPA) + transition operators LEARNED
  from accumulated reaction history (the data flywheel). We lean on pretrained encoders precisely because this
  is GPU-heavy.

## The moat (honest — see docs/COMPETITIVE_MOAT.md when the research lands)
Math is public (Leontief, DebtRank, PageRank, Louvain, Koopman, neural operators) — NOT proprietary. Defensible:
(1) DATA FLYWHEEL — operators learned/calibrated on accumulated reaction history a copier can't replicate without
the same data + time; (2) SME long-tail COVERAGE; (3) the INTEGRATED multi-lens + causal + learned system;
(4) ON-PREM/auditable posture a SaaS vendor structurally can't match. "We built+calibrated this on data you don't
have," not "secret formula."

## ESA Earth-observation angle (capital-light)
Pretrained EO foundation models (Prithvi-EO-2.0, Clay, SatMAE, Presto, TerraMind, ...) = the encoder; OUR layer
reasons ACROSS them — connects EO signals to economic/news/firm data, discovers structure, propagates effects.
We make EO data CONNECT to everything else; we do not build an EO model. (Confirm fit once the ESA tender text
[esa-star 187959] is readable — currently SSO-blocked.)

## Build sequence (defensible core, modality-agnostic)
1. Generalize the relationship-vector + propagation into a clean MODALITY-AGNOSTIC engine (any encoder -> embed ->
   multi-lens vectors -> emergent clusters -> learned propagation). Firms now; EO encoder plugs in later.
2. Learned-transition harness (two clocks): fast sim now; slow learner fits T to observed reactions when the
   news/econ reaction stream accumulates (the flywheel).
3. COMPETITIVE_MOAT.md (research in flight) — incumbent comparison, white space, defensible edges, EO fit.
4. Keep the on-prem/auditable posture throughout (the structural advantage).

See also: docs/POSITIONING.md, docs/CASCADE_DESIGN.md, docs/ARCHITECTURE.md, docs/MARKOV_OPERATOR_RESEARCH.md.
