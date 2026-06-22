"""Step-3c tests: real RA1 re-base + Kv3.1 + Ih (the BANKED, validated results).

These assert the step-3c deliverable that IS validated:
  - RA1 passive triple (R_in, C_m, tau) after the spine/truncation correction.
  - Kv3.1 high-threshold voltage-clamp magnitude (~12 nA @ 0 mV, small @ -30 mV).
  - Ih voltage sag (~5 mV for a -150 pA step).
  - The single AIS-initiated evoked spike on the no-pacemaker spike-machinery cell
    (which rests near -70 mV).

It ALSO pins the CHARACTERISED NEGATIVE RESULT that blocks repetitive firing: the
spurious steady-state Na WINDOW current of the m^3 h transient, with an inward
peak near -40 mV where the high-threshold Kv3 is silent. This is a regression
guard on the diagnostic (``na_window_iv``) and documents why step 3c-B (a
state-based Na with no window) is needed -- it is NOT a fidelity claim.

A single cell is built per fixture (module scope) to avoid NEURON global-state
issues from constructing many cells in one process.
"""

import numpy as np
import pytest

from models.ra_pn_phase1 import (
    FIRE_SOMA_GKV3_NS,
    ZEMEL23_CM_PF,
    ZEMEL23_KV3_VC_0MV_NA,
    ZEMEL23_RIN_BAND,
    ZEMEL23_SAG_MV,
    build_firing_cell,
    build_ra1_passive_cell,
    na_window_iv,
    voltage_clamp_kv3,
)


# --------------------------------------------------------------- passive triple
def test_ra1_passive_triple() -> None:
    """RA1 passive fit: R_in in the 177-190 band, C_m ~115 pF, tau finite."""
    cell = build_ra1_passive_cell()
    m = cell.measure_passive()
    assert ZEMEL23_RIN_BAND[0] - 10 < m["R_in_MOhm"] < ZEMEL23_RIN_BAND[1] + 10, (
        f"R_in {m['R_in_MOhm']:.1f} MOhm outside 177-190 band (+/-10)"
    )
    assert abs(m["C_m_pF"] - ZEMEL23_CM_PF) / ZEMEL23_CM_PF < 0.05, (
        f"C_m {m['C_m_pF']:.1f} pF not within 5% of {ZEMEL23_CM_PF}"
    )
    assert 10.0 < m["tau_ms"] < 30.0, f"tau {m['tau_ms']:.1f} ms implausible"


# ------------------------------------------------------------------- Kv3.1 VC
def test_kv3_vc_high_threshold_magnitude() -> None:
    """Kv3.1 VC: ~12 nA at a 0 mV step; small high-threshold current at -30 mV."""
    holds, ik = voltage_clamp_kv3([-30.0, 0.0])
    i_m30, i_0 = float(ik[0]), float(ik[1])
    assert abs(i_0 - ZEMEL23_KV3_VC_0MV_NA) / ZEMEL23_KV3_VC_0MV_NA < 0.25, (
        f"Kv3 current at 0 mV {i_0:.2f} nA >25% off {ZEMEL23_KV3_VC_0MV_NA}"
    )
    # High threshold: the -30 mV current is a small fraction of the 0 mV current.
    assert 0.0 < i_m30 < 0.15 * i_0, (
        f"Kv3 not high-threshold: {i_m30:.2f} nA at -30 mV vs {i_0:.2f} nA at 0 mV"
    )


def test_kv3_vc_scales_with_gbar() -> None:
    """Sanity: doubling the Kv3 conductance ~doubles the 0 mV VC current."""
    _, ik1 = voltage_clamp_kv3([0.0], gbar_total_nS=FIRE_SOMA_GKV3_NS)
    _, ik2 = voltage_clamp_kv3([0.0], gbar_total_nS=2 * FIRE_SOMA_GKV3_NS)
    assert 1.8 < ik2[0] / ik1[0] < 2.2


# ---------------------------------------------------------------------- Ih sag
def test_ih_sag_present() -> None:
    """Ih produces a depolarising sag near 5 mV for a -150 pA step (Zemel 2021)."""
    # Pacemaker-only (Ih) on the passive soma; no Na/NaP trap, no AIS.
    cell = build_firing_cell(gnap_nS=0.0, gih_nS=25.0, with_ais=False)
    sag = cell.measure_sag(amp_nA=-0.15)
    assert 3.0 < sag["sag_mV"] < 8.0, (
        f"Ih sag {sag['sag_mV']:.2f} mV not near target {ZEMEL23_SAG_MV} mV"
    )
    assert sag["V_min"] < sag["V_ss"], "sag must depolarise back from the trough"


# --------------------------------- characterised negative result (the artifact)
def test_na_window_current_artifact() -> None:
    """DOCUMENTS the m^3 h Na window: an inward (negative) steady-state peak near
    -40 mV -- the depolarisation-block cause that step 3c-B removes.

    Regression guard on the diagnostic, NOT a fidelity claim.
    """
    holds, ina = na_window_iv(np.arange(-70.0, -9.0, 5.0))
    assert ina.min() < -0.02, "expected a measurable inward Na window current"
    v_peak = float(holds[int(np.argmin(ina))])
    assert -50.0 <= v_peak <= -30.0, (
        f"Na window inward peak at {v_peak:.0f} mV, expected the -50..-30 mV band"
    )


# --------------------------------------------- evoked spike machinery (rests ~-70)
@pytest.fixture(scope="module")
def spiker():
    """No-pacemaker spike machinery (soma 174 nS + high-Na AIS): rests near -70."""
    return build_firing_cell(gnap_nS=0.0, gih_nS=0.0, with_ais=True)


def test_spike_machinery_rests_near_minus70(spiker) -> None:
    """Without the pacemaker the cell has a clean resting potential near -70 mV
    (the m^3 h window only traps it when driven up; see module docstring)."""
    _, v = spiker.run_free(tstop_ms=200.0, dt_ms=0.05)
    assert -76.0 < float(v[-1]) < -62.0, f"rest {float(v[-1]):.1f} mV not near -70"


def test_spike_machinery_fires_on_step(spiker) -> None:
    """A depolarising step evokes at least one AIS-initiated spike."""
    assert spiker.count_spikes(0.10) >= 1
