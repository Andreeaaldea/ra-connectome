"""EXPLORATORY NMDA-engagement diagnostic (sanity check 2 + Mg-relief map).

Scratch exploration in notebooks/ (NOT pipeline code, NOT a test). Drives the
existing RAPNMinimal through its PUBLIC API only; does not modify the class,
nmda.mod, or the geometry.

Why record all three dendrites
------------------------------
The Mg2+ block relief is LOCAL to the dendritic compartment where the NMDA
synapses sit. LMAN (NMDA) synapses are distributed round-robin over
dend_a/dend_b/dend_c, so the somatic voltage UNDERSTATES the relief actually
reached at the synapses. We therefore record soma + all three dendrite mids and
read the Mg-block unblocked fraction from the dendritic traces.

Mg-block unblocked fraction (Jahr & Stevens 1990, as in nmda.mod):
    B(v) = 1 / (1 + exp(-0.062 * v) * 1.0 / 3.57)
At rest (-65 mV) B ~= 0.06 (6% unblocked). B reaches ~0.20 at v ~= -43 mV and
~0.25 at v ~= -38 mV, so "20-25% local relief" requires the DENDRITE to reach
roughly -43..-38 mV.

No inhibition anywhere in this diagnostic (gmax = 0).
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from models.ra_pn_minimal import RAPNMinimal  # noqa: E402

TSTOP: float = 200.0
T_EVENT: float = 50.0
DENDS: tuple[str, ...] = ("dend_a", "dend_b", "dend_c")


def mg_unblocked(v: np.ndarray) -> np.ndarray:
    """Unblocked NMDA fraction B(v) from recorded voltage (mV)."""
    return 1.0 / (1.0 + np.exp(-0.062 * v) * 1.0 / 3.57)


def simulate(ampa_w: float, nmda_w: float) -> dict[str, float]:
    """Run one coincident-volley rendition (gmax=0) and return engagement metrics.

    ampa_w / nmda_w are per-synapse weights (uS); 0 omits that population.
    """
    cell = RAPNMinimal()
    cell.set_gaba_conductance(0.0)  # no inhibition
    for name in DENDS:
        cell.record_v(name)
    if ampa_w > 0.0:
        cell.add_ampa_event(T_EVENT, ampa_w)
    if nmda_w > 0.0:
        cell.add_nmda_event(T_EVENT, nmda_w)
    t, v_soma = cell.run(TSTOP)
    rec = cell.recordings

    base_soma = v_soma[(t >= 40.0) & (t < 50.0)].mean()
    peak_soma = float(v_soma.max() - base_soma)

    dend_depols = []
    dend_peak_B = []
    for name in DENDS:
        vd = rec[name]
        base_d = vd[(t >= 40.0) & (t < 50.0)].mean()
        dend_depols.append(float(vd.max() - base_d))
        dend_peak_B.append(float(mg_unblocked(vd).max()))
    return {
        "peak_soma": peak_soma,
        "peak_dend": max(dend_depols),
        "peak_local_B": max(dend_peak_B),
        "soma_vmax_abs": float(v_soma.max()),
        "dend_vmax_abs": float(max(rec[n].max() for n in DENDS)),
        "spiked": bool(v_soma.max() > 0.0),
        # Branch flag: the graded branch peaks <10 mV depol, the regenerative
        # upper branch ~60 mV; 25 mV cleanly separates them. NOTE this jump need
        # NOT cross 0 mV -- at celsius=35 the somatic HH event is heat-block-
        # attenuated and peaks near 0 mV, so a 0-crossing "spike" test misses it.
        "jumped": bool(peak_soma > 25.0),
    }


def part1() -> None:
    print("=" * 80)
    print("PART 1 - INTEGRATION / COINCIDENCE  (sanity check 2; gmax=0)")
    print("=" * 80)

    print("\n[1a] NMDA (LMAN) ALONE from rest -- expect near-zero somatic effect (Mg block)")
    print(
        f"{'nmda_w(uS)':>11} | {'peakSoma(mV)':>12}{'peakDend(mV)':>12}{'localB':>8}{'spiked':>8}"
    )
    print("-" * 53)
    nmda_alone: dict[float, dict[str, float]] = {}
    for w in (2e-4, 4e-4, 8e-4, 1.2e-3, 1.6e-3):
        r = simulate(0.0, w)
        nmda_alone[w] = r
        print(
            f"{w:>11.1e} | {r['peak_soma']:>12.3f}{r['peak_dend']:>12.3f}"
            f"{r['peak_local_B']:>8.3f}{str(r['spiked']):>8}"
        )

    print("\n[1b] AMPA (HVC) ALONE -- expect a fast, roughly linear transient")
    print(f"{'ampa_w(uS)':>11} | {'peakSoma(mV)':>12}{'peakDend(mV)':>12}{'spiked':>8}")
    print("-" * 45)
    ampa_alone: dict[float, dict[str, float]] = {}
    for w in (5e-5, 1e-4, 2e-4, 3e-4, 4e-4):
        r = simulate(w, 0.0)
        ampa_alone[w] = r
        print(f"{w:>11.1e} | {r['peak_soma']:>12.3f}{r['peak_dend']:>12.3f}{str(r['spiked']):>8}")

    print("\n[1c] COINCIDENT AMPA+NMDA at t=50 ms  (fixed LMAN nmda_w=8.0e-04 uS)")
    print("     supralinearity = peak(A+N) - [peak(A alone) + peak(N alone)]  (>0 = NMDA")
    print("     coincidence signature). HVC sets the depolarisation that relieves Mg block.")
    nmda_w = 8e-4
    n_alone_peak = nmda_alone[nmda_w]["peak_soma"]
    print(f"     reference: peak(NMDA alone, 8.0e-04) = {n_alone_peak:.3f} mV (soma)")
    print(
        f"\n{'ampa_w(uS)':>11} | {'A+N soma':>9}{'A alone':>9}{'N alone':>9}"
        f"{'supralin':>9}{'localB':>8}{'spiked':>8}"
    )
    print("-" * 64)
    for w in (1e-4, 2e-4, 3e-4, 3.5e-4, 4e-4):
        r = simulate(w, nmda_w)
        a_alone_peak = simulate(w, 0.0)["peak_soma"]
        supralin = r["peak_soma"] - (a_alone_peak + n_alone_peak)
        print(
            f"{w:>11.1e} | {r['peak_soma']:>9.3f}{a_alone_peak:>9.3f}"
            f"{n_alone_peak:>9.3f}{supralin:>9.3f}{r['peak_local_B']:>8.3f}"
            f"{str(r['spiked']):>8}"
        )


def part2() -> None:
    print("\n" + "=" * 80)
    print("PART 2 - Mg-RELIEF / OPERATING-POINT MAP  (sweep HVC, fixed coincident LMAN)")
    print("=" * 80)
    nmda_w = 8e-4
    print(f"fixed LMAN nmda_w = {nmda_w:.1e} uS, coincident at t=50 ms; gmax=0")
    print(
        f"\n{'ampa_w(uS)':>11} | {'peakDendV':>10}{'localB':>8}{'peakSomaV':>10}"
        f"{'dendVabs':>9}{'somaVabs':>9}{'jumped':>8}"
    )
    print("-" * 67)

    hvc_grid = (1e-4, 2e-4, 3e-4, 3.5e-4, 4e-4, 4.5e-4, 5e-4, 6e-4)
    rows: list[tuple[float, dict[str, float]]] = []
    for w in hvc_grid:
        r = simulate(w, nmda_w)
        rows.append((w, r))
        # peak dend/soma V relative to -65 rest, plus absolute V for jump diagnosis
        print(
            f"{w:>11.1e} | {r['peak_dend']:>10.2f}{r['peak_local_B']:>8.3f}"
            f"{r['peak_soma']:>10.2f}{r['dend_vmax_abs']:>9.1f}"
            f"{r['soma_vmax_abs']:>9.1f}{str(r['jumped']):>8}"
        )

    # Locate the jump: first weight where the cell leaves the graded branch.
    # Classify by the regenerative-jump flag (soma depol > 25 mV), NOT a 0 mV
    # spike test -- the heat-blocked upper branch peaks below 0 mV.
    jumped = [(w, r) for w, r in rows if r["jumped"]]
    stable = [(w, r) for w, r in rows if not r["jumped"]]

    print("\n--- JUMP LOCATION ---")
    if jumped and stable:
        last_stable_w, last_stable = stable[-1][0], stable[-1][1]
        first_jump_w, first_jump = jumped[0][0], jumped[0][1]
        print(
            f"  highest STABLE (graded) HVC weight : {last_stable_w:.1e} uS "
            f"(soma depol {last_stable['peak_soma']:.1f} mV)"
        )
        print(
            f"  first JUMPED HVC weight            : {first_jump_w:.1e} uS "
            f"(soma depol {first_jump['peak_soma']:.1f} mV)"
        )
        print(
            f"  at the jump: dend Vabs = {first_jump['dend_vmax_abs']:.1f} mV, "
            f"soma Vabs = {first_jump['soma_vmax_abs']:.1f} mV "
            f"(E_Na ~ +50 mV; NMDA reversal = 0 mV)"
        )
        if first_jump["soma_vmax_abs"] > first_jump["dend_vmax_abs"]:
            print("  -> soma Vabs > dend Vabs: an ACTIVE somatic (HH) event drives the")
            print("     upper branch (a passive dendritic plateau could not make soma")
            print("     exceed dend). But at celsius=35 it is heat-block-attenuated and")
            print("     peaks near 0 mV, NOT near E_Na (+50) -- an abortive HH spike, while")
            print("     the dendrite sits at an NMDA plateau near its 0 mV reversal.")
        else:
            print("  -> dend Vabs >= soma Vabs: upper branch is dendritic (NMDA plateau).")
    elif not jumped:
        print("  no jump within the swept range (all weights stayed on graded branch).")
    else:
        print("  all swept weights jumped (no stable branch sampled).")

    print("\n--- HIGHEST STABLE-BRANCH Mg RELIEF (below the jump) ---")
    if stable:
        best_w, best = max(stable, key=lambda x: x[1]["peak_local_B"])  # noqa: B023
        print(
            f"  highest peak local B on the STABLE subthreshold branch: "
            f"{best['peak_local_B']:.3f} ({best['peak_local_B'] * 100:.1f}%)"
        )
        print(
            f"  reached at HVC weight {best_w:.1e} uS "
            f"(peak dend V = {best['peak_dend']:.2f} mV above rest, "
            f"dend Vabs = {best['dend_vmax_abs']:.1f} mV)"
        )
        if best["peak_local_B"] >= 0.20:
            print("  ANSWER: YES -- a stable subthreshold point reaches >=20% local relief.")
        else:
            print("  ANSWER: NO -- the jump PRE-EMPTS >=20-25% relief; the stable branch")
            print(
                f"          caps local relief at ~{best['peak_local_B'] * 100:.0f}%, "
                "and crossing higher triggers the somatic HH jump instead."
            )
    else:
        print("  no stable branch sampled.")


if __name__ == "__main__":
    print("EXPLORATORY NMDA-engagement diagnostic (scratch; not pipeline code)")
    print(
        f"B(v) = 1/(1 + exp(-0.062*v)*1.0/3.57); rest B(-65) = {mg_unblocked(np.array([-65.0]))[0]:.3f}"
    )
    part1()
    part2()
