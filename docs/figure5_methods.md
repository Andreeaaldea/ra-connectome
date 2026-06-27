# Figure 5 — RA projection-neuron firing model: methods, functions, results, legend

Reference implementation: [`src/models/tavares_rig.py`](../src/models/tavares_rig.py)
(model + rig) and [`src/models/make_figure5.py`](../src/models/make_figure5.py)
(reproducible figure driver). Output: `docs/figures/figure5.pdf` / `.png` plus
per-panel standalone figures.

All numbers are taken from the code or the run that produced the current figure.
Values that are **planning priors** (not measured or fit here) are flagged inline.
Channel/morphology provenance is quoted from the `.mod` headers and
`morphologies/RA1.provenance.json`.

---

## 1. Purpose and scope

A **single-compartment biophysical rig** that asks whether an adult zebra-finch RA
projection neuron (RAPN), driven by HVC (AMPA) and LMAN (NMDA) synaptic input,
reproduces the adult song-motor hallmark — **HVC-locked, sub-millisecond spike
timing** — and how that fidelity degrades as LMAN drive grows across behavioural
states. This is the **"adult reference, Reading-1"**: HVC + LMAN, **no inhibition**.
It is intentionally separate from the banked multicompartment `ra_pn_phase1.py`.

---

## 2. Model construction

### 2.1 Compartment and geometry
- One isopotential NEURON `Section`, `nseg = 1`, `cm = 1.0 µF/cm²`, `Ra = 150 Ω·cm`.
- RA1-sized cell: diam 60 µm, L = 11564/(π·60) = **61.349 µm** → lateral area
  11564 µm² → **C_m ≈ 115.6 pF** at cm = 1.
- 11564 µm² is the **capacitance-implied membrane area** of the RA1 reconstruction
  (NMO_268433; Zemel et al. 2023, eLife, DOI 10.7554/eLife.81992). The rig is
  **area-calibrated, not morphological** — a point neuron whose absolute
  capacitance matches the reconstruction. The `F ≈ 1.575` spine/truncation
  correction belongs to `ra_pn_phase1.py` and is **not** applied here.

### 2.2 Intrinsic channels (per-area densities, set in `build_cell`)

| Mechanism | Identity / provenance (`.mod` header) | Density |
|---|---|---|
| `nat` | Transient Na⁺, m³h, **Tavares 2026** Eq-10 reconstruction | 0.07 S/cm² |
| `kv31` | Kv3.1 high-threshold K⁺, **Tavares 2026** Eq-10 (`bn_gamma=-1e9` corrected gate) | 0.2 S/cm² |
| `na_resurgent` | Resurgent Na⁺, **ModelDB 127021 Golgi_NaR** (Botta 2010; Nieus / Solinas 2007) + **Zemel 2021** s-edits | 0.0022 S/cm² |
| `Kv1` | Kv1.1 low-threshold K⁺, m⁴ (**Akemann & Knoepfel 2006**; Zerr 1998) | 0.01 S/cm² |
| `Ih` | HCN (**Khaliq 2003**; Akemann & Knoepfel 2006), eh = −30 mV | 1.5e-5 S/cm² |
| `leak` | Na⁺ + K⁺ leak | gna 2.8e-5, gk 3.1e-5 S/cm² |

Reversals (no ion accumulation): `ENA = +68 mV`, `EK = −105 mV`, `eh = −30 mV`.
`celsius = 40 °C`. The transient-Na choice (`nat` vs Hay `NaTa_t`) is validated
separately: `nat` (SS-inactivation V½ ≈ −40 mV) fires from the depolarised baseline
where `NaTa_t` (V½ ≈ −66 mV) parks silent.

### 2.3 Synaptic inputs
- **HVC = AMPA** (NEURON built-in `Exp2Syn`): τ₁ = 1.0 ms, τ₂ = 5.0 ms, e = 0 mV.
  **N_HVC = 40**, total 11 nS → 0.275 nS/synapse.
- **LMAN = NMDA** (custom `POINT_PROCESS NMDA`): dual-exponential conductance gated
  by the **Jahr & Stevens (1990)** Mg²⁺ block `1/(1 + exp(−0.062·V)·[Mg]/3.57)`,
  [Mg] = 1.2 mM, e = 0 mV, base τ₁ = 5.6 ms, τ₂ = 77 ms (room-temp, ref 23 °C),
  scaled by Q10^((40−23)/10).
- **LMAN anatomy (corrected):** modelled as **2 independent axons** (LMAN→RA
  convergence ~2; Garst-Orozco 2014), carrying an HVC:LMAN synapse-count ratio of
  **~2:1** (Herrmann & Arnold 1991). The earlier "20:1 LICONN/canary prior" was
  misapplied and has been dropped. Total LMAN gmax is split equally across the N
  axons; each axon fires an independent Poisson train.

### 2.4 Drive and behavioural states
- **Holding bias −0.3 nA** throughout (suppresses spontaneous firing). 2 s settle,
  500 ms motif.
- **HVC (deterministic, identical every trial):** 8 bursts at
  [50,110,170,230,290,350,410,470] ms, each 4 presynaptic spikes at 650 Hz
  (Kozhevnikov & Fee adult intraburst rate).
- **LMAN (stochastic):** independent exponential-ISI Poisson trains per axon per
  trial; seed = `12345 + trial·10 + axon_idx`. Per-axon rate set to behavioural
  state: **rest ~10 Hz, directed ~21 Hz, undirected ~35 Hz** (Kao et al. 2008;
  Leonardo 2004), with 5 Hz as a sub-physiological anchor. FLAG: directed LMAN is
  song-locked in vivo; Poisson is a conservative (jitter-maximising) stand-in.
- **8 trials.** Events delivered by `NetCon.event()` after `finitialize`.

### 2.5 Per-burst readout
- Detector: upward crossings of **−10 mV**, 1 ms refractory.
- For each HVC command t_c, a **25 ms burst window** (t_c, t_c+25]. Per command:
  reliability (fraction of trials with ≥1 spike), **onset jitter** = SD across
  trials of the first-spike latency, mean spikes/burst.
- **Inter-burst spikes** = spikes in no command window (contamination measure).
- **Command-driven criterion:** reliability ≥ 0.9 **AND** inter-burst ≤ 4/trial.

### 2.6 Sweeps and operating point
- gmax ∈ {1, 3, 5, 7, 10} nS × rate ∈ {5, 10, 21, 35} Hz (Q10 = 2.5, N = 2).
- Q10 line ∈ {1, 2, 3}; convergence line N ∈ {2, 3, 4} — both at the operating point.
- **Operating point rule (biologically anchored):** directed singing = 21 Hz; take
  the **largest command-driven gmax at 21 Hz** (fallback to the next-lower rate if
  none qualifies). Physiological gmax anchors: **SF-derived ~5 nS** (94 pA / 40 mV
  × 2 axons) and **MAX-derived ~9.5 nS** (0.38 nA / 40 mV, bracketed by the 7 and
  10 nS rows).

### 2.7 How LMAN total gmax is calculated

LMAN total peak NMDA conductance is **not fit** — it is swept across a physiological
bracket derived from measured LMAN→RA EPSC amplitudes by Ohm's law:

```
g_peak = I_EPSC / (V_hold - E_NMDA)      with driving force (V_hold - E_NMDA) ~ 40 mV
```

- **SF (single-fibre) estimate ≈ 5 nS.** A single LMAN fibre EPSC of ~94 pA over a
  ~40 mV driving force → 94 pA / 40 mV ≈ 2.35 nS per fibre; × 2 convergent fibres
  (Garst-Orozco 2014) ≈ **4.7 nS ≈ 5 nS**.
- **MAX (compound) estimate ≈ 9.5 nS.** The maximal LMAN-evoked EPSC (all fibres
  recruited) of ~0.38 nA over ~40 mV → 0.38 nA / 40 mV ≈ **9.5 nS**.

The grid (1, 3, 5, 7, 10 nS) spans from sub-physiological to above the MAX estimate;
the **total** is split equally across the N independent axons (per-axon weight =
total/N), so convergence changes granularity, not total drive.

> FLAG — verify before formal use: the EPSC inputs (single-fibre ~94 pA, compound
> ~0.38 nA) and the ~40 mV driving-force assumption are planning values taken from
> the task brief, not yet checked against a primary source (likely Garst-Orozco 2014
> / Stark & Perkel 1999). Treat `# CITATION_NEEDED`.

---

## 3. Function reference

### `tavares_rig.py`
- `build_cell(na_mech="NaTa_t", soma_diam=60, soma_L=30)` — build the single
  compartment; insert intrinsic channels at fixed densities; select Na mechanism
  and geometry (defaults = 56.5 pF validation cylinder; RA1 uses 60 / 61.349).
- `run_protocol(amp_nA, settle_ms, record_ms, dt_ms, na_mech, soma_diam, soma_L)` —
  IClamp step protocol; returns the post-settle (t, v).
- `_spike_times`, `_first_ap_metrics`, `_crossings`, `_parks_at_minus40`,
  `_capacitance_pF`, `_save_trace` — analysis/IO helpers.

### `make_figure5.py`
- `q10_factor(q10)` → temperature factor `q10^((40−23)/10)`.
- `tau_eff(q10)` → Q10-scaled (τ₁, τ₂) for NMDA.
- `hvc_event_times()` → motif-aligned HVC presynaptic spike times (8 bursts × 4).
- `lman_poisson_times(seed, rate_hz)` → one axon's Poisson event times over the motif.
- `build_population(soma, tau1_eff, tau2_eff, n_lman)` → N_HVC Exp2Syn + n_lman NMDA.
- `detect_spikes(t, v, level=-10, refr_ms=1)` → refractory threshold crossings.
- `run_trial(trial_idx, total_gmax_ns, rate_hz, q10, drive_lman, n_lman=2)` → one
  trial; splits total gmax across n_lman independent seeded axons; returns spikes.
- `per_burst_readout(trials_spk)` → reliability, onset jitter, spikes/burst,
  inter-burst spikes, per-command detail, across the 8 trials.

Reproduce: `python src/models/make_figure5.py` (NEURON ≥ 8.2, Python 3.12,
fixed-step dt = 0.005 ms; mechanisms compiled from `tavares_mod` only).

---

## 4. Assumptions and limitations

- **No inhibition** — the central caveat; the project's inhibitory-gating
  hypothesis is not in this rig (adding it is the separate F3 step).
- **Point-neuron / isopotential** — no dendritic NMDA compartmentalisation; only
  capacitance is matched, not cable structure.
- **Synaptic counts/weights/rates are priors**, not fit: 2 LMAN axons, ~2:1
  synapse ratio, total gmax swept, behavioural rates from Kao 2008 / Leonardo 2004.
- **NMDA is a single-pool dual-exponential** (no GluN2A/2B split, no
  desensitisation); **Q10 and τ are unconstrained levers** (jitter spans
  0.18–0.90 ms across Q10 1–3 at the operating point).
- **Poisson LMAN** over-estimates jitter relative to song-locked directed LMAN.
- `na_resurgent` uses a 20 °C-reference Q10 (≈20× at 40 °C), not reconciled with
  the Eq-10 40 °C convention. Emergent R_in (~148 MΩ) runs ~20% below the
  183–190 MΩ target. Reconstructed `nat`/`kv31` carry documented `fabs`/`bn_gamma`
  resolutions. **Synthetic, not peer-reviewed.**

---

## 5. Results (current run)

- **Operating point = directed singing (3 nS, 21 Hz, 2 axons, Q10 2.5):** onset
  jitter **0.240 ms**, reliability 1.00, spikes/burst 3.88, inter-burst 2.88/trial.
  HVC-only baseline jitter = 0.000 ms (deterministic) — all jitter is LMAN-injected.
- **Behavioural-state boundary (key finding):** command-driven gmax is
  **rest 10 Hz → {1,3,5,7} nS, directed 21 Hz → {1,3} nS, undirected 35 Hz → {1} nS**.
  At physiological LMAN strength (SF ~5 nS; MAX ~7–10 nS) the cell is **already
  contaminated at the directed rate** — the command-driven/contaminated boundary
  falls **below** 21 Hz, not between directed and undirected. So an **un-inhibited**
  adult RAPN cannot hold HVC-command fidelity at realistic LMAN strength even during
  directed singing — motivating the inhibitory gate (F3).
- **12/20** grid points command-driven. Q10 at OP: jitter 0.902 / 0.396 / 0.175 ms
  for Q10 1 / 2 / 3 (faster NMDA → cleaner). Convergence N = 2/3/4: jitter
  0.24 / 0.29 / 0.23 ms — negligible effect; N = 2 is conservative.

---

## 6. Figure legends

### 6.1 Figure 5 — `figure5.pdf` / `.png` (reproduce: `make_figure5.py`)

**Figure 5. Adult RAPN spike-timing: HVC command precision with bounded LMAN-NMDA
jitter.** A single-compartment, area-calibrated RA projection neuron (RA1; ~115.6 pF;
Zemel 2023 morphology NMO_268433), driven by 40 HVC AMPA synapses (`Exp2Syn`, 11 nS
total; 8 bursts of 4 spikes at 650 Hz) and 2 independent LMAN NMDA axons (Jahr–Stevens
Mg²⁺ block), held at −0.3 nA, **without inhibition**. Spikes detected as −10 mV upward
crossings (1 ms refractory); per command a 25 ms window gives onset latency (→ jitter),
reliability and spikes/burst; "inter-burst" = spikes outside any command window.

- **(A) Operating point — conductance trace over raster.** Two x-aligned sub-panels
  sharing the motif-time axis. *Top:* membrane potential (Vm, dark; left axis) of one
  representative trial with the total **g_AMPA (HVC, blue)** and **g_NMDA (LMAN, red)**
  conductances (right axis, nS) — AMPA gives the fast per-command transients, NMDA the
  small slow Mg-gated component. *Bottom:* spike raster (black ticks = *evoked spike*)
  over 8 trials. Both at the operating point (directed singing: LMAN 3 nS total,
  21 Hz/axon, 2 axons, Q10 2.5); light grey verticals = *HVC command time* (8 commands);
  the blue shaded column marks the command (290 ms) magnified in **A'**. Header line:
  reliability 1.00, 3.88 spikes/burst, onset jitter 0.240 ms (mean over commands), vs a
  deterministic 0.000 ms HVC-only baseline.
- **(A') Inset of A.** The blue-shaded 290 ms command, re-plotted as t − t_c across the
  8 trials (blue ticks), so the trial-to-trial spread of first-spike onset (the jitter)
  is visible directly.
- **(B) Onset-jitter map.** Colour = onset jitter (ms; colourbar right) over LMAN total
  conductance (rows 1/3/5/7/10 nS) × per-axon firing rate (columns), the x-axis
  annotated by behavioural state (5; 10 rest; 21 directed; 35 undirected; Kao 2008,
  Leonardo 2004). **Red square outline** = "HVC-linked" cell (command-driven:
  reliability ≥ 0.9 AND inter-burst ≤ 4/trial); **gold star** = operating point (legend
  above panel; the operating-point cell value is drawn in black on top of the star).
  Dotted
  lines mark the physiological conductance estimates **SF ~5 nS** and **MAX ~9.5 nS**
  (see §2.7). The command-driven region shrinks as rate rises; at physiological gmax the
  cell is already contaminated at the directed rate.
- **(C) Jitter vs NMDA Q10** at the operating point (points = onset jitter; dashed =
  ~0.3 ms adult target, Leonardo & Fee), each point annotated with the effective τ₂.
- **(D) Jitter vs LMAN convergence.** Onset jitter (teal, left axis) and inter-burst
  contamination (grey squares, right axis) vs number of independent LMAN axons at fixed
  total conductance; convergence has little effect, so the 2-axon model is conservative.

All drive is synthetic; directed LMAN is song-locked in vivo, so the Poisson assumption
is jitter-conservative. Not a peer-reviewed model.

### 6.2 Operating-point conductance trace — `figure5_conductance_trace.pdf` / `.png`
(reproduce: `make_conductance_trace.py`)

**Membrane potential and synaptic conductances at the Figure-5 operating point
(directed singing: LMAN 3 nS, 21 Hz, 2 axons, Q10 2.5; no inhibition).** AMPA = HVC
(`Exp2Syn`); NMDA = LMAN (Jahr–Stevens). g_AMPA is the sum over all 40 HVC synapses;
g_NMDA the sum over the 2 LMAN axons.

- **(A) Full motif (one trial).** Vm (dark, left axis) with the 8 command-evoked bursts;
  **g_AMPA in blue** and **g_NMDA in red** (right axis, nS). AMPA gives fast per-command
  transients; NMDA is the small, slow, Mg-gated sustained component. Grey verticals =
  HVC command times (legend top-right).
- **(B) Single command (290 ms) across 8 trials, jitter highlighted.** Individual-trial
  Vm overlaid (grey); each trial's first-spike onset marked (orange ▾) at the −10 mV
  detector line (dotted). The **gold band** spans the min→max first-spike onset at this
  command (its own SD annotated). The boxed text gives the **Figure-5 onset jitter
  (0.240 ms, mean over the 8 commands)** — the headline metric, synced to Figure 5;
  the single-command SD differs because it is one command, not the average. Trial-0
  g_AMPA (blue) and g_NMDA (red) overlaid (right axis).

### 6.3 Standalone panels
`figure5_raster`, `figure5_burst_zoom`, `figure5_jitter_heatmap`, `figure5_q10`,
`figure5_convergence` (each `.pdf` + `.png`) are the individual Figure-5 panels
re-emitted as standalone figures with the same data, legends, and honesty banner.
