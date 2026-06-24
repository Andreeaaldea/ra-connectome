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
GMAX_LIST = [1.0, 3.0, 5.0]                  # 5.0 nS ~ data-derived adult LMAN scale
RATE_LIST = [5, 10, 20]
Q10_BAND = [1.0, 2.0, 3.0]
OP_GMAX, OP_RATE = 3.0, 20                    # operating point
INSET_TC = 290                               # burst zoomed in panel A inset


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


def build_population(soma, tau1_eff, tau2_eff):
    hvc = []
    for _ in range(N_HVC):
        s = h.Exp2Syn(soma(0.5)); s.tau1 = HVC_TAU1; s.tau2 = HVC_TAU2; s.e = HVC_E
        hvc.append(s)
    lman = []
    for _ in range(N_LMAN):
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


def run_trial(trial_idx, w_lman_us, rate_hz, q10, drive_lman):
    tau1_eff, tau2_eff = tau_eff(q10)
    soma = rig.build_cell(na_mech="nat", soma_diam=RA1_DIAM, soma_L=RA1_L)
    hvc, lman = build_population(soma, tau1_eff, tau2_eff)
    bias = h.IClamp(soma(0.5)); bias.delay = 0.0; bias.dur = SETTLE_MS + MOTIF_MS; bias.amp = HOLD_NA
    keep = [soma, hvc, lman, bias]
    hvc_ncs = [h.NetCon(None, s) for s in hvc]
    for nc in hvc_ncs:
        nc.delay = 0.0; nc.weight[0] = W_HVC_US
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

# (b) gmax x rate grid at Q10_OP
print("\n(b) gmax x rate grid @ Q10=2.5  [jitter(ms) | reliab | inter-burst/trial]")
GRID = {}
op_readout = None
for gmax in GMAX_LIST:
    w_us = (gmax / N_LMAN) * 1e-3
    cells = []
    for rate in RATE_LIST:
        r = per_burst_readout([run_trial(ti, w_us, rate, Q10_OP, True) for ti in range(N_TRIALS)])
        GRID[(gmax, rate)] = r
        cells.append(f"r{rate}: {r['mean_jit']:.3f}|{r['mean_rel']:.2f}|{r['inter_mean']:.2f}")
        if gmax == OP_GMAX and rate == OP_RATE:
            op_readout = r
    print(f"    gmax {gmax:>4} nS  " + "   ".join(cells))

# (c) operating point across Q10 band
print("\n(c) operating point g3.0/r20 across Q10 band")
w_op = (OP_GMAX / N_LMAN) * 1e-3
QBAND = {}
for q in Q10_BAND:
    r = per_burst_readout([run_trial(ti, w_op, OP_RATE, q, True) for ti in range(N_TRIALS)])
    QBAND[q] = r
    _, t2 = tau_eff(q)
    print(f"    Q10={q:.1f} (tau2_eff {t2:.2f} ms): onset jitter {r['mean_jit']:.3f} ms | "
          f"reliab {r['mean_rel']:.2f} | inter-burst {r['inter_mean']:.2f}")

# command-driven qualifying grid points (reliab>=0.9 AND inter<=4)
qualifying = [(g, rt) for (g, rt), r in GRID.items()
             if r["mean_rel"] >= 0.9 and r["inter_mean"] <= 4.0]

# operating-point inset burst stats (t_c = 290)
op_inset = op_readout["per_cmd"][INSET_TC]
qband_jits = [QBAND[q]["mean_jit"] for q in Q10_BAND]

# ===================================================================== FIGURE
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

fig = plt.figure(figsize=(12, 9))
gs = fig.add_gridspec(2, 2, height_ratios=[1.25, 1.0], hspace=0.42, wspace=0.28)

# ----- Panel A: operating-point raster -----
axA = fig.add_subplot(gs[0, :])
for tc in HVC_BURST_TIMES_MS:
    axA.axvline(tc, color="0.86", lw=1, zorder=0)
for ti, spk in enumerate(op_readout["trials"]):
    axA.plot(spk, np.full_like(spk, ti + 1), "|", color="k", markersize=11, mew=1.3)
axA.set(xlim=(0, MOTIF_MS), ylim=(0.4, N_TRIALS + 0.6), xlabel="motif time (ms)",
        ylabel="trial", yticks=range(1, N_TRIALS + 1))
axA.set_title(f"A  Operating point: LMAN gmax {OP_GMAX} nS, rate {OP_RATE} Hz, Q10 {Q10_OP}",
              loc="left", fontweight="bold")
axA.text(0.985, 0.04,
         f"reliability {op_readout['mean_rel']:.2f} | spikes/burst {op_readout['mean_spb']:.2f} | "
         f"onset jitter {op_readout['mean_jit']:.3f} ms\n"
         f"HVC-only baseline jitter = {P0['mean_jit']:.3f} ms (deterministic)",
         transform=axA.transAxes, ha="right", va="bottom", fontsize=8,
         bbox=dict(boxstyle="round", fc="white", ec="0.7"))
axA.spines[["top", "right"]].set_visible(False)

# inset: zoom on one burst across trials
axI = axA.inset_axes([0.62, 0.55, 0.34, 0.40])
for tc in [INSET_TC]:
    for ti, spk in enumerate(op_readout["trials"]):
        w = spk[(spk > tc) & (spk <= tc + BURST_WIN_MS)]
        axI.plot(w - tc, np.full_like(w, ti + 1), "|", color="C0", markersize=9, mew=1.2)
axI.set(xlim=(0, 12), ylim=(0.4, N_TRIALS + 0.6), xlabel="t - t_c (ms)", ylabel="trial")
axI.set_title(f"burst @ {INSET_TC} ms  (onset SD {op_inset['jit']:.3f} ms)", fontsize=8)
axI.tick_params(labelsize=7)

# ----- Panel B: jitter heatmap over gmax x rate -----
axB = fig.add_subplot(gs[1, 0])
M = np.array([[GRID[(g, rt)]["mean_jit"] for rt in RATE_LIST] for g in GMAX_LIST])
im = axB.imshow(M, origin="lower", cmap="viridis", aspect="auto")
axB.set_xticks(range(len(RATE_LIST))); axB.set_xticklabels(RATE_LIST)
axB.set_yticks(range(len(GMAX_LIST))); axB.set_yticklabels([f"{g:.0f}" for g in GMAX_LIST])
axB.set(xlabel="LMAN rate (Hz)", ylabel="LMAN gmax total (nS)")
axB.set_title("B  onset jitter across LMAN drive", loc="left", fontweight="bold")
for gi, g in enumerate(GMAX_LIST):
    for ri, rt in enumerate(RATE_LIST):
        val = M[gi, ri]
        axB.text(ri, gi, f"{val:.2f}", ha="center", va="center",
                 color="w" if val < M.max() * 0.6 else "k", fontsize=8)
        if (g, rt) in qualifying:  # outline command-driven cells
            axB.add_patch(Rectangle((ri - 0.5, gi - 0.5), 1, 1, fill=False,
                                    edgecolor="red", lw=2.2, hatch="//"))
# operating point star
gi_op, ri_op = GMAX_LIST.index(OP_GMAX), RATE_LIST.index(OP_RATE)
axB.plot(ri_op, gi_op, "*", color="gold", markersize=20, markeredgecolor="k", markeredgewidth=0.8)
# adult LMAN scale line at gmax~5
axB.axhline(GMAX_LIST.index(5.0), color="white", ls=":", lw=1.2)
axB.text(len(RATE_LIST) - 0.5, GMAX_LIST.index(5.0) + 0.30, "data-derived adult LMAN scale",
         ha="right", va="bottom", fontsize=7, color="white")
fig.colorbar(im, ax=axB, label="onset jitter (ms)", fraction=0.046, pad=0.04)

# ----- Panel C: jitter vs Q10 at operating point -----
axC = fig.add_subplot(gs[1, 1])
axC.plot(Q10_BAND, qband_jits, "o-", color="C3", lw=1.6, markersize=8, zorder=3)
axC.axhline(0.3, color="0.4", ls="--", lw=1.2)
axC.text(Q10_BAND[0], 0.31, "adult target ~0.3 ms (Leonardo & Fee)", fontsize=7,
         va="bottom", color="0.3")
for q, j in zip(Q10_BAND, qband_jits):
    _, t2 = tau_eff(q)
    axC.annotate(f"tau2={t2:.0f} ms", (q, j), textcoords="offset points",
                 xytext=(6, 8), fontsize=7)
axC.set(xlabel="NMDA Q10", ylabel="onset jitter (ms)", xticks=Q10_BAND,
        ylim=(0, max(max(qband_jits), 0.3) * 1.25))
axC.set_title("C  jitter range across Q10 (operating point)", loc="left", fontweight="bold")
axC.spines[["top", "right"]].set_visible(False)

# ----- figure title + honesty banner -----
fig.suptitle("Figure 5. Adult RAPN spike-timing: HVC command precision with bounded "
             "LMAN-NMDA jitter", fontsize=13, fontweight="bold", y=0.985)
banner = ("SYNTHETIC planning drive | adult reference, Reading-1 (HVC+LMAN, no inhibition) | "
          "LMAN gmax & rate & Q10 explored | counts = LICONN prior 20:1 | "
          "NMDA single-tau approx, room-temp ref 23C | morphology NMO_268433 (Zemel 2023), "
          "C_m 115.6 pF | not peer-reviewed model")
fig.text(0.5, 0.005, banner, ha="center", va="bottom", fontsize=6.5,
         bbox=dict(boxstyle="round", fc="#fff7e6", ec="0.6"))

out_pdf = os.path.join(_THIS_DIR, os.pardir, os.pardir, "docs", "figures", "figure5.pdf")
out_png = os.path.join(_THIS_DIR, os.pardir, os.pardir, "docs", "figures", "figure5.png")
out_pdf, out_png = os.path.abspath(out_pdf), os.path.abspath(out_png)
fig.savefig(out_pdf, bbox_inches="tight")
fig.savefig(out_png, dpi=150, bbox_inches="tight")
plt.close(fig)

# ===================================================================== CAPTION STATS
qmin, qmax = min(qband_jits), max(qband_jits)
print("\n" + "=" * 80)
print("CAPTION-STATS (verbatim)")
print("=" * 80)
print(f"  operating point        : LMAN gmax {OP_GMAX} nS, rate {OP_RATE} Hz, Q10 {Q10_OP}")
print(f"  onset jitter (op)      : {op_readout['mean_jit']:.3f} ms")
print(f"  jitter range over Q10  : {qmin:.3f}-{qmax:.3f} ms  (Q10 1.0->3.0)")
print(f"  reliability (op)       : {op_readout['mean_rel']:.2f}")
print(f"  spikes/burst (op)      : {op_readout['mean_spb']:.2f}")
print(f"  inter-burst/trial (op) : {op_readout['inter_mean']:.2f} +/- {op_readout['inter_sd']:.2f}")
print(f"  qualifying grid points : {len(qualifying)} / {len(GRID)} "
      f"(reliab>=0.9 AND inter-burst<=4): {sorted(qualifying)}")
print(f"  HVC-only baseline      : jitter {P0['mean_jit']:.3f} ms (deterministic), "
      f"reliability {P0['mean_rel']:.2f}, spikes/burst {P0['mean_spb']:.2f}, "
      f"inter-burst {P0['inter_mean']:.2f}/trial")
print(f"\n  saved: {out_pdf}")
print(f"  saved: {out_png}")
