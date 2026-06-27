"""make_figure5.py -- single reproducible script for Figure 5.

Adult RAPN spike-timing: HVC command precision with bounded LMAN-NMDA jitter.

Reuses the tavares_rig RA1 nat cell + the 5b-iii per-burst readout EXACTLY.
Swept variables ONLY: LMAN gmax, LMAN rate, NMDA Q10. Loads ONLY tavares_mod.
Does NOT modify the rig, ra_pn_phase1.py, banked work, or any .mod content.

Run:  python src/models/make_figure5.py
Out:  docs/figures/figure5.pdf  (vector)  +  docs/figures/figure5.png  (150 dpi)
"""

from __future__ import annotations

import glob
import math
import os

import numpy as np
from neuron import h

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
import sys  # noqa: E402

sys.path.insert(0, _THIS_DIR)
import tavares_rig as rig  # noqa: E402

# ------------------------------------------------------------------ load mechs
h.load_file("stdrun.hoc")
_libs = glob.glob(os.path.join(_THIS_DIR, "tavares_mod", "**", "libnrnmech.so"), recursive=True)
if not hasattr(h, "NMDA"):
    for _lib in _libs:
        h.nrn_load_dll(_lib)
        if hasattr(h, "NMDA"):
            break
for _m in ("nat", "kv31", "leak", "na_resurgent", "Kv1", "Ih", "NaTa_t", "NMDA"):
    if not hasattr(h, _m):
        raise RuntimeError(f"mechanism {_m} not loaded; compile tavares_mod first. libs={_libs}")

# ===================== FIXED 5b-i/5b-iii PARAMETERS (reused EXACTLY) =====================
N_HVC, N_LMAN = 40, 2                       # 20:1 (LICONN prior)
HVC_TAU1, HVC_TAU2, HVC_E = 1.0, 5.0, 0.0   # HVC AMPA (Exp2Syn)
W_HVC_US = (11.0 / N_HVC) * 1e-3
LMAN_TAU1_BASE, LMAN_TAU2_BASE = 5.6, 77.0  # NMDA room-temp taus (ref 23C)
LMAN_E, LMAN_MG = 0.0, 1.2
RA1_DIAM, RA1_L = 60.0, 11564.0 / (math.pi * 60.0)   # ~115.6 pF (Zemel NMO_268433)

MOTIF_MS = 500
SETTLE_MS = 2000
HOLD_NA = -0.3
HVC_BURST_TIMES_MS = [50, 110, 170, 230, 290, 350, 410, 470]
HVC_BURST_NSPK = 4
HVC_INTRABURST_HZ = 650
N_TRIALS = 8
BASE_SEED = 12345
DT = 0.005
HVC_INTERVAL = 1000.0 / HVC_INTRABURST_HZ
BURST_WIN_MS = 25.0

Q10_REF_C, TEMP_C = 23.0, 40.0
Q10_OP = 2.5                                 # operating-point Q10
GMAX_LIST = [1.0, 3.0, 5.0, 7.0, 10.0]       # extended; ~5 nS SF-derived, ~9.5 nS MAX-derived
RATE_LIST = [5, 10, 21, 35]                   # 10=rest, 21=directed, 35=undirected (Kao 2008;
#                                              Leonardo 2004); 5 = sub-physiological low anchor
RATE_DIRECTED = 21                            # directed-singing operating-point rate
Q10_BAND = [1.0, 2.0, 3.0]
CONV_LIST = [2, 3, 4]                         # LMAN convergence: independent inputs (axons)
INSET_TC = 290                               # burst zoomed in panel A inset
# OP_GMAX / OP_RATE are assigned AFTER the B-grid by the operating-point rule.


def q10_factor(q10):
    return q10 ** ((TEMP_C - Q10_REF_C) / 10.0)


def tau_eff(q10):
    f = q10_factor(q10)
    return LMAN_TAU1_BASE / f, LMAN_TAU2_BASE / f


# ------------------------------------------------------------------ drive
def hvc_event_times():
    ev = []
    for tc in HVC_BURST_TIMES_MS:
        for k in range(HVC_BURST_NSPK):
            ev.append(tc + k * HVC_INTERVAL)
    return np.array(sorted(ev))


def lman_poisson_times(seed, rate_hz):
    rng = np.random.default_rng(seed)
    out, t = [], 0.0
    mean_isi = 1000.0 / rate_hz
    while True:
        t += rng.exponential(mean_isi)
        if t >= MOTIF_MS:
            break
        out.append(t)
    return np.array(out)


def build_population(soma, tau1_eff, tau2_eff, n_lman):
    hvc = []
    for _ in range(N_HVC):
        s = h.Exp2Syn(soma(0.5)); s.tau1 = HVC_TAU1; s.tau2 = HVC_TAU2; s.e = HVC_E
        hvc.append(s)
    lman = []
    for _ in range(n_lman):
        s = h.NMDA(soma(0.5))
        s.tau1 = tau1_eff; s.tau2 = tau2_eff; s.e = LMAN_E; s.mg = LMAN_MG
        lman.append(s)
    return hvc, lman


def detect_spikes(t, v, level=-10.0, refr_ms=1.0):
    times, last = [], -1e9
    for i in range(len(v) - 1):
        if v[i] < level <= v[i + 1] and v[i + 1] != v[i]:
            tc = t[i] + (level - v[i]) / (v[i + 1] - v[i]) * (t[i + 1] - t[i])
            if tc - last >= refr_ms:
                times.append(tc)
                last = tc
    return np.array(times)


def run_trial(trial_idx, total_gmax_ns, rate_hz, q10, drive_lman, n_lman=N_LMAN):
    tau1_eff, tau2_eff = tau_eff(q10)
    soma = rig.build_cell(na_mech="nat", soma_diam=RA1_DIAM, soma_L=RA1_L)
    hvc, lman = build_population(soma, tau1_eff, tau2_eff, n_lman)
    bias = h.IClamp(soma(0.5)); bias.delay = 0.0; bias.dur = SETTLE_MS + MOTIF_MS; bias.amp = HOLD_NA
    keep = [soma, hvc, lman, bias]
    hvc_ncs = [h.NetCon(None, s) for s in hvc]
    for nc in hvc_ncs:
        nc.delay = 0.0; nc.weight[0] = W_HVC_US
    # LMAN convergence: n_lman independent inputs, each carrying total_gmax/n_lman,
    # firing at the per-axon rate with its own seed (seed scheme unchanged).
    w_lman_us = (total_gmax_ns / n_lman) * 1e-3
    lman_ncs, levs = [], []
    for si, s in enumerate(lman):
        seed = BASE_SEED + trial_idx * 10 + si
        levs.append(lman_poisson_times(seed, rate_hz))
        nc = h.NetCon(None, s); nc.delay = 0.0; nc.weight[0] = w_lman_us
        lman_ncs.append(nc)
    keep += [hvc_ncs, lman_ncs]
    tv = h.Vector().record(h._ref_t)
    vv = h.Vector().record(soma(0.5)._ref_v)
    h.dt = DT
    h.finitialize(-70.0)
    for nc in hvc_ncs:
        for te in hvc_event_times():
            nc.event(SETTLE_MS + te)
    if drive_lman:
        for nc, evs in zip(lman_ncs, levs):
            for te in evs:
                nc.event(SETTLE_MS + te)
    h.continuerun(SETTLE_MS + MOTIF_MS)
    t, v = np.asarray(tv), np.asarray(vv)
    post = t >= SETTLE_MS
    return detect_spikes(t[post] - SETTLE_MS, v[post])


def per_burst_readout(trials_spk):
    per_cmd = {}
    for tc in HVC_BURST_TIMES_MS:
        onsets, nspk = [], []
        for spk in trials_spk:
            win = spk[(spk > tc) & (spk <= tc + BURST_WIN_MS)]
            if win.size:
                onsets.append(win[0] - tc)
            nspk.append(win.size)
        rel = sum(1 for n in nspk if n >= 1) / N_TRIALS
        jit = float(np.std(onsets, ddof=1)) if len(onsets) >= 6 else float("nan")
        per_cmd[tc] = {"rel": rel, "jit": jit, "spb": float(np.mean(nspk)),
                       "onsets": onsets}
    inter = []
    for spk in trials_spk:
        n_in = sum(1 for s in spk
                   if any(tc < s <= tc + BURST_WIN_MS for tc in HVC_BURST_TIMES_MS))
        inter.append(spk.size - n_in)
    jits = [d["jit"] for d in per_cmd.values() if d["rel"] >= 6 / N_TRIALS and not math.isnan(d["jit"])]
    return {
        "per_cmd": per_cmd,
        "mean_rel": float(np.mean([d["rel"] for d in per_cmd.values()])),
        "mean_jit": float(np.mean(jits)) if jits else float("nan"),
        "mean_spb": float(np.mean([d["spb"] for d in per_cmd.values()])),
        "inter_mean": float(np.mean(inter)), "inter_sd": float(np.std(inter, ddof=1)),
        "trials": trials_spk,
    }


def run_trial_trace(trial_idx, total_gmax_ns, rate_hz, q10, n_lman=N_LMAN):
    """Like run_trial but also records Vm and total AMPA/NMDA conductance (for the
    panel-A trace). Returns motif-aligned (t, Vm, g_AMPA_nS, g_NMDA_nS). Same model,
    drive, and seeds as run_trial -- only extra recordings."""
    tau1_eff, tau2_eff = tau_eff(q10)
    soma = rig.build_cell(na_mech="nat", soma_diam=RA1_DIAM, soma_L=RA1_L)
    hvc, lman = build_population(soma, tau1_eff, tau2_eff, n_lman)
    bias = h.IClamp(soma(0.5))
    bias.delay, bias.dur, bias.amp = 0.0, SETTLE_MS + MOTIF_MS, HOLD_NA
    keep = [soma, hvc, lman, bias]
    hvc_ncs = [h.NetCon(None, s) for s in hvc]
    for nc in hvc_ncs:
        nc.delay, nc.weight[0] = 0.0, W_HVC_US
    w_lman_us = (total_gmax_ns / n_lman) * 1e-3
    lman_ncs, levs = [], []
    for si, s in enumerate(lman):
        levs.append(lman_poisson_times(BASE_SEED + trial_idx * 10 + si, rate_hz))
        nc = h.NetCon(None, s)
        nc.delay, nc.weight[0] = 0.0, w_lman_us
        lman_ncs.append(nc)
    keep += [hvc_ncs, lman_ncs]
    tv = h.Vector().record(h._ref_t)
    vv = h.Vector().record(soma(0.5)._ref_v)
    g_ampa1 = h.Vector().record(hvc[0]._ref_g)          # all 40 HVC identical -> x40
    g_nmda = [h.Vector().record(s._ref_g) for s in lman]
    h.dt = DT
    h.finitialize(-70.0)
    for nc in hvc_ncs:
        for te in hvc_event_times():
            nc.event(SETTLE_MS + te)
    for nc, evs in zip(lman_ncs, levs):
        for te in evs:
            nc.event(SETTLE_MS + te)
    h.continuerun(SETTLE_MS + MOTIF_MS)
    t = np.asarray(tv)
    post = t >= SETTLE_MS
    tm = t[post] - SETTLE_MS
    v = np.asarray(vv)[post]
    g_a = N_HVC * np.asarray(g_ampa1)[post] * 1e3       # uS -> nS
    g_n = np.sum([np.asarray(g)[post] for g in g_nmda], axis=0) * 1e3
    return tm, v, g_a, g_n


# ===================================================================== COMPUTE
print("=" * 80)
print("make_figure5.py  |  computing (RA1 nat cell, per-burst readout)")
print("=" * 80)
print(f"tau_eff per Q10 (ref {Q10_REF_C}C -> op {TEMP_C}C):")
for q in sorted(set(Q10_BAND + [Q10_OP])):
    t1, t2 = tau_eff(q)
    print(f"  Q10={q:.1f}: factor={q10_factor(q):.3f}  tau1_eff={t1:.3f} ms  tau2_eff={t2:.3f} ms")

# (a) P0 HVC-only at Q10_OP
print("\n(a) P0 HVC-only (LMAN silent), Q10=2.5")
P0 = per_burst_readout([run_trial(ti, 0.0, 20, Q10_OP, drive_lman=False) for ti in range(N_TRIALS)])
print(f"    reliability {P0['mean_rel']:.2f} | onset jitter {P0['mean_jit']:.3f} ms | "
      f"spk/burst {P0['mean_spb']:.2f} | inter-burst {P0['inter_mean']:.2f}/trial")

# (b) gmax x rate grid at Q10_OP, convergence N=2
print("\n(b) gmax x rate grid @ Q10=2.5, N=2 inputs  [jitter(ms) | reliab | inter-burst/trial]")
GRID = {}
for gmax in GMAX_LIST:
    cells = []
    for rate in RATE_LIST:
        r = per_burst_readout(
            [run_trial(ti, gmax, rate, Q10_OP, True, n_lman=N_LMAN) for ti in range(N_TRIALS)]
        )
        GRID[(gmax, rate)] = r
        cells.append(f"r{rate}: {r['mean_jit']:.3f}|{r['mean_rel']:.2f}|{r['inter_mean']:.2f}")
    print(f"    gmax {gmax:>5} nS  " + "   ".join(cells))

# explicit 5x4 arrays (rows = GMAX_LIST, cols = RATE_LIST)
J = np.array([[GRID[(g, rt)]["mean_jit"] for rt in RATE_LIST] for g in GMAX_LIST])
INTER = np.array([[GRID[(g, rt)]["inter_mean"] for rt in RATE_LIST] for g in GMAX_LIST])
qual = np.array([[GRID[(g, rt)]["mean_rel"] >= 0.9 and GRID[(g, rt)]["inter_mean"] <= 4.0
                  for rt in RATE_LIST] for g in GMAX_LIST])


def _print_grid(name, arr, fmt):
    print(f"\n  {name} (rows gmax {GMAX_LIST}, cols rate {RATE_LIST}):")
    for gi, g in enumerate(GMAX_LIST):
        print(f"    {g:>5} nS  " + "  ".join(fmt(arr[gi, j]) for j in range(len(RATE_LIST))))


_print_grid("onset jitter (ms)", J, lambda x: f"{x:7.3f}")
_print_grid("inter-burst spikes/trial", INTER, lambda x: f"{x:7.2f}")
print("\n  command-driven mask (reliab>=0.9 AND inter-burst<=4):")
for gi, g in enumerate(GMAX_LIST):
    print(f"    {g:>5} nS  "
          + "  ".join(("  yes" if qual[gi, j] else "   . ") for j in range(len(RATE_LIST))))

command_driven = [(g, rt) for (g, rt), r in GRID.items()
                  if r["mean_rel"] >= 0.9 and r["inter_mean"] <= 4.0]
if not command_driven:
    raise SystemExit("STOP: no command-driven grid point (reliab>=0.9 AND inter-burst<=4).")


def _driven_rates(g):
    return [rt for rt in RATE_LIST if (g, rt) in command_driven]


def _driven_gmax(rate):
    return [g for g in GMAX_LIST if (g, rate) in command_driven]


# operating-point rule (biologically anchored): directed singing = 21 Hz, take the
# LARGEST command-driven gmax at 21 Hz; if none, fall back to the next-lower rate.
_directed_gmax = _driven_gmax(RATE_DIRECTED)
if _directed_gmax:
    OP_GMAX, OP_RATE = max(_directed_gmax), RATE_DIRECTED
    OP_STATE = "directed singing"
    print(f"\n  OPERATING POINT (directed singing @ {RATE_DIRECTED} Hz, largest "
          f"command-driven gmax): gmax {OP_GMAX} nS, rate {OP_RATE} Hz")
else:
    OP_GMAX = OP_RATE = None
    for _rt in sorted([r for r in RATE_LIST if r < RATE_DIRECTED], reverse=True):
        _cand = _driven_gmax(_rt)
        if _cand:
            OP_GMAX, OP_RATE = max(_cand), _rt
            break
    if OP_GMAX is None:
        raise SystemExit("STOP: no command-driven point at 21 Hz or any lower rate.")
    OP_STATE = f"fallback {OP_RATE} Hz"
    print(f"\n  OPERATING POINT FALLBACK: no command-driven gmax at {RATE_DIRECTED} Hz; "
          f"using largest command-driven gmax at next-lower rate -> "
          f"gmax {OP_GMAX} nS, rate {OP_RATE} Hz")
op_readout = GRID[(OP_GMAX, OP_RATE)]

print("\n  BEHAVIOURAL-STATE BOUNDARY:")
for _rt, _lbl in [(10, "rest"), (21, "directed"), (35, "undirected")]:
    print(f"    {_rt:>2} Hz ({_lbl:<10}): command-driven gmax = {_driven_gmax(_rt)} nS")
print(f"    SF est  5 nS: command-driven at rates {_driven_rates(5.0)} Hz")
print(f"    MAX est ~9.5 nS (bracket 7 & 10 nS): 7 nS at {_driven_rates(7.0)} Hz, "
      f"10 nS at {_driven_rates(10.0)} Hz")
for _g, _name in [(5.0, "SF ~5 nS"), (7.0, "MAX-low 7 nS"), (10.0, "MAX-high 10 nS")]:
    _dir_ok = (_g, 21) in command_driven
    _und_ok = (_g, 35) in command_driven
    _between = _dir_ok and not _und_ok
    print(f"    {_name:<13}: directed(21) {'OK' if _dir_ok else 'contaminated'}, "
          f"undirected(35) {'OK' if _und_ok else 'contaminated'}  -> "
          f"boundary between directed & undirected: {_between}")

# (c) Q10 line at the operating point (convergence N=2)
print("\n(c) Q10 line at operating point  [jitter | inter-burst | tau2_eff]")
QLINE = {}
for q in Q10_BAND:
    QLINE[q] = per_burst_readout(
        [run_trial(ti, OP_GMAX, OP_RATE, q, True, n_lman=N_LMAN) for ti in range(N_TRIALS)]
    )
    _, t2 = tau_eff(q)
    print(f"    Q10={q:.1f}: jitter {QLINE[q]['mean_jit']:.3f} ms | "
          f"inter-burst {QLINE[q]['inter_mean']:.2f} | tau2_eff {t2:.2f} ms")
jitter_q10 = [QLINE[q]["mean_jit"] for q in Q10_BAND]
interburst_q10 = [QLINE[q]["inter_mean"] for q in Q10_BAND]
tau2_q10 = [tau_eff(q)[1] for q in Q10_BAND]

# (d) convergence line at the operating point (Q10=2.5; total gmax & per-axon rate fixed)
print("\n(d) convergence line at operating point, Q10=2.5  [jitter | inter-burst]")
CLINE = {}
for n in CONV_LIST:
    CLINE[n] = per_burst_readout(
        [run_trial(ti, OP_GMAX, OP_RATE, Q10_OP, True, n_lman=n) for ti in range(N_TRIALS)]
    )
    print(f"    N={n} inputs: jitter {CLINE[n]['mean_jit']:.3f} ms | "
          f"inter-burst {CLINE[n]['inter_mean']:.2f}")
jitter_conv = [CLINE[n]["mean_jit"] for n in CONV_LIST]
interburst_conv = [CLINE[n]["inter_mean"] for n in CONV_LIST]

# ---- display-only bindings to existing computed values (no recompute) ----
BURST_TIMES = HVC_BURST_TIMES_MS
raster_spike_times = op_readout["trials"]
REL, SPB, JIT = op_readout["mean_rel"], op_readout["mean_spb"], op_readout["mean_jit"]
zoom_spike_times = [
    spk[(spk > INSET_TC) & (spk <= INSET_TC + BURST_WIN_MS)] - INSET_TC
    for spk in op_readout["trials"]
]
ZOOM_SD = op_readout["per_cmd"][INSET_TC]["jit"]
OP_ROW = GMAX_LIST.index(OP_GMAX)
OP_COL = RATE_LIST.index(OP_RATE)

# operating-point Vm + AMPA/NMDA conductance trace (trial 0) for the panel-A overlay
trace_t, trace_v, trace_ga, trace_gn = run_trial_trace(0, OP_GMAX, OP_RATE, Q10_OP)

# ===================================================================== FIGURE
# PLOTTING ONLY. Binds the script's already-computed arrays into panels; no
# simulation, parameter, or numeric metric is recomputed or altered here.
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

# (BURST_TIMES, raster_spike_times, REL/SPB/JIT, zoom_spike_times, ZOOM_SD, J, qual,
#  jitter_q10/tau2_q10, jitter_conv/interburst_conv, OP_ROW/OP_COL are bound in COMPUTE.)

fig = plt.figure(figsize=(14, 8.6))
gs = fig.add_gridspec(2, 6, height_ratios=[1.0, 1.05], hspace=0.5, wspace=1.7,
                      left=0.06, right=0.95, top=0.85, bottom=0.10)
# Panel A is split into a Vm/conductance trace (top) over the raster (bottom),
# sharing the motif-time x-axis so they align.
gsA = gs[0, 0:4].subgridspec(2, 1, height_ratios=[1.0, 1.3], hspace=0.12)
axTrace = fig.add_subplot(gsA[0])
axR = fig.add_subplot(gsA[1], sharex=axTrace)
axZ = fig.add_subplot(gs[0, 4:6])
axH = fig.add_subplot(gs[1, 0:2])
axQ = fig.add_subplot(gs[1, 2:4])
axN = fig.add_subplot(gs[1, 4:6])

# A (top) Vm + AMPA/NMDA conductance trace (trial 1), aligned over the raster
for tc in BURST_TIMES:
    axTrace.axvline(tc, color="0.85", lw=1, zorder=0)
axTrace.axvspan(INSET_TC - 2.5, INSET_TC + BURST_WIN_MS, color="#1f77b4", alpha=0.12, zorder=0)
axTrace.plot(trace_t, trace_v, color="0.15", lw=0.6, zorder=3, label="Vm")
axTrace.set_ylabel("Vm (mV)")
axTrace.tick_params(labelbottom=False)
axTg = axTrace.twinx()
axTg.plot(trace_t, trace_ga, color="#1f77b4", lw=0.9, label="g_AMPA (HVC)")
axTg.plot(trace_t, trace_gn, color="#d62728", lw=1.0, label="g_NMDA (LMAN)")
axTg.set_ylabel("g (nS)")
axTg.set_ylim(bottom=0)
axTrace.set_title(f"A   Operating point = {OP_STATE}: LMAN {OP_GMAX} nS, {OP_RATE} Hz, "
                  f"2 inputs, Q10 2.5", loc="left", fontweight="bold", pad=22)
axTrace.text(0, 1.04,
             f"reliability {REL:.2f}  |  spikes/burst {SPB:.2f}  |  onset jitter {JIT:.3f} ms "
             f" |  HVC-only baseline 0.000 ms (deterministic)",
             transform=axTrace.transAxes, fontsize=8, color="0.25")
_hTr, _lTr = axTrace.get_legend_handles_labels()
_hTg, _lTg = axTg.get_legend_handles_labels()
axTrace.legend(_hTr + _hTg, _lTr + _lTg, loc="upper right", fontsize=6.5,
               ncol=3, framealpha=0.9, handlelength=1.2, columnspacing=1.0)
for s in ("top",):
    axTrace.spines[s].set_visible(False)

# A (bottom) raster (operating point), x-aligned with the trace above
for i, tc in enumerate(BURST_TIMES):
    axR.axvline(tc, color="0.85", lw=1, zorder=0,
                label="HVC command time" if i == 0 else None)
axR.axvspan(INSET_TC - 2.5, INSET_TC + BURST_WIN_MS, color="#1f77b4", alpha=0.12,
            zorder=0, label="command shown in A' inset")
for tr, sp in enumerate(raster_spike_times):
    axR.plot(sp, np.full_like(sp, tr + 1), "|", color="k", ms=7, mew=1.1,
             label="evoked spike" if tr == 0 else None)
axR.set(xlim=(0, 500), ylim=(0.4, N_TRIALS + 0.6), xlabel="motif time (ms)", ylabel="trial")
axR.set_yticks(range(1, N_TRIALS + 1))
axR.legend(loc="lower right", fontsize=7, ncol=3, framealpha=0.95,
           handlelength=1.2, columnspacing=1.0, borderpad=0.3)

# A' zoom (inset of A)
for tr, sp in enumerate(zoom_spike_times):
    axZ.plot(sp, np.full_like(sp, tr + 1), "|", color="C0", ms=7, mew=1.1)
axZ.set(xlim=(0, BURST_WIN_MS), ylim=(0.4, N_TRIALS + 0.6), xlabel="t - t_c (ms)",
        ylabel="trial")
axZ.set_yticks(range(1, N_TRIALS + 1))
axZ.set_title("A'   inset of A: command @ 290 ms across trials (4 spikes/burst)",
              loc="left", fontsize=9, pad=24)

# B heatmap (J = 5x4 jitter grid; qual = command-driven mask)
im = axH.imshow(J, origin="lower", aspect="auto", cmap="viridis")
axH.set_xticks(range(4))
axH.set_xticklabels(["5", "10\n(rest)", "21\n(directed)", "35\n(undirected)"], fontsize=7.5)
axH.set_yticks(range(5))
axH.set_yticklabels([1, 3, 5, 7, 10])
axH.set_xlabel("LMAN rate (Hz)  ->  behavioural state")
axH.set_ylabel("LMAN gmax total (nS)")
axH.set_title("B   onset jitter; HVC-linked region outlined",
              loc="left", fontweight="bold", pad=24)
vmid = 0.5 * (np.nanmin(J) + np.nanmax(J))
for i in range(5):
    for j in range(4):
        is_op = (i == OP_ROW and j == OP_COL)
        axH.text(j, i, f"{J[i, j]:.2f}", ha="center", va="center",
                 color="black" if (is_op or J[i, j] >= vmid) else "white",
                 fontsize=8.5 if is_op else 7.5, fontweight="bold" if is_op else "normal",
                 zorder=6 if is_op else 3)
        if qual[i, j]:
            axH.add_patch(Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False,
                                    edgecolor="red", lw=2.0))
axH.plot(OP_COL, OP_ROW, marker="*", color="gold", ms=12, mec="k", mew=0.7, zorder=4)
axH.axhline(2, color="white", ls=":", lw=1.1)
axH.text(3.62, 2, "SF ~5", fontsize=6.5, color="0.25", va="center")
y95 = 3 + (9.5 - 7) / (10 - 7)
axH.axhline(y95, color="red", ls=":", lw=1.1)
axH.text(3.62, y95, "MAX ~9.5", fontsize=6.5, color="crimson", va="center")
cb = fig.colorbar(im, ax=axH, fraction=0.046, pad=0.30)
cb.set_label("onset jitter (ms)")
_b_handles = [
    Line2D([0], [0], marker="*", color="none", markerfacecolor="gold",
           markeredgecolor="k", markersize=11, label="operating point"),
    Line2D([0], [0], marker="s", color="none", markerfacecolor="none",
           markeredgecolor="red", markeredgewidth=2.0, markersize=11,
           label="HVC-linked"),
]
axH.legend(handles=_b_handles, loc="lower left", bbox_to_anchor=(0.0, 1.0),
           fontsize=6.5, framealpha=0.0, ncol=2, handlelength=1.0,
           columnspacing=1.0, borderpad=0.1)

# C Q10
axQ.plot([1, 2, 3], jitter_q10, "o-", color="crimson", ms=8, label="onset jitter")
axQ.axhline(0.3, ls="--", color="0.4", label="adult target ~0.3 ms")
for x, y, t in zip([1, 2, 3], jitter_q10, tau2_q10):
    axQ.annotate(f"t2={int(round(t))}ms", (x, y), textcoords="offset points",
                 xytext=(5, 7), fontsize=7.5)
axQ.legend(loc="upper right", fontsize=6.5, framealpha=0.9, handlelength=1.3)
axQ.set(xticks=[1, 2, 3], xlabel="NMDA Q10", ylabel="onset jitter (ms)",
        ylim=(0, max(0.82, max(jitter_q10) * 1.1)))
axQ.set_title("C   jitter vs Q10 (operating pt)", loc="left", fontweight="bold", pad=24)

# D convergence
axN.plot([2, 3, 4], jitter_conv, "o-", color="teal", ms=8, label="onset jitter (left)")
axN.axhline(0.3, ls="--", color="0.4", label="adult target ~0.3 ms")
axN.set(xticks=[2, 3, 4], xlabel="independent LMAN inputs", ylabel="onset jitter (ms)",
        ylim=(0, max(0.4, max(jitter_conv) * 1.2)))
axN.set_title("D   jitter vs LMAN convergence", loc="left", fontweight="bold", pad=24)
axNb = axN.twinx()
axNb.plot([2, 3, 4], interburst_conv, "s--", color="gray", ms=6,
          label="inter-burst spikes (right)")
axNb.set_ylabel("inter-burst spikes/trial", color="gray")
axNb.set_ylim(0, 5)
axNb.axhline(4, ls=":", color="gray", lw=0.8)
axN.text(2, axN.get_ylim()[1] * 0.9, "model uses 2 (conservative)", fontsize=6.8, color="0.3")
_dL, _dLl = axN.get_legend_handles_labels()
_dR, _dRl = axNb.get_legend_handles_labels()
axN.legend(_dL + _dR, _dLl + _dRl, loc="upper center", fontsize=6.3, framealpha=0.9,
           handlelength=1.3)

fig.suptitle("Figure 5. Adult RAPN spike-timing: HVC command precision with bounded "
             "LMAN-NMDA jitter", fontweight="bold", fontsize=12, y=0.955)
banner = ("SYNTHETIC drive | adult ref, directed-singing operating pt | "
          "rates: rest ~10, directed ~21, undirected ~35 Hz (Kao 2008; Leonardo 2004) | "
          "LMAN=2 indep axons (Garst-Orozco 2014; synapse count ~2:1, Herrmann & Arnold 1991) | "
          "Poisson drive (directed LMAN is song-locked: conservative) | "
          "NMDA single-tau ref23C | NMO_268433, C_m 115.6 pF | not peer-reviewed")
fig.text(0.5, 0.012, banner, ha="center", fontsize=6.2, color="0.4")

out_pdf = os.path.join(_THIS_DIR, os.pardir, os.pardir, "docs", "figures", "figure5.pdf")
out_png = os.path.join(_THIS_DIR, os.pardir, os.pardir, "docs", "figures", "figure5.png")
out_pdf, out_png = os.path.abspath(out_pdf), os.path.abspath(out_png)
fig.savefig(out_pdf)
fig.savefig(out_png, dpi=150)
plt.close(fig)

# --- layout assertion: no two panels overlap (trace + raster + B/C/D + inset) ---
_panels = {"axTrace": axTrace, "axR": axR, "axZ": axZ, "axH": axH, "axQ": axQ, "axN": axN}
_pos = {k: ax.get_position() for k, ax in _panels.items()}


def _overlap(b1, b2):
    return not (b1.x1 <= b2.x0 or b2.x1 <= b1.x0 or b1.y1 <= b2.y0 or b2.y1 <= b1.y0)


_names = list(_panels)
_clash = [(a, b) for i, a in enumerate(_names) for b in _names[i + 1:]
          if _overlap(_pos[a], _pos[b])]
print("\nLAYOUT bbox-overlap check: " + ("FAIL " + str(_clash) if _clash else "PASS (no overlaps)"))
for k in _names:
    p = _pos[k]
    print(f"  {k}: [x0 {p.x0:.3f}, y0 {p.y0:.3f}, x1 {p.x1:.3f}, y1 {p.y1:.3f}]")

# ============================================================ STANDALONE PANELS
# PLOTTING ONLY. Each Figure-5 plot re-emitted as its own figure (pdf + png),
# reusing the same already-computed arrays. No simulation/metric is recomputed.
_FIGDIR = os.path.abspath(os.path.join(_THIS_DIR, os.pardir, os.pardir, "docs", "figures"))


def _save_panel(figure, stem):
    figure.text(0.5, 0.005, banner, ha="center", fontsize=5.5, color="0.4")
    pdf = os.path.join(_FIGDIR, stem + ".pdf")
    png = os.path.join(_FIGDIR, stem + ".png")
    figure.savefig(pdf, bbox_inches="tight")
    figure.savefig(png, dpi=150, bbox_inches="tight")
    plt.close(figure)
    print(f"  saved: {pdf}")
    print(f"  saved: {png}")


print("\nstandalone panels:")

# (1) operating-point raster
figA = plt.figure(figsize=(9, 4))
axA1 = figA.add_subplot(111)
for i, tc in enumerate(BURST_TIMES):
    axA1.axvline(tc, color="0.85", lw=1, zorder=0,
                 label="HVC command time" if i == 0 else None)
for tr, sp in enumerate(raster_spike_times):
    axA1.plot(sp, np.full_like(sp, tr + 1), "|", color="k", ms=7, mew=1.1,
              label="evoked spike" if tr == 0 else None)
axA1.set(xlim=(0, 500), ylim=(0.4, N_TRIALS + 0.6), xlabel="motif time (ms)", ylabel="trial")
axA1.set_yticks(range(1, N_TRIALS + 1))
axA1.set_title(f"Operating-point raster: LMAN gmax {OP_GMAX} nS, rate {OP_RATE} Hz, "
               f"2 inputs, Q10 2.5", fontweight="bold")
axA1.text(0, 1.02,
          f"reliability {REL:.2f} | spikes/burst {SPB:.2f} | onset jitter {JIT:.3f} ms "
          f"| HVC-only baseline 0.000 ms (deterministic)",
          transform=axA1.transAxes, fontsize=8, color="0.25")
axA1.legend(loc="lower right", fontsize=7, ncol=2, framealpha=0.95, handlelength=1.2)
axA1.spines[["top", "right"]].set_visible(False)
_save_panel(figA, "figure5_raster")

# (2) burst-zoom @ 290 ms
figZ = plt.figure(figsize=(5, 4))
axZ1 = figZ.add_subplot(111)
for tr, sp in enumerate(zoom_spike_times):
    axZ1.plot(sp, np.full_like(sp, tr + 1), "|", color="C0", ms=7, mew=1.1)
axZ1.set(xlim=(0, BURST_WIN_MS), ylim=(0.4, N_TRIALS + 0.6), xlabel="t - t_c (ms)",
         ylabel="trial")
axZ1.set_yticks(range(1, N_TRIALS + 1))
axZ1.set_title(f"Burst @ 290 ms across trials (4 spikes/burst, onset SD {ZOOM_SD:.3f} ms)",
               fontweight="bold")
axZ1.spines[["top", "right"]].set_visible(False)
_save_panel(figZ, "figure5_burst_zoom")

# (3) onset-jitter heatmap (gmax x rate, 5x4) + command-driven outline + SF/MAX lines
figH = plt.figure(figsize=(6, 5.2))
axH1 = figH.add_subplot(111)
imH = axH1.imshow(J, origin="lower", aspect="auto", cmap="viridis")
axH1.set_xticks(range(4))
axH1.set_xticklabels(["5", "10\n(rest)", "21\n(directed)", "35\n(undirected)"], fontsize=7.5)
axH1.set_yticks(range(5))
axH1.set_yticklabels([1, 3, 5, 7, 10])
axH1.set_xlabel("LMAN rate (Hz)  ->  behavioural state")
axH1.set_ylabel("LMAN gmax total (nS)")
axH1.set_title("Onset jitter; HVC-linked region outlined", fontweight="bold")
_vmid = 0.5 * (np.nanmin(J) + np.nanmax(J))
for i in range(5):
    for j in range(4):
        is_op = (i == OP_ROW and j == OP_COL)
        axH1.text(j, i, f"{J[i, j]:.2f}", ha="center", va="center",
                  color="black" if (is_op or J[i, j] >= _vmid) else "white",
                  fontsize=8.5 if is_op else 7.5, fontweight="bold" if is_op else "normal",
                  zorder=6 if is_op else 3)
        if qual[i, j]:
            axH1.add_patch(Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False,
                                     edgecolor="red", lw=2.0))
axH1.plot(OP_COL, OP_ROW, marker="*", color="gold", ms=12, mec="k", mew=0.7, zorder=4)
axH1.axhline(2, color="white", ls=":", lw=1.1)
axH1.text(3.62, 2, "SF ~5", fontsize=6.5, color="0.25", va="center")
_y95 = 3 + (9.5 - 7) / (10 - 7)
axH1.axhline(_y95, color="red", ls=":", lw=1.1)
axH1.text(3.62, _y95, "MAX ~9.5", fontsize=6.5, color="crimson", va="center")
_cbH = figH.colorbar(imH, ax=axH1, fraction=0.046, pad=0.30)
_cbH.set_label("onset jitter (ms)")
axH1.legend(handles=[
    Line2D([0], [0], marker="*", color="none", markerfacecolor="gold",
           markeredgecolor="k", markersize=11, label="operating point"),
    Line2D([0], [0], marker="s", color="none", markerfacecolor="none",
           markeredgecolor="red", markeredgewidth=2.0, markersize=11,
           label="HVC-linked"),
], loc="lower left", bbox_to_anchor=(0.0, 1.02), fontsize=7, framealpha=0.0,
   ncol=2, handlelength=1.0)
_save_panel(figH, "figure5_jitter_heatmap")

# (4) jitter vs Q10
figQ = plt.figure(figsize=(6, 4.5))
axQ1 = figQ.add_subplot(111)
axQ1.plot([1, 2, 3], jitter_q10, "o-", color="crimson", ms=8)
axQ1.axhline(0.3, ls="--", color="0.4")
axQ1.text(1.05, 0.32, "adult target ~0.3 ms (Leonardo & Fee)", fontsize=8, color="0.4")
for x, y, t in zip([1, 2, 3], jitter_q10, tau2_q10):
    axQ1.annotate(f"tau2={int(round(t))} ms", (x, y), textcoords="offset points",
                  xytext=(6, 7), fontsize=8)
axQ1.set(xticks=[1, 2, 3], xlabel="NMDA Q10", ylabel="onset jitter (ms)",
         ylim=(0, max(0.82, max(jitter_q10) * 1.1)))
axQ1.set_title("Jitter range across Q10 (operating point)", fontweight="bold")
axQ1.spines[["top", "right"]].set_visible(False)
_save_panel(figQ, "figure5_q10")

# (5) jitter vs LMAN convergence
figN = plt.figure(figsize=(6, 4.5))
axN1 = figN.add_subplot(111)
axN1.plot([2, 3, 4], jitter_conv, "o-", color="teal", ms=8)
axN1.axhline(0.3, ls="--", color="0.4")
axN1.set(xticks=[2, 3, 4], xlabel="independent LMAN inputs", ylabel="onset jitter (ms)",
         ylim=(0, max(0.4, max(jitter_conv) * 1.2)))
axN1.set_title("Jitter vs LMAN convergence (operating point)", fontweight="bold")
axN1.spines[["top"]].set_visible(False)
axN1b = axN1.twinx()
axN1b.plot([2, 3, 4], interburst_conv, "s--", color="gray", ms=6)
axN1b.set_ylabel("inter-burst spikes/trial", color="gray")
axN1b.set_ylim(0, 5)
axN1b.axhline(4, ls=":", color="gray", lw=0.8)
_save_panel(figN, "figure5_convergence")

# ===================================================================== CAPTION STATS
qmin, qmax = min(jitter_q10), max(jitter_q10)
print("\n" + "=" * 80)
print("CAPTION-STATS (verbatim)")
print("=" * 80)
print(f"  operating point        : LMAN gmax {OP_GMAX} nS, rate {OP_RATE} Hz, "
      f"2 inputs, Q10 {Q10_OP}")
print(f"  onset jitter (op)      : {op_readout['mean_jit']:.3f} ms")
print(f"  jitter range over Q10  : {qmin:.3f}-{qmax:.3f} ms  (Q10 1.0->3.0)")
print(f"  reliability (op)       : {op_readout['mean_rel']:.2f}")
print(f"  spikes/burst (op)      : {op_readout['mean_spb']:.2f}")
print(f"  inter-burst/trial (op) : {op_readout['inter_mean']:.2f} +/- {op_readout['inter_sd']:.2f}")
print(f"  command-driven points  : {len(command_driven)} / {len(GRID)} "
      f"(reliab>=0.9 AND inter-burst<=4): {sorted(command_driven)}")
print(f"  SF ~5 nS driven at     : {_driven_rates(5.0)} Hz  |  "
      f"7 nS: {_driven_rates(7.0)} Hz  10 nS: {_driven_rates(10.0)} Hz (MAX ~9.5 nS bracketed)")
print(f"  convergence N=2,3,4    : jitter {[round(j, 3) for j in jitter_conv]} ms, "
      f"inter-burst {[round(v, 2) for v in interburst_conv]}/trial")
print(f"  HVC-only baseline      : jitter {P0['mean_jit']:.3f} ms (deterministic), "
      f"reliability {P0['mean_rel']:.2f}, spikes/burst {P0['mean_spb']:.2f}, "
      f"inter-burst {P0['inter_mean']:.2f}/trial")
print(f"\n  saved: {out_pdf}")
print(f"  saved: {out_png}")
