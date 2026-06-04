"""AMPA/NMDA integration tests for RAPNMinimal (sanity check 2).

These tests assert the QUALITATIVE direction and the NMDA Mg-block
voltage-dependence, not exact magnitudes. Thresholds are anchored to the
diagnostic values recorded in notebooks/explore_nmda_engagement.py (commit
199ad22) but use generous tolerances.

NOTE: we deliberately do NOT unit-test the coincident regenerative NMDA "jump".
That upper branch is entangled with the soma's Hodgkin-Huxley dynamics (it is an
active, heat-block-attenuated somatic event, not a clean dendritic NMDA
plateau), so it is brittle to assert on. It is characterised qualitatively in
the inspection notebook (notebooks/04_ra_pn_inspection.ipynb, figure 2) instead.
"""

import numpy as np
import pytest
from neuron import h

from models.ra_pn_minimal import RAPNMinimal


def mg_unblocked(v: float) -> float:
    """Unblocked NMDA fraction B(v) (Jahr & Stevens 1990, as in nmda.mod)."""
    return 1.0 / (1.0 + np.exp(-0.062 * v) * 1.0 / 3.57)


@pytest.fixture(scope="module", autouse=True)
def _nmda_registered() -> None:
    """Instantiating the model triggers _ensure_nmda_loaded(), so h.NMDA exists.

    The standalone voltage-clamp test below builds its own section + h.NMDA, so
    the mechanism must be registered even if that test runs first.
    """
    RAPNMinimal()
    assert hasattr(h, "NMDA"), "NMDA mechanism not registered (run nrnivmodl)"


def _somatic_peak(kind: str, weight: float) -> float:
    """Peak somatic depolarisation (mV above pre-stim baseline) for one volley.

    kind is "ampa" (HVC) or "nmda" (LMAN); a single volley is delivered at
    t=50 ms with no inhibition (gmax=0).
    """
    cell = RAPNMinimal()
    cell.set_gaba_conductance(0.0)  # no inhibition
    if kind == "ampa":
        cell.add_ampa_event(50.0, weight)
    elif kind == "nmda":
        cell.add_nmda_event(50.0, weight)
    else:  # pragma: no cover - guard
        raise ValueError(kind)
    t, v = cell.run(200.0)
    baseline = v[(t >= 40.0) & (t < 50.0)].mean()
    return float((v[t >= 50.0] - baseline).max())


def _peak_clamped_g(kind: str, hold_mv: float, weight: float = 1.0e-3) -> float:
    """Peak synaptic conductance g (uS) under voltage clamp at a fixed hold.

    Builds a standalone passive section, a single point process (h.NMDA or
    h.Exp2Syn), and a tight h.SEClamp holding the section at hold_mv, then
    delivers one event and records the synapse's g. Isolating the synapse on a
    clamped single-compartment section removes the soma/HH and cable dynamics so
    we measure the mechanism's intrinsic voltage-dependence directly.
    """
    sec = h.Section(name=f"clamp_{kind}_{int(round(hold_mv))}")
    sec.L = 20.0
    sec.diam = 20.0
    sec.nseg = 1
    sec.insert("pas")

    if kind == "nmda":
        syn = h.NMDA(sec(0.5))
        syn.mg = 1.0  # mM, matches the model's LMAN synapses
    elif kind == "ampa":
        syn = h.Exp2Syn(sec(0.5))
        syn.tau1 = 0.2
        syn.tau2 = 2.0
        syn.e = 0.0
    else:  # pragma: no cover - guard
        raise ValueError(kind)

    clamp = h.SEClamp(sec(0.5))
    clamp.dur1 = 1.0e9
    clamp.amp1 = hold_mv
    clamp.rs = 1.0e-3  # MOhm, very low series resistance => tight clamp

    stim = h.NetStim()
    stim.number = 1
    stim.start = 5.0
    stim.noise = 0
    nc = h.NetCon(stim, syn)
    nc.delay = 0.0
    nc.weight[0] = weight

    g_vec = h.Vector()
    g_vec.record(syn._ref_g)

    h.dt = 0.025
    h.finitialize(hold_mv)
    h.continuerun(150.0)
    return float(np.asarray(g_vec).max())


def test_nmda_alone_is_mg_blocked_at_rest() -> None:
    """Sanity check 2 (1): NMDA(LMAN) alone barely moves the soma at rest."""
    peak = _somatic_peak("nmda", 8.0e-4)
    # Diagnostic value ~1.7 mV; assert a small, positive somatic effect.
    assert 0.0 < peak < 3.0, f"NMDA-alone somatic peak {peak:.3f} mV not small"
    # At rest the local unblocked fraction is ~6% (the Mg block is mostly on).
    assert 0.05 < mg_unblocked(-65.0) < 0.07


def test_ampa_alone_is_roughly_linear_and_dominant_at_rest() -> None:
    """Sanity check 2 (2): AMPA(HVC) is fast, ~linear, and dominant at rest."""
    p1 = _somatic_peak("ampa", 1.0e-4)
    p2 = _somatic_peak("ampa", 2.0e-4)
    # Diagnostic: ~1.56 mV at 1e-4 and ~3.18 mV at 2e-4 (ratio ~2.04).
    assert 1.0 < p1 < 2.2, f"AMPA peak at 1e-4 = {p1:.3f} mV out of range"
    assert 2.2 < p2 < 4.2, f"AMPA peak at 2e-4 = {p2:.3f} mV out of range"
    # Doubling the weight roughly doubles the peak (roughly linear transient).
    assert 1.6 < p2 / p1 < 2.4, f"AMPA not ~linear: p2/p1 = {p2 / p1:.2f}"

    # AMPA per unit weight is far more effective at rest than NMDA per unit
    # weight, because the NMDA conductance is Mg-blocked near rest.
    p_nmda = _somatic_peak("nmda", 8.0e-4)
    ampa_per_weight = p1 / 1.0e-4
    nmda_per_weight = p_nmda / 8.0e-4
    assert ampa_per_weight > 3.0 * nmda_per_weight, (
        f"AMPA/weight {ampa_per_weight:.0f} not >> NMDA/weight {nmda_per_weight:.0f}"
    )


def test_nmda_conductance_is_voltage_dependent() -> None:
    """Sanity check 2 (3): NMDA g is voltage-dependent (the Mg block), AMPA is not.

    Same event under voltage clamp at a hyperpolarised (-80 mV) vs depolarised
    (-40 mV) hold. The Mg block predicts B(-80) ~ 0.024 and B(-40) ~ 0.23, so
    the NMDA conductance should be several-fold larger at -40 mV.
    """
    g_hyper = _peak_clamped_g("nmda", -80.0)
    g_depol = _peak_clamped_g("nmda", -40.0)
    assert g_hyper > 0.0 and g_depol > 0.0
    # Clearly larger when depolarised (expected ratio ~9.6x); assert >3x.
    assert g_depol > 3.0 * g_hyper, (
        f"NMDA g not clearly voltage-dependent: g(-40)={g_depol:.3e}, g(-80)={g_hyper:.3e}"
    )
    # The conductance ratio should track the Mg-block fraction ratio B(-40)/B(-80).
    expected = mg_unblocked(-40.0) / mg_unblocked(-80.0)
    ratio = g_depol / g_hyper
    assert 0.5 * expected < ratio < 2.0 * expected, (
        f"NMDA g ratio {ratio:.2f} inconsistent with B(v) ratio {expected:.2f}"
    )

    # Control: an AMPA (Exp2Syn) conductance is NOT voltage-dependent -- peak g
    # is essentially identical at the two holds.
    a_hyper = _peak_clamped_g("ampa", -80.0)
    a_depol = _peak_clamped_g("ampa", -40.0)
    assert abs(a_depol - a_hyper) / a_hyper < 0.05, (
        f"AMPA g unexpectedly voltage-dependent: {a_hyper:.3e} vs {a_depol:.3e}"
    )
