# Figure 5 — RA projection-neuron firing model: methods, assumptions, limitations, results

Reference implementation: [`src/models/tavares_rig.py`](../src/models/tavares_rig.py)
(model + rig) and [`src/models/make_figure5.py`](../src/models/make_figure5.py)
(reproducible figure). Figure output: `docs/figures/figure5.pdf` / `.png`.

All numbers below are taken from the code or the validation runs that produced
Figure 5. Values that are **planning assumptions** (priors, not measured or
fit here) are flagged inline. Channel/morphology provenance is quoted from the
`.mod` headers and `morphologies/RA1.provenance.json`.

---

## 1. Purpose and scope

A **single-compartment biophysical rig** testing whether an adult zebra-finch RA
projection neuron (RAPN), driven by HVC (AMPA) and LMAN (NMDA) synaptic input,
reproduces the adult song-motor hallmark: **HVC-locked, sub-millisecond spike
timing** with LMAN adding only bounded jitter. This is the **"Reading-1"
reference** — HVC + LMAN, **no inhibition**. It is intentionally separate from
the banked multicompartment `ra_pn_phase1.py` work and does not import or modify
it.

---

## 2. Model construction

### 2.1 Compartment and geometry
- One isopotential NEURON `Section`, `nseg = 1`, `cm = 1.0 µF/cm²`,
  `Ra = 150 Ω·cm` (irrelevant at `nseg=1`).
- Geometry selectable via `build_cell(soma_diam, soma_L)`:
  - **Validation cylinder:** 60 × 30 µm → lateral area 5654.9 µm² → **56.5 pF**.
  - **RA1-sized cell (Figure 5):** diam 60 µm, L = 11564/(π·60) = **61.349 µm**
    → area 11564 µm² → **115.6 pF** at cm = 1.
- The 11564 µm² / 115.6 pF target is the **capacitance-implied membrane area**
  of the RA1 reconstruction (NMO_268433; Zemel et al. 2023, eLife,
  DOI 10.7554/eLife.81992). The rig is **area-calibrated, not morphological** —
  a point neuron whose absolute capacitance matches the reconstruction.
- **The `F ≈ 1.575` spine/slice-truncation correction is NOT applied here.**
  That factor belongs to the multicompartment `ra_pn_phase1.py` (it scales `cm`
  / `g_pas` to recover real C_m from a truncated skeleton). This rig instead
  sizes the compartment **by area**, so `cm` stays exactly 1.0.

### 2.2 Intrinsic channels (per-area densities, as set in `build_cell`)

| Mechanism | Identity / provenance (from `.mod` header) | Density | Notes |
|---|---|---|---|
| `nat` | Transient Na⁺, m³h, **Tavares 2026** Eq-10 rate reconstruction | 0.07 S/cm² | **Na used for Fig 5**; SS-inactivation V½ ≈ −40 mV |
| `NaTa_t` | **Hay et al. 2011** transient Na⁺ (kinetics ref. Colbert & Pan 2002) | 0.07 S/cm² | Alternative — rejected (see §5) |
| `kv31` | Kv3.1 high-threshold K⁺, **Tavares 2026** Eq-10 reconstruction | 0.2 S/cm² | `bn_gamma = −1e9` (corrected gate; literal +1e9 inverts it) |
| `na_resurgent` | Resurgent Na⁺, **ModelDB 127021 Golgi_NaR** (Botta et al. 2010; orig. T. Nieus / Solinas et al. 2007) + **Zemel et al. 2021** s-edits | 0.0022 S/cm² | `Q10 = 4.5` (20 °C ref), `Kalpha_s = −6.81881` |
| `Kv1` | Kv1.1 low-threshold K⁺, m⁴ (**Akemann & Knoepfel 2006**; Zerr et al. 1998) | 0.01 S/cm² | Table S4 |
| `Ih` | HCN (**Khaliq et al. 2003**; Akemann & Knoepfel 2006) | 1.5e-5 S/cm² | `eh = −30 mV` |
| `leak` | Na⁺ + K⁺ leak | gna 2.8e-5, gk 3.1e-5 S/cm² | reversals overridden (§2.3) |

Two reconstructed channels required documented interpretive fixes:
`nat`/`kv31` take `fabs()` of the Eq-10 rate (the literal signed form yields
negative time constants → divergence), and `kv31` uses the corrected
`bn_gamma = −1e9` (the literal `+1e9` inverts the activation gate and clamps the
cell to E_K). Both are flagged in-mod.

### 2.3 Reversal potentials and temperature
- **Fixed reversals** (no ion accumulation): `ENA = +68 mV`, `EK = −105 mV`,
  applied to the HH channels and to the leak (`leak.ena_l`, `leak.ek_l`
  overridden), `eh = −30 mV`.
- `celsius = 40 °C` throughout (songbird body temperature).

### 2.4 Synaptic inputs
- **HVC = AMPA**, NEURON built-in `Exp2Syn`: τ₁ = 1.0 ms, τ₂ = 5.0 ms, e = 0 mV.
  **N_HVC = 40**, total target 11 nS → 0.275 nS/synapse.
- **LMAN = NMDA**, custom `POINT_PROCESS NMDA` (copied byte-for-byte into
  `tavares_mod`): dual-exponential conductance gated by the **Jahr & Stevens
  (1990)** Mg²⁺ block `1/(1 + exp(−0.062·V)·[Mg]/3.57)`, [Mg] = 1.2 mM,
  e = 0 mV, base τ₁ = 5.6 ms, τ₂ = 77 ms. **N_LMAN = 2**, total target 10 nS
  → 5 nS/synapse. **20:1 HVC:LMAN** ratio (LICONN structural prior).
- Both attach at `soma(0.5)`; single compartment ⇒ inputs intermingle by
  construction, distinguished only by receptor type.
- **Q10 on NMDA kinetics:** both τ scaled by `Q10^((40−23)/10)`, **23 °C
  reference** (midpoint of the 22–25 °C recording range; FLAG). At the operating
  Q10 = 2.5 → τ₁ = 1.18 ms, τ₂ = 16.2 ms.

### 2.5 Drive design (Figure 5)
- **Holding bias −0.3 nA** for the whole run (suppresses spontaneous firing;
  analogous to a Tavares pre-song −200 pA hold).
- 2 s settle, then a 500 ms "motif."
- **HVC (deterministic, identical every trial):** 8 bursts at
  [50, 110, 170, 230, 290, 350, 410, 470] ms, each 4 presynaptic spikes at
  650 Hz (adult intraburst rate; Kozhevnikov & Fee). FLAG: simplified motif
  (adult is ~8–12 bursts).
- **LMAN (stochastic):** independent Poisson trains per synapse per trial,
  exponential ISIs, seeded `12345 + trial·10 + syn_idx` (reproducible). FLAG:
  20 Hz is an assumed adult value.
- **8 trials.** Events delivered via `NetCon.event()` after `finitialize`
  (VecStim unavailable in this NEURON build).

### 2.6 Spike detection and readout
- Detector: upward crossings of **−10 mV**, 1 ms refractory (catches attenuated
  burst spikes, rejects sub-threshold NMDA bumps).
- **Per-burst readout** (the metric Figure 5 uses): for each command t_c, a
  **25 ms window** (t_c, t_c + 25]. Per command across trials: reliability
  (fraction of trials with ≥1 spike), **onset jitter** = SD of first-spike
  latency, mean spikes/burst. **Inter-burst spikes** = spikes in no command
  window (free-running / contamination measure).

### 2.7 Software and reproducibility
- NEURON ≥ 8.2 + Python 3.12; fixed-step `dt = 0.005 ms`. Mechanisms compiled
  from `tavares_mod` **only** (loading the banked `src/models/mod` too would
  double-register channels). `make_figure5.py` regenerates `figure5.pdf` /
  `.png` end-to-end.

---

## 3. Assumptions

1. **Point-neuron / isopotential.** No dendritic filtering; no spatial
   segregation of HVC vs LMAN. (Voltage dynamics are empirically area-invariant —
   §5 — so geometry only sets the nA↔density mapping.)
2. **Fixed ionic reversals** (no Na/K accumulation; Tavares lets them drift).
3. **Channel reconstructions are faithful** — `nat`/`kv31` are reconstructed
   from Tavares Eq-10 table parameters with the `fabs`/`bn_gamma` resolutions
   above; these are interpretive choices, not validated kinetics.
4. **NMDA is a single-pool dual-exponential** with Jahr-Stevens block — no
   GluN2A/2B split, no desensitization/saturation; NetCon weight scales peak g
   linearly.
5. **Synapse counts/weights are planning priors**, not fit: 20:1 ratio (LICONN
   structural), totals 11 nS / 10 nS, LMAN 20 Hz, room-temp NMDA τ with assumed
   Q10.
6. **−0.3 nA hold** stands in for whatever keeps RAPNs hyperpolarized between
   commands in vivo.

---

## 4. Limitations

- **No inhibition.** This is the central caveat — "Reading-1" is HVC+LMAN only.
  The project's inhibitory-gating hypothesis is *not* in this rig; adding it (F3)
  is a separate, deliberate step.
- **No morphology.** A single compartment cannot capture dendritic NMDA
  compartmentalization — precisely where LMAN→PN integration is thought to act.
  Capacitance is matched; cable structure is not.
- **`na_resurgent` convention mismatch** — its Q10 uses a 20 °C reference
  (≈20× scaling at 40 °C) and it lacks the `dv` parameter; not reconciled with
  the Eq-10 40 °C convention.
- **Q10 / NMDA τ are unconstrained levers** — headline jitter depends strongly
  on them (0.15–0.71 ms across Q10 1–3).
- **Input resistance ~20% low** — emergent ≈ 148 MΩ vs a 183–190 MΩ target;
  untuned, reported only.
- **Reconstructed-channel ambiguities** (sign/`fabs`, `bn_gamma`) make the
  intrinsic set plausible, not validated.
- **Synthetic drive; not peer-reviewed.** Carried as an on-figure banner.

---

## 5. Results

**Channel validation.** `nat` steady-state inactivation V½ = **−40.24 mV**
(slope 2.5 mV), matching the ~−41 mV target and far depolarized of Hay `NaTa_t`
(~−66 mV). At the cell's depolarized baseline this leaves `nat` ~47% available
where `NaTa_t` is ~1% available, so **`nat` fires from baseline with no bias
while `NaTa_t` parks silently** — hence `nat` was selected.

**Area-sizing (isopotential check).** Rescaling 56.5 → 115.6 pF left every
spontaneous metric **identical to ~8 significant figures** (rate 132 Hz, AP peak
+27.2 mV, threshold −40.7 mV, half-width 0.151 ms), confirming area-invariant
dynamics. Emergent R_in ≈ 148 MΩ (leak-dominated), ~20% below target.

**Synapse validation.** A single 1 nS AMPA event gave a +2.25 mV EPSP (rise
5.3 ms, half-decay 19 ms); a single NMDA event +0.41 mV (rise 23 ms, half-decay
72 ms) — smaller/slower, as expected under Mg block at −65 mV. The **Mg gate
matched Jahr-Stevens to ~1e-11** when evaluated at the actual clamped voltage,
with the canonical J-shaped NMDA I–V (most-inward near −20 mV).

**Figure 5 — operating point (LMAN 3 nS, 20 Hz, Q10 2.5):**
- Onset jitter **0.174 ms**, reliability **1.00**, **3.88 spikes/burst**,
  inter-burst **3.0 ± 1.4 / trial**.
- HVC-only baseline jitter **0.000 ms** (deterministic) — all timing variability
  is LMAN-injected.
- **8 of 9** grid points (gmax ∈ {1,3,5} nS × rate ∈ {5,10,20} Hz) satisfy the
  adult criterion (reliability ≥ 0.9 AND inter-burst ≤ 4); only 5 nS / 20 Hz
  fails.
- Jitter across Q10 at the operating point: **0.148–0.710 ms**; the
  command-driven sub-range (Q10 2–3) is **0.148–0.298 ms**, straddling the
  ~0.3 ms adult target (Leonardo & Fee).

**Headline.** An area-calibrated single-compartment RAPN with Tavares-style
intrinsics, driven by structurally-realistic HVC(AMPA)+LMAN(NMDA) input and
**no inhibition**, already reproduces reliable, HVC-command-locked bursts with
sub-millisecond-to-~0.3 ms LMAN-induced jitter — but only once NMDA decay is
fast enough (Q10 ≥ 2).

**Methodological note.** An earlier "command-locked fraction" metric (single
10 ms window, fraction of *all* spikes) produced a false negative — it
undercounts a cell that legitimately fires a multi-spike burst per command. The
**per-burst readout (25 ms window)** is the correct lens for a bursting cell and
is what Figure 5 reports.
