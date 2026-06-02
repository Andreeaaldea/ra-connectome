"""Tests for the Monte Carlo power analysis (F1 falsifier)."""

import math

import pytest

from stats.power_analysis import (
    fit_lme_and_test_interaction,
    power_grid_sweep,
    run_power_simulation,
)
from synthetic.generator import generate_synthetic_dataset

# Hypothesis-true cell-type slopes (INs lose LMAN input faster than PNs).
HYP_DELTA_PN = -0.3
HYP_DELTA_IN = -0.7
# Null: identical slopes, so no interaction.
NULL_DELTA = -0.3


def test_fit_returns_pvalue():
    """fit_lme_and_test_interaction returns a well-formed dict."""
    df = generate_synthetic_dataset(
        n_birds_per_timepoint=6,
        n_pns_per_bird=10,
        n_ins_per_bird=8,
        delta_pn=HYP_DELTA_PN,
        delta_in=HYP_DELTA_IN,
        seed=0,
    )
    for encoding in ("continuous", "categorical"):
        result = fit_lme_and_test_interaction(df, encoding)
        assert set(result) == {"p_value", "converged"}
        assert isinstance(result["converged"], bool)
        assert result["converged"], f"{encoding} fit should converge on clean data"
        assert isinstance(result["p_value"], float)
        assert 0.0 <= result["p_value"] <= 1.0


def test_null_regime_power_near_alpha():
    """Under the null, the false-positive rate should sit near alpha = 0.05."""
    result = run_power_simulation(
        n_birds_per_timepoint=6,
        n_pns_per_bird=15,
        n_ins_per_bird=10,
        sigma_bird=0.3,
        sigma_cell=0.4,
        delta_pn=NULL_DELTA,
        delta_in=NULL_DELTA,
        timepoint_encoding="continuous",
        n_simulations=200,
        seed_base=1000,
    )
    assert result["n_converged"] > 0
    assert math.isclose(result["power"], 0.05, abs_tol=0.04)


def test_hypothesis_regime_power_increases_with_n():
    """Power should rise with more birds under the hypothesis-true regime."""
    common = dict(
        n_pns_per_bird=15,
        n_ins_per_bird=10,
        sigma_bird=0.3,
        sigma_cell=0.4,
        delta_pn=HYP_DELTA_PN,
        delta_in=HYP_DELTA_IN,
        timepoint_encoding="continuous",
        n_simulations=100,
    )
    low = run_power_simulation(n_birds_per_timepoint=3, seed_base=2000, **common)
    high = run_power_simulation(n_birds_per_timepoint=10, seed_base=3000, **common)
    assert high["power"] > low["power"]


def test_both_encodings_run():
    """power_grid_sweep runs with both encodings without error."""
    result = power_grid_sweep(
        n_birds_grid=[3],
        sigma_bird_grid=[0.3],
        regimes={"hypothesis": (HYP_DELTA_PN, HYP_DELTA_IN)},
        encodings=["continuous", "categorical"],
        n_pns_per_bird=8,
        n_ins_per_bird=6,
        n_simulations=10,
    )
    assert set(result["encoding"]) == {"continuous", "categorical"}
    assert len(result) == 2


def test_grid_output_columns():
    """power_grid_sweep output has the expected long-format columns."""
    result = power_grid_sweep(
        n_birds_grid=[3, 4],
        sigma_bird_grid=[0.3],
        regimes={"hypothesis": (HYP_DELTA_PN, HYP_DELTA_IN)},
        encodings=["continuous"],
        n_pns_per_bird=8,
        n_ins_per_bird=6,
        n_simulations=10,
    )
    assert list(result.columns) == [
        "regime",
        "encoding",
        "n_birds",
        "sigma_bird",
        "power",
        "n_converged",
    ]
    assert len(result) == 2  # 2 n_birds x 1 sigma x 1 regime x 1 encoding


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
