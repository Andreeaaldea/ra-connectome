"""Tests for the synthetic connectome data generator."""

import numpy as np
import pandas as pd

from synthetic.generator import (
    generate_hypothesis_regime,
    generate_null_regime,
    generate_opposite_regime,
    generate_synthetic_dataset,
)

EXPECTED_COLUMNS = [
    "bird_id",
    "cell_id",
    "cell_type",
    "timepoint",
    "log_lman_hvc_ratio",
]


def _mean_drop_p25_to_p90(df: pd.DataFrame, cell_type: str) -> float:
    """Mean log_ratio at P90 minus mean log_ratio at P25 for one cell type."""
    sub = df[df["cell_type"] == cell_type]
    return sub.loc[sub["timepoint"] == 90, "log_lman_hvc_ratio"].mean() - sub.loc[
        sub["timepoint"] == 25, "log_lman_hvc_ratio"
    ].mean()


def test_returns_dataframe():
    df = generate_synthetic_dataset(
        n_birds_per_timepoint=2, n_pns_per_bird=3, n_ins_per_bird=2, seed=0
    )
    assert isinstance(df, pd.DataFrame)


def test_expected_columns():
    df = generate_synthetic_dataset(
        n_birds_per_timepoint=2, n_pns_per_bird=3, n_ins_per_bird=2, seed=0
    )
    assert list(df.columns) == EXPECTED_COLUMNS


def test_expected_row_count():
    timepoints = [25, 50, 70, 90]
    n_birds, n_pns, n_ins = 3, 5, 4
    df = generate_synthetic_dataset(
        n_birds_per_timepoint=n_birds,
        n_pns_per_bird=n_pns,
        n_ins_per_bird=n_ins,
        timepoints=timepoints,
        seed=0,
    )
    assert len(df) == len(timepoints) * n_birds * (n_pns + n_ins)


def test_cell_types():
    df = generate_synthetic_dataset(
        n_birds_per_timepoint=2, n_pns_per_bird=3, n_ins_per_bird=2, seed=0
    )
    assert set(df["cell_type"].unique()) == {"PN", "IN"}


def test_timepoints_match():
    timepoints = [25, 50, 70, 90]
    df = generate_synthetic_dataset(
        n_birds_per_timepoint=2,
        n_pns_per_bird=2,
        n_ins_per_bird=2,
        timepoints=timepoints,
        seed=0,
    )
    assert set(df["timepoint"].unique()) == set(timepoints)


def test_reproducibility():
    kwargs = dict(
        n_birds_per_timepoint=3, n_pns_per_bird=4, n_ins_per_bird=2, seed=42
    )
    df1 = generate_synthetic_dataset(**kwargs)
    df2 = generate_synthetic_dataset(**kwargs)
    pd.testing.assert_frame_equal(df1, df2)


def test_hypothesis_regime_slope_difference():
    df = generate_hypothesis_regime(
        n_birds_per_timepoint=50, n_pns_per_bird=20, n_ins_per_bird=20, seed=1
    )
    drop_pn = _mean_drop_p25_to_p90(df, "PN")
    drop_in = _mean_drop_p25_to_p90(df, "IN")
    # IN drop should be steeper (more negative) than PN drop.
    assert drop_in < drop_pn
    # And the gap should be on the order of delta_in - delta_pn = -0.4.
    assert (drop_pn - drop_in) > 0.2


def test_null_regime_equal_slopes():
    df = generate_null_regime(
        n_birds_per_timepoint=50, n_pns_per_bird=20, n_ins_per_bird=20, seed=2
    )
    drop_pn = _mean_drop_p25_to_p90(df, "PN")
    drop_in = _mean_drop_p25_to_p90(df, "IN")
    # Drops should be approximately equal under the null.
    assert abs(drop_pn - drop_in) < 0.15


def test_opposite_regime_slope_difference():
    df = generate_opposite_regime(
        n_birds_per_timepoint=50, n_pns_per_bird=20, n_ins_per_bird=20, seed=3
    )
    drop_pn = _mean_drop_p25_to_p90(df, "PN")
    drop_in = _mean_drop_p25_to_p90(df, "IN")
    # PN drop should be steeper (more negative) than IN drop.
    assert drop_pn < drop_in
    assert (drop_in - drop_pn) > 0.2


def test_bird_random_effect():
    """Bird-level intercepts induce within-bird correlation above cell noise alone.

    Variance of bird-mean log_ratios (after subtracting the cell-type x timepoint
    fixed effect) should be substantially larger than would arise from cell-level
    noise alone, which would scale as sigma_cell^2 / n_cells_per_bird.
    """
    sigma_bird = 0.4
    sigma_cell = 0.3
    n_cells_per_bird = 30  # 15 PNs + 15 INs
    df = generate_synthetic_dataset(
        n_birds_per_timepoint=40,
        n_pns_per_bird=15,
        n_ins_per_bird=15,
        sigma_bird=sigma_bird,
        sigma_cell=sigma_cell,
        seed=4,
    )

    # Subtract the cell-type x timepoint group mean from each cell so what
    # remains is u[b] + eps[c]. Bird means of these residuals isolate u[b].
    group_means = df.groupby(["cell_type", "timepoint"])[
        "log_lman_hvc_ratio"
    ].transform("mean")
    residuals = df["log_lman_hvc_ratio"] - group_means
    bird_means = residuals.groupby(df["bird_id"]).mean()

    observed_bird_var = float(bird_means.var(ddof=1))
    # Under the null of no bird effect, bird-mean residual variance would be
    # at most ~sigma_cell^2 / n_cells_per_bird; the true bird-effect variance
    # is ~sigma_bird^2, which is much larger.
    cell_noise_only = sigma_cell**2 / n_cells_per_bird
    assert observed_bird_var > 5 * cell_noise_only
    # And observed variance should be within a factor of ~3 of sigma_bird^2.
    assert observed_bird_var > 0.3 * sigma_bird**2
    assert observed_bird_var < 3.0 * sigma_bird**2


def test_unique_cell_ids():
    df = generate_synthetic_dataset(
        n_birds_per_timepoint=3, n_pns_per_bird=4, n_ins_per_bird=3, seed=7
    )
    assert df["cell_id"].is_unique


def test_linear_trajectory_endpoints():
    """Linear trajectory: with zero noise, mean log_ratio at P25 = baseline,
    and at P90 = baseline + delta."""
    df = generate_synthetic_dataset(
        n_birds_per_timepoint=200,
        n_pns_per_bird=1,
        n_ins_per_bird=1,
        trajectory_shape="linear",
        sigma_bird=0.0,
        sigma_cell=0.0,
        baseline=0.7,
        delta_pn=-0.3,
        delta_in=-0.7,
        seed=5,
    )
    pn_p25 = df.query("cell_type == 'PN' and timepoint == 25")["log_lman_hvc_ratio"]
    pn_p90 = df.query("cell_type == 'PN' and timepoint == 90")["log_lman_hvc_ratio"]
    in_p25 = df.query("cell_type == 'IN' and timepoint == 25")["log_lman_hvc_ratio"]
    in_p90 = df.query("cell_type == 'IN' and timepoint == 90")["log_lman_hvc_ratio"]
    assert np.allclose(pn_p25, 0.7)
    assert np.allclose(pn_p90, 0.7 - 0.3)
    assert np.allclose(in_p25, 0.7)
    assert np.allclose(in_p90, 0.7 - 0.7)
