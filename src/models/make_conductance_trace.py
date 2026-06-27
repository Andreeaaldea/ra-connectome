"""make_conductance_trace.py -- Vm + AMPA/NMDA conductance trace at the Figure-5
operating point (directed singing), with the across-trial spike-onset jitter
highlighted.

Reuses the tavares_rig RA1 nat cell and the make_figure5 operating point
(LMAN 3 nS total over 2 axons, 21 Hz, Q10 2.5; HVC 11 nS, 8 bursts x 4 @650 Hz;
hold -0.3 nA). Loads ONLY tavares_mod. Does NOT modify the model/mechanisms.

Out: docs/figures/figure5_conductance_trace.pdf / .png
"""

from __future__ import annotations

import glob
import math
import os
import sys

import numpy as np
from neuron import h

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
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
for _m in ("nat", "NMDA"):
    if not hasattr(h, _m):
        raise RuntimeError(f"mechanism {_m} not loaded; compile tavares_mod first. libs={_libs}")

# ------------------------------------------------------------------ operating point
N_HVC, N_LMAN = 40, 2
HVC_TAU1, HVC_TAU2, HVC_E = 1.0, 5.0, 0.0
W_HVC_US = (11.0 / N_HVC) * 1e-3
LMAN_TAU1_BASE, LMAN_TAU2_BASE, LMAN_E, LMAN_MG = 5.6, 77.0, 0.0, 1.2
GMAX_LMAN_NS, LMAN_RATE_HZ, Q10_OP = 3.0, 21, 2.5
W_LMAN_US = (GMAX_LMAN_NS / N_LMAN) * 1e-3
RA1_DIAM, RA1_L = 60.0, 11564.0 / (math.pi * 60.0)

MOTIF_MS, SETTLE_MS, HOLD_NA = 500, 2000, -0.3
HVC_BURST_TIMES_MS = [50, 110, 170, 230, 290, 350, 410, 470]
HVC_BURST_NSPK, HVC_INTRABURST_HZ = 4, 650
HVC_INTERVAL = 1000.0 / HVC_INTRABURST_HZ
N_TRIALS, BASE_SEED, DT = 8, 12345, 0.005
Q10_FACTOR = Q10_OP ** ((40.0 - 23.0) / 10.0)
LMAN_TAU1_EFF, LMAN_TAU2_EFF = LMAN_TAU1_BASE / Q10_FACTOR, LMAN_TAU2_BASE / Q10_FACTOR
INSET_TC = 290  # command to zoom for the jitter highlight


def hvc_event_times():
    ev = []
    for tc in HVC_BURST_TIMES_MS:
        for k in range(HVC_BURST_NSPK):
            ev.append(tc + k * HVC_INTERVAL)
    return np.array(sorted(ev))


def lman_poisson_times(seed):
    rng = np.random.default_rng(seed)
    out, t = [], 0.0
    mean_isi = 1000.0 / LMAN_RATE_HZ
    while True:
        t += rng.exponential(mean_isi)
        if t >= MOTIF_MS:
            break
        out.append(t)
    return np.array(out)


def detect_spikes(t, v, level=-10.0, refr_ms=1.0):
    times, last = [], -1e9
    for i in range(len(v) - 1):
        if v[i] < level <= v[i + 1] and v[i + 1] != v[i]:
            tc = t[i] + (level - v[i]) / (v[i + 1] - v[i]) * (t[i + 1] - t[i])
            if tc - last >= refr_ms:
                times.append(tc)
                last = tc
    return np.array(times)


def run_trial(trial_idx):
    """Return motif-aligned (t, Vm, g_AMPA_total_nS, g_NMDA_total_nS)."""
    soma = rig.build_cell(na_mech="nat", soma_diam=RA1_DIAM, soma_L=RA1_L)
    hvc, lman = [], []
    for _ in range(N_HVC):
        s = h.Exp2Syn(soma(0.5))
        s.tau1, s.tau2, s.e = HVC_TAU1, HVC_TAU2, HVC_E
        hvc.append(s)
    for _ in range(N_LMAN):
        s = h.NMDA(soma(0.5))
        s.tau1, s.tau2, s.e, s.mg = LMAN_TAU1_EFF, LMAN_TAU2_EFF, LMAN_E, LMAN_MG
        lman.append(s)
    bias = h.IClamp(soma(0.5))
    bias.delay, bias.dur, bias.amp = 0.0, SETTLE_MS + MOTIF_MS, HOLD_NA
    keep = [soma, hvc, lman, bias]

    hvc_ncs = [h.NetCon(None, s) for s in hvc]
    for nc in hvc_ncs:
        nc.delay, nc.weight[0] = 0.0, W_HVC_US
    lman_ncs, levs = [], []
    for si, s in enumerate(lman):
        levs.append(lman_poisson_times(BASE_SEED + trial_idx * 10 + si))
        nc = h.NetCon(None, s)
        nc.delay, nc.weight[0] = 0.0, W_LMAN_US
        lman_ncs.append(nc)
    keep += [hvc_ncs, lman_ncs]

    # recordings: Vm, one AMPA g (all 40 identical -> x40), each NMDA g (summed)
    tv = h.Vector().record(h._ref_t)
    vv = h.Vector().record(soma(0.5)._ref_v)
    g_ampa1 = h.Vector().record(hvc[0]._ref_g)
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
    g_a = N_HVC * np.asarray(g_ampa1)[post] * 1e3          # uS -> nS, x40
    g_n = np.sum([np.asarray(g)[post] for g in g_nmda], axis=0) * 1e3  # uS -> nS
    return tm, v, g_a, g_n


# ===================================================================== run
print("computing operating-point conductance traces (8 trials)...")
trials = [run_trial(ti) for ti in range(N_TRIALS)]
t0, v0, ga0, gn0 = trials[0]

# first-spike onset at the zoomed command, across trials (the visual jitter band)
onsets = []
for tm, v, _, _ in trials:
    sp = detect_spikes(tm, v)
    win = sp[(sp > INSET_TC) & (sp <= INSET_TC + 25.0)]
    if win.size:
        onsets.append(win[0])
onsets = np.array(onsets)
jit_sd = float(np.std(onsets, ddof=1))  # SD at this single command


def onset_jitter_mean():
    """Mean per-command onset-jitter SD across all 8 commands (the Figure-5 metric)."""
    jits = []
    for tc in HVC_BURST_TIMES_MS:
        ons = []
        for tm, v, _, _ in trials:
            sp = detect_spikes(tm, v)
            w = sp[(sp > tc) & (sp <= tc + 25.0)]
            if w.size:
                ons.append(w[0] - tc)
        if len(ons) >= 6:
            jits.append(np.std(ons, ddof=1))
    return float(np.mean(jits)) if jits else float("nan")


MEAN_JIT = onset_jitter_mean()  # synced to Figure 5's headline onset jitter
print(f"  command @ {INSET_TC} ms: {onsets.size}/{N_TRIALS} trials fired, "
      f"SD = {jit_sd:.3f} ms, spread {onsets.min():.2f}-{onsets.max():.2f} ms")
print(f"  Figure-5 onset jitter (mean over 8 commands) = {MEAN_JIT:.3f} ms")

# ===================================================================== figure
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

AMPA_C, NMDA_C, V_C = "#1f77b4", "#d62728", "0.15"  # AMPA blue, NMDA red, Vm dark

fig, (axT, axB) = plt.subplots(2, 1, figsize=(11, 7), height_ratios=[1.0, 1.0])
fig.subplots_adjust(left=0.08, right=0.9, top=0.9, bottom=0.1, hspace=0.42)

# ---- top: full motif, trial 0, Vm + conductances ----
for i, tc in enumerate(HVC_BURST_TIMES_MS):
    axT.axvline(tc, color="0.9", lw=1, zorder=0,
                label="HVC command time" if i == 0 else None)
axT.plot(t0, v0, color=V_C, lw=0.7, label="Vm", zorder=3)
axT.set(xlim=(0, MOTIF_MS), xlabel="motif time (ms)", ylabel="Vm (mV)")
axT.set_title("A   Operating point (directed singing: LMAN 3 nS, 21 Hz, 2 axons, Q10 2.5) "
              "- trial 1", loc="left", fontweight="bold")
axTg = axT.twinx()
axTg.plot(t0, ga0, color=AMPA_C, lw=0.9, alpha=0.9, label="g_AMPA (HVC)")
axTg.plot(t0, gn0, color=NMDA_C, lw=1.1, alpha=0.9, label="g_NMDA (LMAN)")
axTg.set_ylabel("synaptic conductance (nS)")
axTg.set_ylim(bottom=0)
# combined legend (HVC command line + Vm from axT; conductances from axTg)
_hT, _lT = axT.get_legend_handles_labels()
_hTg, _lTg = axTg.get_legend_handles_labels()
axT.legend(_hT + _hTg, _lT + _lTg, loc="upper right", fontsize=8, framealpha=0.9,
           ncol=2, handlelength=1.4)
for s in ("top",):
    axT.spines[s].set_visible(False)

# ---- bottom: zoom on one command across trials, jitter highlighted ----
lo, hi = INSET_TC - 3, INSET_TC + 12
for tr, (tm, v, _, _) in enumerate(trials):
    m = (tm >= lo) & (tm <= hi)
    axB.plot(tm[m], v[m], color="0.6", lw=0.7, alpha=0.7, zorder=2,
             label="Vm, individual trial" if tr == 0 else None)
# jitter band = min..max first-spike onset across trials at this command
if onsets.size:
    axB.axvspan(onsets.min(), onsets.max(), color="gold", alpha=0.35, zorder=1,
                label=f"onset spread @290 (SD {jit_sd:.3f} ms)")
    for k, o in enumerate(onsets):
        axB.plot(o, -10.0, "v", color="darkorange", ms=7, zorder=4,
                 label="per-trial spike onset" if k == 0 else None)
axB.axhline(-10.0, color="0.4", ls=":", lw=0.8, label="spike detector (-10 mV)")
axB.axvline(INSET_TC, color="0.8", lw=1, zorder=0)
# overlay trial-0 conductances in the zoom (right axis)
axBg = axB.twinx()
mz = (t0 >= lo) & (t0 <= hi)
axBg.plot(t0[mz], ga0[mz], color=AMPA_C, lw=1.2, label="g_AMPA (HVC)")
axBg.plot(t0[mz], gn0[mz], color=NMDA_C, lw=1.2, label="g_NMDA (LMAN)")
axBg.set_ylabel("synaptic conductance (nS)")
axBg.set_ylim(bottom=0)
axB.set(xlim=(lo, hi), xlabel="motif time (ms)", ylabel="Vm (mV)")
axB.set_title(f"B   Command @ {INSET_TC} ms across {N_TRIALS} trials - spike-onset jitter "
              f"highlighted", loc="left", fontweight="bold")
axB.text(0.02, 0.96, f"Figure-5 onset jitter = {MEAN_JIT:.3f} ms (mean over 8 commands)",
         transform=axB.transAxes, va="top", ha="left", fontsize=7.5,
         bbox=dict(boxstyle="round", fc="#fff7e6", ec="0.6"))
hL, lL = axB.get_legend_handles_labels()
hR, lR = axBg.get_legend_handles_labels()
axB.legend(hL + hR, lL + lR, loc="upper right", fontsize=7, framealpha=0.9, handlelength=1.4)
axB.spines[["top"]].set_visible(False)

banner = ("SYNTHETIC drive | adult ref, directed-singing operating pt | "
          "AMPA = Exp2Syn (HVC), NMDA = Jahr-Stevens Mg block (LMAN) | "
          "g_AMPA = sum 40 synapses, g_NMDA = sum 2 axons | not peer-reviewed")
fig.text(0.5, 0.01, banner, ha="center", fontsize=6.5, color="0.4")

out_pdf = os.path.abspath(os.path.join(_THIS_DIR, os.pardir, os.pardir, "docs", "figures",
                                       "figure5_conductance_trace.pdf"))
out_png = os.path.abspath(os.path.join(_THIS_DIR, os.pardir, os.pardir, "docs", "figures",
                                       "figure5_conductance_trace.png"))
fig.savefig(out_pdf)
fig.savefig(out_png, dpi=150)
plt.close(fig)
print(f"saved: {out_pdf}")
print(f"saved: {out_png}")
