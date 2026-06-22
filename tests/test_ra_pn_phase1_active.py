"""Step-2 active-soma tests for RAPNPhase1: evoked Zemel-like APs at 24 C.

Asserts the QUALITATIVE Zemel adult AP signature and the parameters that match
well (threshold, amplitude, max depol/repol rate, Na activation Boltzmann),
plus that the passive R_in survives channel insertion.

HALF-WIDTH is deliberately asserted with a WIDE, documented band: with the
stand-in's passive dendrites the somatic afterdepolarisation inflates the FWHM
to ~1.1 ms vs Zemel's 0.6 ms (a +~80% mismatch, flagged in the model report).
This is a known stand-in limitation pending active dendrites / an AIS (and the
step-3 resurgent/persistent Na), NOT a fidelity claim -- the bound here is a
regression guard, not a within-tolerance assertion of the 0.6 ms target.

To avoid NEURON global-state issues from building many cells in one process,
a single tuned cell is built in a module-scoped fixture and reused.
"""

import numpy as np
import pytest
from neuron import h

from models.ra_pn_phase1 import (
    REPORT_AMP_NA,
    ZEMEL_AP_AMPLITUDE_MV,
    ZEMEL_AP_MAX_DEPOL_VS,
    ZEMEL_AP_MAX_REPOL_VS,
    ZEMEL_AP_THRESHOLD_MV,
    ZEMEL_ENA_MV,
    ZEMEL_RIN_MOHM,
    build_tuned_cell,
    voltage_clamp_minf,
)


def test_na_activation_matches_zemel_boltzmann() -> None:
    """VC: na_zemel_trans steady-state activation reproduces Zemel V_half/slope."""
    from scipy.optimize import curve_fit

    holds, m = voltage_clamp_minf(np.arange(-90, 1, 5.0))
    boltz = lambda V, vh, k: 1.0 / (1.0 + np.exp(-(V - vh) / k))  # noqa: E731
    (vh, k), _ = curve_fit(boltz, holds, m, p0=[-44.6, 6.6])
    assert abs(vh - (-44.6)) < 1.0, f"Na V_half {vh:.2f} != Zemel -44.6"
    assert abs(k - 6.6) < 0.5, f"Na slope {k:.2f} != Zemel 6.6"
    assert abs(boltz(-44.6, vh, k) - 0.5) < 0.02


@pytest.fixture(scope="module")
def tuned():
    """One tuned active cell, reused across tests (avoids many-cell global state)."""
    return build_tuned_cell()


@pytest.fixture(scope="module")
def ap(tuned):
    metrics = tuned.measure_ap(REPORT_AMP_NA)
    assert metrics is not None, "tuned cell did not produce an evoked AP"
    return metrics


def test_subthreshold_rin_survives_channel_insertion(tuned) -> None:
    """Active conductances are ~0 at rest, so R_in stays near the 190 MOhm target."""
    r_in = tuned.measure_input_resistance()["R_in_MOhm"]
    assert abs(r_in - ZEMEL_RIN_MOHM) / ZEMEL_RIN_MOHM < 0.25, (
        f"R_in {r_in:.1f} MOhm drifted >25% from {ZEMEL_RIN_MOHM} after insertion"
    )


def test_evoked_spike_fires(tuned) -> None:
    """A suprathreshold step evokes at least one action potential."""
    assert tuned.count_spikes(REPORT_AMP_NA) >= 1


def test_ap_threshold_near_zemel(ap) -> None:
    """AP threshold within ~8 mV of Zemel adult -54 mV."""
    assert abs(ap["threshold_mV"] - ZEMEL_AP_THRESHOLD_MV) < 8.0, (
        f"threshold {ap['threshold_mV']:.1f} mV not near Zemel {ZEMEL_AP_THRESHOLD_MV}"
    )


def test_ap_amplitude_within_tolerance(ap) -> None:
    """AP amplitude within 25% of Zemel adult ~90 mV, peak below E_Na."""
    assert abs(ap["amplitude_mV"] - ZEMEL_AP_AMPLITUDE_MV) / ZEMEL_AP_AMPLITUDE_MV < 0.25
    assert ap["peak_mV"] < ZEMEL_ENA_MV, "absolute peak must stay below E_Na"


def test_ap_rates_within_tolerance(ap) -> None:
    """Max depolarisation and repolarisation rates within 25% of Zemel adult."""
    assert abs(ap["max_depol_Vs"] - ZEMEL_AP_MAX_DEPOL_VS) / ZEMEL_AP_MAX_DEPOL_VS < 0.25, (
        f"max depol {ap['max_depol_Vs']:.0f} V/s >25% off {ZEMEL_AP_MAX_DEPOL_VS}"
    )
    assert abs(ap["max_repol_Vs"] - ZEMEL_AP_MAX_REPOL_VS) / ZEMEL_AP_MAX_REPOL_VS < 0.25, (
        f"max repol {ap['max_repol_Vs']:.0f} V/s >25% off {ZEMEL_AP_MAX_REPOL_VS}"
    )


def test_ap_halfwidth_in_documented_band(ap) -> None:
    """Half-width regression guard (WIDE band; see module docstring).

    Zemel target is 0.6 ms; the stand-in's dendritic ADP inflates FWHM to ~1.1
    ms (flagged >25% off). This bound only catches gross regressions, it is NOT
    a claim that 0.6 ms is matched.
    """
    assert 0.4 < ap["half_width_ms"] < 1.4, (
        f"half-width {ap['half_width_ms']:.3f} ms outside the documented stand-in band"
    )


def test_no_resurgent_or_persistent_na(tuned) -> None:
    """Step 2 must NOT introduce resurgent/persistent Na (those are step 3)."""
    soma = tuned._soma_sec
    # Only the transient Na and the Kv3-like K should be present (+ pas).
    assert soma.has_membrane("na_zemel_trans")
    assert soma.has_membrane("kv3_dr")
    # No resurgent/persistent Na mechanism should even be registered yet.
    for forbidden in ("na_resurgent", "nap", "na_persistent", "narsg"):
        assert not hasattr(h, forbidden), f"step-3 mechanism {forbidden} present in step 2"
