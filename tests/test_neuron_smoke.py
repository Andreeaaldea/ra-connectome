"""Smoke test: confirms NEURON is installed and can run a trivial simulation.

This goes beyond importing NEURON — it builds a single passive soma, injects a
current step, runs the standard fixed-step integrator, and checks that the
recorded membrane potential is a non-empty, finite vector that actually moved
away from its resting baseline once the current turned on.
"""

import math

import numpy as np


def _is_finite_vector(values: list[float]) -> bool:
    """Return True iff every entry is a finite real number (no NaN/inf)."""
    return all(math.isfinite(v) for v in values)


def test_neuron_runs_passive_soma() -> None:
    """NEURON can build a passive soma, inject current, and integrate it."""
    import neuron
    from neuron import h

    assert neuron is not None

    # continuerun / run live in the standard run library.
    h.load_file("stdrun.hoc")

    # Single passive soma section.
    soma = h.Section(name="soma")
    soma.L = 20
    soma.diam = 20
    soma.insert("pas")

    # Current clamp delivering a step partway through the run.
    stim = h.IClamp(soma(0.5))
    stim.delay = 5.0  # ms
    stim.dur = 40.0  # ms
    stim.amp = 0.1  # nA

    # Record membrane potential and time.
    v_vec = h.Vector()
    t_vec = h.Vector()
    v_vec.record(soma(0.5)._ref_v)
    t_vec.record(h._ref_t)

    h.dt = 0.025  # ms, explicit fixed time step
    h.finitialize(-65.0)
    h.continuerun(50.0)

    voltages = list(v_vec)

    # Vector is non-empty.
    assert len(voltages) > 0

    # All recorded values are finite (no NaN / inf).
    assert _is_finite_vector(voltages)

    # Voltage actually changed from the -65 mV baseline after the step.
    baseline = voltages[0]
    assert abs(baseline - (-65.0)) < 1e-6
    assert max(abs(np.asarray(voltages) - baseline)) > 1.0
