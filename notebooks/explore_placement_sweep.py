"""EXPLORATORY subthreshold inhibition-placement sweep (NOT pipeline code).

This is a scratch exploration living in notebooks/ to confirm the placement
sweep behaves sensibly BEFORE we formalise it into src/. It is not a test and
not the inspection notebook. It drives the existing RAPNMinimal through its
PUBLIC API only and does not modify the class or nmda.mod.

Scientific intent
-----------------
Test how the somatodendritic PLACEMENT of HVC-driven feed-forward inhibition
gates LMAN-driven trial-to-trial variability of SOMATIC depolarisation, with
HVC (AMPA) and LMAN (NMDA) intermingled on shared dendrites (NOT a
proximal/distal excitation axis). Readout is strictly SUBTHRESHOLD (no spikes).

Per-rendition drive
-------------------
- HVC (AMPA):  single fixed volley at t = 50 ms   (stable motor command).
- GABA (A):    single fixed volley at t = 52 ms    (feed-forward, HVC-driven,
               ~2 ms later, STABLE across renditions -- it tracks HVC not LMAN).
- LMAN (NMDA): single volley at t ~ N(50, 3) ms    (timing jitter is the
               variability source; weight fixed, so MEAN LMAN drive is matched).

Operating point (tuned empirically through the public API)
----------------------------------------------------------
W_HVC, W_LMAN chosen so the soma is depolarised with LMAN's NMDA modestly
engaged but the cell stays SUBTHRESHOLD: no spike, peak Vm well below -40 mV,
and no depolarised (NMDA-regenerative) plateau. NOTE: this cell has a sharp
NMDA bistability -- the graded branch tops out near -55 mV and then jumps to a
~+60 mV plateau (depol block). We deliberately sit on the graded branch below
that jump; every condition is checked for spikes/plateau at runtime.

Rendition independence
----------------------
Events APPEND in RAPNMinimal, so a fresh RAPNMinimal is built per rendition
(never reused). The LMAN jitter is drawn once from a seeded RNG and the SAME
50 draws are reused across every (placement, gmax) condition, so differences
between conditions reflect inhibition, not resampling. Independence is verified
explicitly below.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from models.ra_pn_minimal import RAPNMinimal  # noqa: E402

# --- fixed experiment configuration --------------------------------------
W_HVC: float = 3.0e-4  # uS per HVC synapse (15 synapses, synchronous volley)
W_LMAN: float = 8.0e-4  # uS per LMAN synapse (5 synapses) -- variability source
W_GABA_BASE: float = 0.002  # uS base GABA weight; effective = gmax * base
T_HVC: float = 50.0  # ms
T_GABA: float = 52.0  # ms (HVC-locked, +2 ms)
LMAN_MEAN: float = 50.0  # ms
LMAN_SD: float = 3.0  # ms
TSTOP: float = 200.0  # ms
N_RENDITIONS: int = 50
SEED: int = 20260603
PLACEMENTS: tuple[str, ...] = ("perisomatic", "on_path", "off_path")
GMAXES: tuple[float, ...] = (0.0, 0.5, 1.0, 2.0, 4.0)  # 0 = no-inhibition baseline

_trapz = np.trapezoid if hasattr(np, "trapezoid") else np.trapz  # numpy 2.x rename


def run_rendition(t_lman: float, placement: str, gmax: float) -> dict[str, float]:
    """Run one rendition on a FRESH cell; return subthreshold readouts.

    Readouts are taken from the somatic trace over the 50-200 ms window,
    relative to the per-rendition pre-stimulus baseline (mean Vm 40-49 ms).
    """
    cell = RAPNMinimal()
    cell.place_gaba(placement)
    cell.set_gaba_conductance(gmax)
    cell.add_ampa_event(T_HVC, W_HVC)
    cell.add_gaba_event(T_GABA, W_GABA_BASE)
    cell.add_nmda_event(t_lman, W_LMAN)
    t, v = cell.run(TSTOP)

    baseline = v[(t >= 40.0) & (t < 50.0)].mean()
    win = (t >= 50.0) & (t <= 200.0)
    vw = v[win] - baseline
    return {
        "peak": float(vw.max()),
        "integral": float(_trapz(vw, t[win])),  # mV*ms
        "vmax_abs": float(v.max()),  # absolute mV, for spike check
        "plateau": float(v[(t >= 180.0)].mean() - baseline),  # end-window depol
    }


def summarise(values: np.ndarray) -> tuple[float, float, float]:
    """Return (mean, variance, CV=sqrt(var)/mean) for a 1-D array."""
    m = float(values.mean())
    var = float(values.var())
    cv = float(np.sqrt(var) / m) if m != 0 else float("nan")
    return m, var, cv


def verify_independence(lman_times: np.ndarray) -> None:
    """Confirm seeded reproducibility, seed-sensitivity, and no state leakage."""
    print("=" * 78)
    print("RENDITION-INDEPENDENCE VERIFICATION")
    print("=" * 78)
    same = np.random.default_rng(SEED).normal(LMAN_MEAN, LMAN_SD, N_RENDITIONS)
    diff = np.random.default_rng(SEED + 1).normal(LMAN_MEAN, LMAN_SD, N_RENDITIONS)
    print(f"  same seed reproduces LMAN draws exactly : {np.array_equal(lman_times, same)}")
    print(f"  different seed gives a different set     : {not np.array_equal(lman_times, diff)}")

    # No state leakage: a fresh cell for the same t_lman is bit-identical, and
    # two different t_lman give different peaks.
    a1 = run_rendition(48.0, "perisomatic", 0.0)["peak"]
    a2 = run_rendition(48.0, "perisomatic", 0.0)["peak"]
    b = run_rendition(53.0, "perisomatic", 0.0)["peak"]
    print(f"  fresh cell, same t_lman -> identical peak: {a1 == a2}  ({a1:.6f})")
    print(f"  different t_lman -> different peak        : {a1 != b}  ({a1:.4f} vs {b:.4f})")
    print()


def main() -> None:
    lman_times = np.random.default_rng(SEED).normal(LMAN_MEAN, LMAN_SD, N_RENDITIONS)

    print("EXPLORATORY subthreshold placement sweep (scratch; not pipeline code)")
    print(
        f"operating point: W_HVC={W_HVC:.1e} uS, W_LMAN={W_LMAN:.1e} uS, "
        f"W_GABA_BASE={W_GABA_BASE:.1e} uS"
    )
    print(
        f"drive: HVC@{T_HVC} ms, GABA@{T_GABA} ms, LMAN~N({LMAN_MEAN},{LMAN_SD}) ms; "
        f"N={N_RENDITIONS}, tstop={TSTOP} ms, seed={SEED}"
    )
    print(f"gmax grid (0 = no-inhibition baseline): {GMAXES}\n")

    verify_independence(lman_times)

    # Run the full grid. Same lman_times reused across every condition.
    results: dict[tuple[str, float], dict[str, np.ndarray]] = {}
    any_spike = False
    max_vm_overall = -1e9
    for placement in PLACEMENTS:
        for gmax in GMAXES:
            recs = [run_rendition(float(t), placement, gmax) for t in lman_times]
            peaks = np.array([r["peak"] for r in recs])
            integrals = np.array([r["integral"] for r in recs])
            vmax_abs = np.array([r["vmax_abs"] for r in recs])
            plateaus = np.array([r["plateau"] for r in recs])
            results[(placement, gmax)] = {
                "peak": peaks,
                "integral": integrals,
                "vmax_abs": vmax_abs,
                "plateau": plateaus,
            }
            any_spike = any_spike or bool(np.any(vmax_abs > 0.0))
            max_vm_overall = max(max_vm_overall, float(vmax_abs.max()))

    # --- operating-point check ------------------------------------------
    base = results[(PLACEMENTS[0], 0.0)]
    print("=" * 78)
    print("OPERATING-POINT CHECK")
    print("=" * 78)
    print(
        f"  peak depolarisation at gmax=0 (baseline): mean={base['peak'].mean():.2f} mV, "
        f"max={base['peak'].max():.2f} mV"
    )
    print(
        f"  absolute peak Vm at gmax=0              : {base['vmax_abs'].max():.2f} mV "
        f"(rest = -65 mV)"
    )
    print(
        f"  end-window depol at gmax=0 (plateau test): max={base['plateau'].max():.2f} mV "
        "(near 0 => no plateau)"
    )
    print(f"  highest absolute Vm over ALL conditions : {max_vm_overall:.2f} mV")
    print(f"  any rendition spiked (Vm crossed 0 mV)  : {any_spike}")
    print(
        f"  baseline peak identical across placements: "
        f"{all(np.array_equal(base['peak'], results[(p, 0.0)]['peak']) for p in PLACEMENTS)}"
    )
    print()

    # --- main summary table ---------------------------------------------
    print("=" * 78)
    print("SUMMARY TABLE  (peak = mV above rest; integral = mV*ms over 50-200 ms)")
    print("=" * 78)
    hdr = (
        f"{'placement':<12}{'gmax':>5} | {'peak_mean':>9}{'peak_var':>9}{'peak_CV':>8}"
        f" | {'int_mean':>9}{'int_var':>9}{'int_CV':>8}"
    )
    print(hdr)
    print("-" * len(hdr))
    for placement in PLACEMENTS:
        for gmax in GMAXES:
            r = results[(placement, gmax)]
            pm, pv, pcv = summarise(r["peak"])
            im, iv, icv = summarise(r["integral"])
            print(
                f"{placement:<12}{gmax:>5.1f} | {pm:>9.3f}{pv:>9.4f}{pcv:>8.3f}"
                f" | {im:>9.2f}{iv:>9.3f}{icv:>8.3f}"
            )
        print("-" * len(hdr))

    # --- suppression vs baseline ----------------------------------------
    print()
    print("=" * 78)
    print("SUPPRESSION vs gmax=0 BASELINE  (1 - x/x_baseline; higher = more suppressed)")
    print("=" * 78)
    print("comparison of VARIANCE suppression against MEAN reduction, per placement")
    hdr2 = (
        f"{'placement':<12}{'gmax':>5} | {'peak_var_supp':>14}{'peak_mean_red':>14}"
        f" | {'int_var_supp':>13}{'int_mean_red':>13}"
    )
    print(hdr2)
    print("-" * len(hdr2))
    pbase = results[(PLACEMENTS[0], 0.0)]  # placement-independent baseline
    pk_var0, pk_mean0 = pbase["peak"].var(), pbase["peak"].mean()
    in_var0, in_mean0 = pbase["integral"].var(), pbase["integral"].mean()
    for placement in PLACEMENTS:
        for gmax in GMAXES:
            if gmax == 0.0:
                continue
            r = results[(placement, gmax)]
            pvs = 1.0 - r["peak"].var() / pk_var0
            pmr = 1.0 - r["peak"].mean() / pk_mean0
            ivs = 1.0 - r["integral"].var() / in_var0
            imr = 1.0 - r["integral"].mean() / in_mean0
            print(
                f"{placement:<12}{gmax:>5.1f} | {pvs:>14.3f}{pmr:>14.3f} | {ivs:>13.3f}{imr:>13.3f}"
            )
        print("-" * len(hdr2))


if __name__ == "__main__":
    main()
