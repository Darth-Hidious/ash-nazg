# Markov / Learned Transition Operators for Shock Propagation — Research Brief

*For Ash Nazg cascade / shock-propagation decoder. Compiled 2026-06-28 from primary sources (arXiv abstracts + key sections, Econometrica/Nature/PLOS papers, Eurostat/OECD/Destatis dataset pages). Honest assessment, no hype.*

---

## QUESTION A — Markov / transition-matrix propagation for economic & financial shock cascades

### A.1 Leontief input–output and the Leontief inverse as a propagation operator

The technical-coefficients matrix **A** has entries `a_ij = (flow from sector i into sector j) / (total output of j)` — i.e. column *j* lists the input recipe to make one unit of *j*. Gross output **x**, final demand **d**:

```
x = A x + d      ⇒      x = (I − A)^(−1) d
```

**(I − A)⁻¹** is the *Leontief inverse* (total-requirements matrix). Because **A** is column-substochastic (each column sums to < 1; the remainder is value added / labour), its spectral radius ρ(A) < 1, so the **Neumann series** converges:

```
(I − A)^(−1) = Σ_{k=0}^∞ A^k = I + A + A² + A³ + …
```

This is the exact sense in which IO propagation is "a transition matrix raised to powers": `A^k d` is the demand pulled in at the *k-th* round of the supply chain (direct customers at k=1, customers-of-customers at k=2, …). A column-substochastic **A** is the economic analogue of a *defective / absorbing* Markov transition matrix — the "missing" probability mass per column is the leakage to value added, exactly like the absorption probability of a transient Markov state. Reference text: **Miller & Blair, *Input–Output Analysis: Foundations and Extensions*, 2nd ed., Cambridge UP, 2009** (canonical treatment of the Leontief inverse and the power-series interpretation).

The honest caveat on the Markov framing: **A is not row-stochastic**, so it is not literally a Markov chain. You can *make* a stochastic matrix by row-normalising flows, but then you lose the value-added accounting. The mathematically clean statement is: IO dynamics are governed by a **sub-stochastic linear operator whose Neumann series is the cascade**, which is the same algebra as an absorbing Markov chain's fundamental matrix `N = (I − Q)⁻¹`.

### A.2 Acemoglu, Carvalho, Ozdaglar & Tahbaz-Salehi (2012) — sector shocks cascade via the IO matrix

**"The Network Origins of Aggregate Fluctuations," *Econometrica* 80(5):1977–2016, 2012** (read via the MIT-hosted PDF and Econometrica record). Core result: with intersectoral IO linkages, *idiosyncratic* sector productivity shocks do **not** wash out by the law of large numbers — they aggregate. The key object is the **influence vector**

```
v = (α/n) [ I − (1−α) W' ]^(−1) 1
```

where **W** is the (normalised) input–output matrix, α is the labour share, (1−α) the intermediate-input share, **1** the ones vector. This is, again, a **Leontief inverse** `[I − (1−α)W']⁻¹` applied to a uniform shock vector. `v` equals the sectors' **Domar weights** (sales / GDP) and equals the row sums of the Leontief inverse. Aggregate volatility decays at rate `‖v‖₂`, *not* the `1/√n` you'd get without a network. Their "**cascade effects**" are precisely the higher-order terms `W², W³, …` of the Neumann expansion: a shock hits direct customers (W), then *indirect* downstream chains (W^k). Related primary work: **Gabaix (2011), "The Granular Origins of Aggregate Fluctuations," *Econometrica* 79(3)** (granularity / fat-tailed firm sizes); review: **Carvalho & Tahbaz-Salehi (2019), "Production Networks: A Primer," *Annual Review of Economics* 11**; origin: **Long & Plosser (1983), "Real Business Cycles," *JPE*.**

### A.3 DebtRank and financial contagion — absorbing/transient states for default cascades

- **Battiston, Puliga, Kaushik, Tasca & Caldarelli (2012), "DebtRank: Too Central to Fail? Financial Networks, the FED and Systemic Risk," *Scientific Reports* 2:541.** Introduces DebtRank, a feedback-centrality measure of systemic impact that follows direct **and** indirect exposure chains — "too-central-to-fail." Computed on the USD 1.2 T FED emergency-loan network (2008–2010).
- **Bardoscia, Battiston, Caccioli & Caldarelli (2015), "DebtRank: A Microscopic Foundation for Shock Propagation," *PLOS ONE* 10(6):e0130406 (arXiv:1504.01857).** This is the cleanest "matrix-propagation = contagion" statement. Distress **h** propagates by iterating balance-sheet identities through the **interbank leverage matrix** Λ (entry `Λ_ij` = exposure of i to j / equity of i). The linearised recursion is

  ```
  h(t+1) = h(t) + Λ · [h(t) − h(t−1)]      (first-round: h ← Λ h)
  ```

  Stability is set by the **spectral radius of Λ**: ρ(Λ) < 1 ⇒ shocks die out to an analytically computable fixed point; ρ(Λ) > 1 ⇒ amplification and defaults. Empirically a 0.5 % external-asset shock is amplified ≈ 3× (calm) to ≈ 6× (crisis) on EU banks 2008–2013. Defaults are **absorbing states**: once equity ≤ 0 a node is frozen, exactly a transient→absorbing transition in a Markov default chain (cf. the classic **Eisenberg & Noe (2001), "Systemic Risk in Financial Systems," *Management Science* 47(2)** clearing-vector fixed point).

**Takeaway for A:** every serious model here — Leontief, Acemoglu, DebtRank, Eisenberg–Noe — is the *same algebra*: a sub-stochastic/leverage matrix **M**, with the cascade being the Neumann series `Σ M^k` and the steady state being the fixed point `(I − M)⁻¹`. A "learned transition matrix T" for Ash Nazg is a direct generalisation of this object.

### A.4 Where to get a REAL inter-sector input–output matrix (data sources)

| Source | Dataset / ID | Resolution | Format | URL |
|---|---|---|---|---|
| **Eurostat** ⭐ | `naio_10_cp1700` — Symmetric IO table at basic prices, **product × product** | **64 products (CPA A*64)**, per country incl. **DE** | TSV/CSV/SDMX via Data Browser | https://ec.europa.eu/eurostat/databrowser/view/naio_10_cp1700/ |
| Eurostat | `naio_10_cp1750` — symmetric IO, **industry × industry** | 64 industries (NACE A*64) | same | https://ec.europa.eu/eurostat/databrowser/product/view/naio_10_cp1750 |
| **Destatis** | Input-Output-Rechnung, Fachserie 18 Reihe 2, ref. year **2020** (rev. 2019) | **72 product groups × 72 sectors** | XLSX | https://www.destatis.de/DE/Themen/Wirtschaft/Volkswirtschaftliche-Gesamtrechnungen-Inlandsprodukt/Publikationen/Downloads-Input-Output-Rechnung/input-output-rechnung-2180200207005.html |
| Destatis (toy) | IO table **nach 12 Gütergruppen** | **12 × 12** | XLSX | https://www.destatis.de/DE/Themen/Wirtschaft/Volkswirtschaftliche-Gesamtrechnungen-Inlandsprodukt/Publikationen/Downloads-Input-Output-Rechnung/input-output-12-guetergruppen-xlsx-5815117.html |
| OECD ICIO | Inter-Country IO tables, 2023/2025 ed. | **45 industries × ~80 economies** | zipped CSV | https://www.oecd.org/en/data/datasets/inter-country-input-output-tables.html |
| WIOD | World Input-Output Database, 2016 release | 56 sectors × 43 countries, 2000–2014 | XLSX | https://www.rug.nl/ggdc/valuechain/wiod/ |

To turn any of these into the transition matrix **T**: read the intermediate-flow block **Z** and total output **x**, compute `A = Z · diag(x)⁻¹` (technical coefficients); then **T ≡ A** (one-round propagator) and the steady-state operator is `(I − A)⁻¹`. *Smallest practical form* = Destatis 12×12 toy table for a first wiring test; *recommended working matrix* = Eurostat `naio_10_cp1700` for **DE** (64 sectors) — see §3.

---

## QUESTION B — LEARNING the transition operator with neural networks

### B.1 Koopman operator + deep Koopman / DMD — the learned analogue of a transition matrix

The **Koopman operator** 𝒦 is the (infinite-dimensional, but *linear*) operator that advances *observables* of a nonlinear system one step: `𝒦 g(x_t) = g(x_{t+1})`. **Dynamic Mode Decomposition (DMD)** is its finite, data-driven approximation: given snapshot matrices `X = [x_0 … x_{T-1}]`, `X' = [x_1 … x_T]`, DMD fits the **best-fit linear operator** `A = X' X⁺` so that `x_{t+1} ≈ A x_t`. **DMD literally *is* a learned transition matrix.**

Primary sources actually read / verified:
- **Lusch, Kutz & Brunton (2018), "Deep learning for universal linear embeddings of nonlinear dynamics," *Nature Communications* 9:4950 (arXiv:1712.09707).** A Koopman **autoencoder**: an encoder φ maps state → latent observables where dynamics are linear (`y_{t+1} = K y_t`, K a small matrix), a decoder maps back. Key innovation: an **auxiliary network** parameterises a *continuous* eigenvalue spectrum λ(y) so a compact K can represent systems with continuous spectra (pendulum, etc.). This is the canonical "learn a linear operator that advances observables."
- **Schmid (2010), "Dynamic mode decomposition of numerical and experimental data," *J. Fluid Mech.* 656** (origin of DMD); **Williams, Kevrekidis & Rowley (2015), "A data–driven approximation of the Koopman operator: extending DMD," *J. Nonlinear Sci.* (arXiv:1408.4408)** (EDMD with dictionaries); review: **Brunton, Budišić, Kaiser & Kutz (2022), "Modern Koopman Theory for Dynamical Systems," *SIAM Review* (arXiv:2102.12086).**
- Honest limits, from primaries: **Colbrook, Mezić & Stepanenko (2024), "Limits and Powers of Koopman Learning" (arXiv:2407.06312)** prove there exist smooth systems whose Koopman eigenfunctions *cannot* be recovered by **any** algorithm regardless of data — i.e. Koopman is not a free lunch. **Fathi et al. (2023), "Course Correcting Koopman Representations" (arXiv:2310.15386)** show latent-space long-horizon rollouts drift and need periodic re-encoding.

**Fit to us:** Koopman/DMD is the *right mental model* — it tells you a learned T is a legitimate, well-founded object — and a learned linear K is exactly the data-driven version of the Leontief/DebtRank matrix. **But** vanilla DMD/Koopman learns a **dense** operator on observables; it throws away the single strongest prior we have, the actual IO/exposure **graph**. And contagion's defining nonlinearity (thresholds, saturation, absorbing defaults) is precisely the non-smooth / continuous-spectrum regime Koopman handles worst. So: use DMD as the **linear baseline / sanity check**, not the final architecture.

### B.2 Fourier Neural Operators and neural operators — and whether an FNO fits a firm graph

- **Li, Kovachki, Azizzadenesheli, Liu, Bhattacharya, Stuart & Anandkumar (2020), "Fourier Neural Operator for Parametric PDEs" (arXiv:2010.08895).** Learns the *solution operator* of a PDE by parameterising the integral kernel in **Fourier space**: each layer is FFT → multiply retained low modes by learned weights → inverse FFT. Discretisation-invariant, ~3 orders of magnitude faster than solvers, zero-shot super-resolution.
- **Kovachki et al. (2021), "Neural Operator: Learning Maps Between Function Spaces" (arXiv:2108.08481).** The umbrella theory; proves universal approximation and names four parameterisations: **graph neural operators, multi-pole graph neural operators, low-rank, and Fourier**. Critically, the *original* neural operator was the **graph** version: **Li et al. (2020), "Neural Operator: Graph Kernel Network for PDEs" (arXiv:2003.03485)** — kernel integration implemented as **message passing** on a graph.

**Is an FNO right for a firm graph? Honest answer: NO.** The FFT step assumes (i) a **regular grid / uniform sampling** and (ii) **translation invariance** so that convolution = multiplication in Fourier space. A firm/sector graph has neither — nodes are irregular, there is no shift-equivariance, and there is no meaningful global Fourier basis on an arbitrary directed weighted graph. You *can* define a "graph Fourier transform" via the graph-Laplacian eigenbasis (spectral GNNs), but (a) eigendecomposing a large sparse firm graph is expensive, (b) the eigenbasis is unstable to edge edits (the graph changes monthly in our ingestion), and (c) that is no longer an FNO — it's a spectral **graph** neural operator. Corroborating primaries: **Liu-Schiaffini et al. (2024) (arXiv:2402.16845)** show FNO's global Fourier convolution **over-smooths and misses local detail**; **Qin et al. (2024) (arXiv:2404.07200)** document FNO's **low-frequency bias**. Firm contagion is dominated by *local, sparse, directed* exposure detail — the opposite of what FNO is good at.

### B.3 Learning propagation operators ON GRAPHS for economics / finance / contagion

The right family is **message-passing GNNs / graph neural operators**: one layer aggregates each node's neighbours' states through learned edge functions — i.e. one round of `A x`. Stacking *k* layers reproduces `A^k` reachability, the exact discrete analogue of the Leontief Neumann series and the DebtRank recursion, but with **learned, nonlinear, signed, delayed, saturating** edge maps. Honest state of the literature (verified via paper search): there is **a lot** of GNN-for-finance work but almost all of it is *prediction* (volatility, stock movement), **not** learned propagation operators for contagion:
- **Kumar, Umeorah & Alochukwu (2024), "Dynamic GNNs for enhanced volatility prediction" (arXiv:2410.16858)** — Temporal GAT over volatility-spillover graphs (prediction, not operator).
- **Laurière, Tangpi & Zhou (2024), "Deep Learning for Optimal Investment under Relative Performance" (arXiv:2402.07365)** — **graphon games**, the closest thing to a *learned interaction operator* on a (continuum) financial graph.
- Coupled-map systemic-risk dynamics: **Ioffredi, Marmi & Tanzi (2026) (arXiv:2601.01505)** — mechanistic, not learned.

**Conclusion B:** nobody has cleanly published "a learned graph transition operator calibrated on real contagion outcomes." That is a genuine gap — and it is exactly the Ash Nazg cascade decoder. The build is a synthesis (DebtRank-style recursion) × (message-passing GNN) × (DMD as the linear special case), not an off-the-shelf model.

---

## DELIVERABLE 2 — Recommendation for OUR system (honest)

**Shock propagation over an irregular firm/sector graph, calibrated on outcome data.**

**Verdict: a graph-native learned propagator (message-passing graph neural operator), whose v0 is a learned, graph-supported linear transition matrix T (= DMD constrained to the known IO/exposure support). Reject FNO. Use Koopman/DMD only as the linear baseline.** This matches the v0→v1→v2 plan already in `docs/CASCADE_DESIGN.md`.

| Option | Verdict | Why | Training data it needs |
|---|---|---|---|
| **Learned Markov / sparse T on the graph** (v0) | ✅ **Start here** | `x_{t+1} = T x_t`, **T constrained to IO/exposure support**, init from Leontief A. Interpretable, auditable, tiny. This *is* DMD restricted to the graph. | Snapshot pairs `(x_t, x_{t+1})` of node states (sector output / employment / distress / default flags). Tens–hundreds of pairs; can bootstrap from IO-simulated cascades. |
| **Graph neural operator / message-passing GNN** (v1→v2) | ✅ **Target** | Learns nonlinear, **signed + delayed + saturating** edge functions; k layers = `A^k`; inductive across changing graphs; the true generalisation of Leontief/DebtRank. | The graph (edges = IO coeffs / exposures) + node-feature time series + **outcome labels** (who was hit, how much, when, after a shock). Best trained on simulated cascades, then fine-tuned on real episodes. Data-hungry — gate on having labelled outcomes (the "slow clock"). |
| **Koopman / DMD** | ⚠️ Baseline only | Correct framing and a great linear sanity check, but learns a **dense** operator that ignores the graph prior and handles absorbing/threshold nonlinearity poorly (arXiv:2407.06312, 2310.15386). | Snapshot pairs / trajectories; smooth dynamics. |
| **Fourier Neural Operator** | ❌ Reject | Assumes grid + translation invariance + global Fourier basis. A firm graph has none; FNO over-smooths and is low-frequency-biased (arXiv:2402.16845, 2404.07200). Contagion is local/sparse/directed. | (N/A) |

**Why this ordering is honest, not lazy:** the IO/exposure matrix is the strongest prior we own; any method that discards it (FNO, dense Koopman) is strictly worse on small data. Start with the **interpretable constrained-linear T** (init = real Leontief A), prove the wiring and the two-clock calibration loop, then *earn* the nonlinear graph operator only once enough labelled outcome cascades exist to identify its extra parameters. Two-clocks: fast clock = simulate `x_{t+1}=f(T,x_t)` (no autodiff); slow clock = update T's free parameters by gradient against realised outcomes (JAX), gated on outcome availability — exactly DebtRank's "ρ(Λ) sets amplification," made learnable.

## DELIVERABLE 3 — Single best real source for the German/EU transition matrix T

**Eurostat `naio_10_cp1700` — "Symmetric input–output table at basic prices (product × product)," country = DE (Germany).**
- **URL:** https://ec.europa.eu/eurostat/databrowser/view/naio_10_cp1700/
- **Format:** TSV / CSV / SDMX (Data Browser export, or `eurostat`/`iotables` R packages, or the `pandasdmx`/`eurostat` Python clients).
- **Sectors:** **64 products** (CPA A*64 harmonised classification) — the right granularity for a national firm-graph backbone, and EU-harmonised so the same pipeline ingests any member state.
- **How to build T:** take the intermediate block **Z**, divide each column by sector total output → technical coefficients **A**; use **A** as the one-step propagator T (and `(I − A)⁻¹` for steady-state exposure).
- **Alternatives:** Destatis Fachserie 18 Reihe 2 (2020) at native **72×72** if you want maximum German detail; Destatis **12×12** as the smallest toy to wire the loop first; OECD ICIO (45 industries × 80 economies) when you go cross-border.

---

### Primary sources actually read (IDs)
Acemoglu/Carvalho/Ozdaglar/Tahbaz-Salehi 2012 *Econometrica* 80(5):1977–2016 · Gabaix 2011 *Econometrica* 79(3) · Carvalho & Tahbaz-Salehi 2019 *Ann. Rev. Econ.* 11 · Miller & Blair 2009 (Leontief inverse / Neumann series) · Battiston et al. 2012 *Sci. Rep.* 2:541 · Bardoscia/Battiston/Caccioli/Caldarelli 2015 *PLOS ONE* (arXiv:1504.01857) · Eisenberg & Noe 2001 *Mgmt Sci.* 47(2) · Lusch/Kutz/Brunton 2018 *Nat. Commun.* (arXiv:1712.09707) · Schmid 2010 *JFM* 656 · Williams/Kevrekidis/Rowley 2015 (arXiv:1408.4408) · Brunton/Budišić/Kaiser/Kutz 2022 (arXiv:2102.12086) · Colbrook/Mezić/Stepanenko 2024 (arXiv:2407.06312) · Fathi et al. 2023 (arXiv:2310.15386) · Li et al. 2020 FNO (arXiv:2010.08895) · Li et al. 2020 Graph Kernel Network (arXiv:2003.03485) · Kovachki et al. 2021 (arXiv:2108.08481) · Liu-Schiaffini et al. 2024 (arXiv:2402.16845) · Qin et al. 2024 (arXiv:2404.07200) · Kumar et al. 2024 (arXiv:2410.16858) · Laurière/Tangpi/Zhou 2024 graphon games (arXiv:2402.07365).
