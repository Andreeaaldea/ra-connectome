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
# PLOTTING ONLY. Binds the script's already-computed arrays into panels; no
# simulation, parameter, or numeric metric is recomputed or altered here.
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

# --- display-only bindings to existing computed values (no recompute) ---
BURST_TIMES = HVC_BURST_TIMES_MS
raster_spike_times = op_readout["trials"]
REL, SPB, JIT = op_readout["mean_rel"], op_readout["mean_spb"], op_readout["mean_jit"]
zoom_spike_times = [
    spk[(spk > INSET_TC) & (spk <= INSET_TC + BURST_WIN_MS)] - INSET_TC
    for spk in op_readout["trials"]
]
ZOOM_SD = op_inset["jit"]
J = np.array([[GRID[(g, rt)]["mean_jit"] for rt in RATE_LIST] for g in GMAX_LIST])
qual = np.array([
    [GRID[(g, rt)]["mean_rel"] >= 0.9 and GRID[(g, rt)]["inter_mean"] <= 4.0
     for rt in RATE_LIST]
    for g in GMAX_LIST
])
q10 = Q10_BAND
jit_q10 = qband_jits
tau2 = [tau_eff(q)[1] for q in Q10_BAND]

fig = plt.figure(figsize=(13, 8))
gs = fig.add_gridspec(2, 6, height_ratios=[1, 1], hspace=0.45, wspace=1.5,
                      left=0.07, right=0.95, top=0.84, bottom=0.11)
axR = fig.add_subplot(gs[0, 0:4])
axZ = fig.add_subplot(gs[0, 4:6])
axH = fig.add_subplot(gs[1, 0:3])
axQ = fig.add_subplot(gs[1, 3:6])

# Panel A raster
for tc in BURST_TIMES:
    axR.axvline(tc, color="0.85", lw=1, zorder=0)
for tr, sp in enumerate(raster_spike_times):
    axR.plot(sp, np.full_like(sp, tr + 1), "|", color="k", ms=7, mew=1.1)
axR.set(xlim=(0, 500), ylim=(0.4, N_TRIALS + 0.6), xlabel="motif time (ms)", ylabel="trial")
axR.set_yticks(range(1, N_TRIALS + 1))
axR.set_title("A   Operating point: LMAN gmax 3.0 nS, rate 20 Hz, Q10 2.5",
              loc="left", fontweight="bold", pad=24)
axR.text(0, 1.025,
         f"reliability {REL:.2f}  |  spikes/burst {SPB:.2f}  |  onset jitter {JIT:.3f} ms  "
         f"|  HVC-only baseline 0.000 ms (deterministic)",
         transform=axR.transAxes, fontsize=8.5, color="0.25")

# Panel A burst-zoom (own panel, no overlap)
for tr, sp in enumerate(zoom_spike_times):
    axZ.plot(sp, np.full_like(sp, tr + 1), "|", color="C0", ms=7, mew=1.1)
axZ.set(xlim=(0, 12), ylim=(0.4, N_TRIALS + 0.6), xlabel="t - t_c (ms)", ylabel="trial")
axZ.set_yticks(range(1, N_TRIALS + 1))
axZ.set_title(f"A (inset)   burst @ 290 ms, onset SD {ZOOM_SD:.3f} ms",
              loc="left", fontsize=9, pad=24)

# Panel B heatmap
im = axH.imshow(J, origin="lower", aspect="auto", cmap="viridis")
axH.set_xticks(range(3))
axH.set_xticklabels([5, 10, 20])
axH.set_yticks(range(3))
axH.set_yticklabels([1, 3, 5])
axH.set(xlabel="LMAN rate (Hz)", ylabel="LMAN gmax total (nS)")
axH.set_title("B   onset jitter across LMAN drive", loc="left", fontweight="bold", pad=24)
vmid = 0.5 * (J.min() + J.max())
for i in range(3):
    for j in range(3):
        ytxt = i - 0.30 if (i == 1 and j == 2) else i
        axH.text(j, ytxt, f"{J[i, j]:.2f}", ha="center", va="center",
                 color="white" if J[i, j] < vmid else "black", fontsize=9)
        if qual[i, j]:
            axH.add_patch(Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False,
                                    edgecolor="red", lw=2.2))
axH.plot(2, 1, marker="*", color="gold", ms=17, mec="k", mew=0.7)   # operating point g3/r20
axH.axhline(2, color="white", ls=":", lw=1.3)
axH.text(-0.45, 2.36, "data-derived adult LMAN scale (~5 nS)", fontsize=7.5, color="0.15")
cb = fig.colorbar(im, ax=axH, fraction=0.046, pad=0.04)
cb.set_label("onset jitter (ms)")

# Panel C
axQ.plot(q10, jit_q10, "o-", color="crimson", ms=8)
axQ.axhline(0.3, ls="--", color="0.4")
axQ.text(1.05, 0.32, "adult target ~0.3 ms (Leonardo & Fee)", fontsize=8, color="0.4")
for x, y, t in zip(q10, jit_q10, tau2):
    axQ.annotate(f"tau2={int(round(t))} ms", (x, y), textcoords="offset points",
                 xytext=(6, 7), fontsize=8)
axQ.set(xticks=[1, 2, 3], xlabel="NMDA Q10", ylabel="onset jitter (ms)", ylim=(0, 0.82))
axQ.set_title("C   jitter range across Q10 (operating point)",
              loc="left", fontweight="bold", pad=24)

fig.suptitle("Figure 5. Adult RAPN spike-timing: HVC command precision with bounded "
             "LMAN-NMDA jitter", fontweight="bold", fontsize=12, y=0.95)
banner = ("SYNTHETIC planning drive | adult reference, Reading-1 (HVC+LMAN, no inhibition) | "
          "LMAN gmax & rate & Q10 explored | counts = LICONN prior 20:1 | "
          "NMDA single-tau approx, room-temp ref 23C | morphology NMO_268433 (Zemel 2023), "
          "C_m 115.6 pF | not peer-reviewed model")
fig.text(0.5, 0.012, banner, ha="center", fontsize=6.5, color="0.4")

out_pdf = os.path.join(_THIS_DIR, os.pardir, os.pardir, "docs", "figures", "figure5.pdf")
out_png = os.path.join(_THIS_DIR, os.pardir, os.pardir, "docs", "figures", "figure5.png")
out_pdf, out_png = os.path.abspath(out_pdf), os.path.abspath(out_png)
fig.savefig(out_pdf)
fig.savefig(out_png, dpi=150)
plt.close(fig)

# --- layout assertion: no two of the four panels overlap ---
_panels = {"axR": axR, "axZ": axZ, "axH": axH, "axQ": axQ}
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
for tc in BURST_TIMES:
    axA1.axvline(tc, color="0.85", lw=1, zorder=0)
for tr, sp in enumerate(raster_spike_times):
    axA1.plot(sp, np.full_like(sp, tr + 1), "|", color="k", ms=7, mew=1.1)
axA1.set(xlim=(0, 500), ylim=(0.4, N_TRIALS + 0.6), xlabel="motif time (ms)", ylabel="trial")
axA1.set_yticks(range(1, N_TRIALS + 1))
axA1.set_title("Operating-point raster: LMAN gmax 3.0 nS, rate 20 Hz, Q10 2.5",
               fontweight="bold")
axA1.text(0, 1.02,
          f"reliability {REL:.2f} | spikes/burst {SPB:.2f} | onset jitter {JIT:.3f} ms "
          f"| HVC-only baseline 0.000 ms (deterministic)",
          transform=axA1.transAxes, fontsize=8, color="0.25")
axA1.spines[["top", "right"]].set_visible(False)
_save_panel(figA, "figure5_raster")

# (2) burst-zoom @ 290 ms
figZ = plt.figure(figsize=(5, 4))
axZ1 = figZ.add_subplot(111)
for tr, sp in enumerate(zoom_spike_times):
    axZ1.plot(sp, np.full_like(sp, tr + 1), "|", color="C0", ms=7, mew=1.1)
axZ1.set(xlim=(0, 12), ylim=(0.4, N_TRIALS + 0.6), xlabel="t - t_c (ms)", ylabel="trial")
axZ1.set_yticks(range(1, N_TRIALS + 1))
axZ1.set_title(f"Burst @ 290 ms across trials (onset SD {ZOOM_SD:.3f} ms)", fontweight="bold")
axZ1.spines[["top", "right"]].set_visible(False)
_save_panel(figZ, "figure5_burst_zoom")

# (3) onset-jitter heatmap (gmax x rate)
figH = plt.figure(figsize=(6, 5))
axH1 = figH.add_subplot(111)
imH = axH1.imshow(J, origin="lower", aspect="auto", cmap="viridis")
axH1.set_xticks(range(3))
axH1.set_xticklabels([5, 10, 20])
axH1.set_yticks(range(3))
axH1.set_yticklabels([1, 3, 5])
axH1.set(xlabel="LMAN rate (Hz)", ylabel="LMAN gmax total (nS)")
axH1.set_title("Onset jitter across LMAN drive", fontweight="bold")
_vmid = 0.5 * (J.min() + J.max())
for i in range(3):
    for j in range(3):
        ytxt = i - 0.30 if (i == 1 and j == 2) else i
        axH1.text(j, ytxt, f"{J[i, j]:.2f}", ha="center", va="center",
                  color="white" if J[i, j] < _vmid else "black", fontsize=9)
        if qual[i, j]:
            axH1.add_patch(Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False,
                                     edgecolor="red", lw=2.2))
axH1.plot(2, 1, marker="*", color="gold", ms=17, mec="k", mew=0.7)
axH1.axhline(2, color="white", ls=":", lw=1.3)
axH1.text(-0.45, 2.36, "data-derived adult LMAN scale (~5 nS)", fontsize=7.5, color="0.15")
_cbH = figH.colorbar(imH, ax=axH1, fraction=0.046, pad=0.04)
_cbH.set_label("onset jitter (ms)")
_save_panel(figH, "figure5_jitter_heatmap")

# (4) jitter vs Q10
figQ = plt.figure(figsize=(6, 4.5))
axQ1 = figQ.add_subplot(111)
axQ1.plot(q10, jit_q10, "o-", color="crimson", ms=8)
axQ1.axhline(0.3, ls="--", color="0.4")
axQ1.text(1.05, 0.32, "adult target ~0.3 ms (Leonardo & Fee)", fontsize=8, color="0.4")
for x, y, t in zip(q10, jit_q10, tau2):
    axQ1.annotate(f"tau2={int(round(t))} ms", (x, y), textcoords="offset points",
                  xytext=(6, 7), fontsize=8)
axQ1.set(xticks=[1, 2, 3], xlabel="NMDA Q10", ylabel="onset jitter (ms)", ylim=(0, 0.82))
axQ1.set_title("Jitter range across Q10 (operating point)", fontweight="bold")
axQ1.spines[["top", "right"]].set_visible(False)
_save_panel(figQ, "figure5_q10")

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
