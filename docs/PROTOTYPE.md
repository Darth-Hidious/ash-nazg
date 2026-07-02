# Ash Nazg — Reverse-Snowball Lead-Gen Prototype (real German firms)

**One line:** give us a handful of your best clients; we return a ranked list of *hidden* firms that
resemble them — by corporate structure, by behaviour, and by business profile — each with a plain-language
reason and a traceable source.

This is a working prototype on **real, open German company data** (no synthetic data, no proprietary inputs).

---

## Why this is not just "vector search"

The premise is the Mastrobuoni *Value of Connections* result: known-good nodes let you recover hidden,
structurally-similar high-value nodes ("reverse snowball"). Pure name/embedding similarity ("looks-like")
finds business twins but misses firms that are *connected* or play the *same role*. We rank by **three
independent proximities** and fuse them:

| leg | question | signal | example it uniquely catches |
|-----|----------|--------|------------------------------|
| **(a) close-to** | who is structurally near? | RWR/PPR over shared-address + ownership edges | a firm at your client's registered address |
| **(b) acts-like** | who plays the same role? | cosine over a behavioural fingerprint (its owners/subsidiaries/address-mates) | your client's *parent and siblings* in a group — names unrelated |
| **(c) looks-like** | who has the same profile? | cosine over a name/sector embedding | other tax-advisory firms across the country |

Fusion is **coverage-adaptive**: a leg is down-weighted when it doesn't apply to your seed set (e.g. the
behavioural leg is muted for a cohort with no ownership). This was not a guess — see *Evidence*.

---

## The substrate (built, verified)

- **7,128 German firms** from GLEIF (free, open; 250k available) — `tenant='base'`, kept strictly separate
  from any news data.
- **Two latent maps per firm**: `embedding` (name/sector "looks-like") and `behavior` (structural-crowd
  "acts-like"), both 2,560-dim, via a local Qwen3 embedding model.
- **Three explicit edge fabrics**: `AT_ADDRESS` (4,999 firm→address links), `OWNS` (2,101 ownership edges
  across **35 German corporate groups**: Siemens, VW, Allianz, Deutsche Bank, BASF, Bayer, Mercedes-Benz,
  Telekom, Bosch, SAP, BMW, Continental, Henkel, RWE, Lufthansa, Commerzbank, …), `IN_SECTOR` (1,970 links).
- **Structural provenance**: every firm `-[:WAS_DERIVED_FROM]->(:Source {id:'gleif'})` (audit-grade, PROV-O).

All graph ops are **sparse** (RWR is an O(edges) power-iterate; similarity via HNSW vector indexes) — it
scales to millions of nodes without ever materialising a dense firm×firm matrix.

---

## What a result looks like

Seed one **Siemens subsidiary** (GraphPad) → the decoder returns, in one ranked list:
- **Siemens AG** — `[a]=1.0` owns the seed, `[b]=1.0` same role → the parent, found by structure;
- **RapidMiner Inc./GmbH** — `[b]+[c]`, *"same group (both owned by Siemens) + software"* → sibling firms;
- **Ninox / D&G / Callidus Software** — `[c]` → business-twins outside the group.

Seed three **tax-advisory clients** → co-located **Zukunftspionier UG** (shares Neuer Wall 71 with a seed)
on top, then tax-advisory peers via latent+sector. Each lead prints its **score, per-leg breakdown, and a
human "why"** (ownership path / shared address / sector / resemblance).

Run it: `bash demo.sh`.

---

## Evidence (it beats the dumb baseline)

Leakage-free held-out test: take a known cohort, split seed-half / held-out-half, seed with the seed-half,
measure **recall@K** of the held-out half. Run across **44 cohorts** (29 corporate groups + 15 sectors), `eval.py`:

| cohort group | metric | latent baseline | three-proximity (adaptive) |
|---|---|---:|---:|
| corporate groups (29) | mean recall@50  | 0.62 | **0.83**  (+0.21) |
| corporate groups (29) | mean recall@100 | 0.79 | **0.91**  (+0.11) |
| sectors (15)          | mean recall@100 | 0.45 | 0.44  (flat) |

The lift is **concentrated where structure exists** — corporate groups and co-location, i.e. the high-value
relationship-banking leads — and **gracefully reduces to the strong latent baseline** on sector cohorts where
firms have little independent structure. Adaptive weighting ensures it never materially underperforms.
(An equal-weight blend *did* underperform on sector cohorts — the behavioural leg injected noise where it
didn't apply; coverage-adaptive weighting fixed it. Honest failure found and corrected.) **Your relationship
data is exactly the structure this rewards.**

---

## Honest limits — and exactly what *your* data unlocks

- **Ownership is sparse in open data** (GLEIF reports few links; offeneregister's officer API is dead). The
  structural legs shine on the corporate-group cohorts and are thin for standalone GmbHs. **Your internal
  counterparty/officer data** (interlocking directors, real beneficial ownership, account relationships) is
  exactly the independent structural signal that lights up legs (a) and (b) everywhere.
- **Weights are hand-tuned (coverage-adaptive).** With **your conversion outcomes** (which leads became
  clients), the leg-weights become *learned* — and `eval.py` is the harness that proves the lift.
- **Sector is name-inferred** (no NACE in GLEIF); a registry feed or your KYC sector codes replace the proxy.

The prototype is the **algorithmic baseline a trained model must beat** — and the evaluation to measure it
is already in place.

---

## Files

`gleif_ingest.py` (roster) · `gleif_ownership.py` (ownership BFS) · `gleif_address.py` (address fabric) ·
`gleif_sector.py` (sector) · `gleif_embed.py` (name map) · `gleif_behavior.py` (behavioural fingerprint) ·
`leadgen3.py` (three-proximity decoder) · `eval.py` (held-out benchmark) · `demo.sh` (one-command showcase).
