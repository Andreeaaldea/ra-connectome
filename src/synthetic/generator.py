"""Synthetic connectome data generator.

Produces synthetic data matching the structure of LICONN measurements on RA
cells across developmental timepoints (P25, P50, P70, P90). Used to validate
the analysis pipeline and run power analysis for the F1 falsifier (cell-type
x timepoint interaction in log(LMAN:HVC) ratios).

Mathematical model
------------------
For cell c in bird b at timepoint t of cell type k:

    log_ratio[c, b, t, k] = beta_0 + delta[k] * f(t) + u[b] + eps[c]

where:
    - beta_0 is the baseline log-ratio at P25.
    - delta[k] is the total change from P25 to P90 for cell type k.
    - f(t) is the trajectory function (linear or sigmoidal), normalised so
      f(25) = 0 and f(90) = 1.
    - u[b] ~ N(0, sigma_bird^2) is a bird-level random intercept, shared
      across all cells in bird b.
    - eps[c] ~ N(0, sigma_cell^2) is independent cell-level noise.

Each bird is sacrificed at exactly one timepoint; bird_id is nested within
timepoint, not crossed with it.
"""

from typing import Literal

import numpy as np
import pandas as pd


def _trajectory(
    timepoints: np.ndarray,
    shape: Literal["linear", "sigmoidal"],
    midpoint: float,
    steepness: float,
) -> np.ndarray:
    """Return f(t) normalised so f(25) = 0 and f(90) = 1.

    Parameters
    ----------
    timepoints
        Array of timepoint values (in postnatal days).
    shape
        "linear" gives f(t) = (t - 25) / (90 - 25).
        "sigmoidal" gives a logistic curve with the specified midpoint and
        steepness, then linearly rescaled so f(25) = 0 and f(90) = 1.
    midpoint
        Sigmoid midpoint (postnatal day).
    steepness
        Sigmoid steepness parameter; larger = more gradual transition.
    """
    if shape == "linear":
        return (timepoints - 25.0) / (90.0 - 25.0)
    if shape == "sigmoidal":
        raw = 1.0 / (1.0 + np.exp(-(timepoints - midpoint) / steepness))
        raw_25 = 1.0 / (1.0 + np.exp(-(25.0 - midpoint) / steepness))
        raw_90 = 1.0 / (1.0 + np.exp(-(90.0 - midpoint) / steepness))
        return (raw - raw_25) / (raw_90 - raw_25)
    raise ValueError(f"Unknown trajectory_shape: {shape!r}")


def generate_synthetic_dataset(
    n_birds_per_timepoint: int,
    n_pns_per_bird: int,
    n_ins_per_bird: int,
    timepoints: list[int] = [25, 50, 70, 90],
    delta_pn: float = -0.3,
    delta_in: float = -0.7,
    baseline: float = 0.7,
    trajectory_shape: Literal["linear", "sigmoidal"] = "sigmoidal",
    sigmoid_midpoint: float = 55.0,
    sigmoid_steepness: float = 10.0,
    sigma_bird: float = 0.3,
    sigma_cell: float = 0.4,
    seed: int | None = None,
) -> pd.DataFrame:
    """Generate a synthetic LICONN-style dataset in long format.

    Parameters
    ----------
    n_birds_per_timepoint
        Number of birds sacrificed at each timepoint. Birds are nested within
        timepoint (each bird belongs to exactly one timepoint).
    n_pns_per_bird
        Number of PN (projection neuron) cells reconstructed per bird.
    n_ins_per_bird
        Number of IN (inhibitory interneuron) cells reconstructed per bird.
    timepoints
        Postnatal days at which birds are sacrificed.
    delta_pn
        Total change in log(LMAN:HVC) from P25 to P90 for PN cells.
    delta_in
        Total change in log(LMAN:HVC) from P25 to P90 for IN cells.
    baseline
        Mean log(LMAN:HVC) ratio at P25 (shared between cell types).
    trajectory_shape
        Shape of the developmental trajectory f(t). "linear" or "sigmoidal".
    sigmoid_midpoint
        Postnatal day at which the sigmoid is at half its raw range.
    sigmoid_steepness
        Sigmoid steepness; only used when trajectory_shape == "sigmoidal".
    sigma_bird
        Standard deviation of the bird-level random intercept u[b].
    sigma_cell
        Standard deviation of the cell-level noise eps[c].
    seed
        Seed for numpy.random.default_rng. If None, draws are non-reproducible.

    Returns
    -------
    pandas.DataFrame
        Long-format DataFrame with one row per cell and columns:
            bird_id (str), cell_id (str), cell_type ("PN" or "IN"),
            timepoint (int), log_lman_hvc_ratio (float).
    """
    rng = np.random.default_rng(seed)

    timepoints_arr = np.asarray(timepoints, dtype=float)
    f_values = _trajectory(
        timepoints_arr, trajectory_shape, sigmoid_midpoint, sigmoid_steepness
    )
    f_by_timepoint = dict(zip(timepoints, f_values))

    rows: list[dict] = []
    for t in timepoints:
        f_t = f_by_timepoint[t]
        for b_idx in range(n_birds_per_timepoint):
            bird_id = f"P{t}_b{b_idx + 1:02d}"
            u_b = rng.normal(0.0, sigma_bird)
            for c_idx in range(n_pns_per_bird):
                cell_id = f"{bird_id}_PN_{c_idx + 1:03d}"
                eps = rng.normal(0.0, sigma_cell)
                log_ratio = baseline + delta_pn * f_t + u_b + eps
                rows.append(
                    {
                        "bird_id": bird_id,
                        "cell_id": cell_id,
                        "cell_type": "PN",
                        "timepoint": int(t),
                        "log_lman_hvc_ratio": float(log_ratio),
                    }
                )
            for c_idx in range(n_ins_per_bird):
                cell_id = f"{bird_id}_IN_{c_idx + 1:03d}"
                eps = rng.normal(0.0, sigma_cell)
                log_ratio = baseline + delta_in * f_t + u_b + eps
                rows.append(
                    {
                        "bird_id": bird_id,
                        "cell_id": cell_id,
                        "cell_type": "IN",
                        "timepoint": int(t),
                        "log_lman_hvc_ratio": float(log_ratio),
                    }
                )

    return pd.DataFrame(
        rows,
        columns=["bird_id", "cell_id", "cell_type", "timepoint", "log_lman_hvc_ratio"],
    )


def generate_hypothesis_regime(
    n_birds_per_timepoint: int,
    n_pns_per_bird: int,
    n_ins_per_bird: int,
    timepoints: list[int] = [25, 50, 70, 90],
    baseline: float = 0.7,
    trajectory_shape: Literal["linear", "sigmoidal"] = "sigmoidal",
    sigmoid_midpoint: float = 55.0,
    sigmoid_steepness: float = 10.0,
    sigma_bird: float = 0.3,
    sigma_cell: float = 0.4,
    seed: int | None = None,
) -> pd.DataFrame:
    """Hypothesis-true regime: INs lose LMAN inputs faster than PNs.

    Sets delta_pn = -0.3, delta_in = -0.7 so log(LMAN:HVC) drops more steeply
    on INs across development (F1 should detect a cell-type x timepoint
    interaction).
    """
    return generate_synthetic_dataset(
        n_birds_per_timepoint=n_birds_per_timepoint,
        n_pns_per_bird=n_pns_per_bird,
        n_ins_per_bird=n_ins_per_bird,
        timepoints=timepoints,
        delta_pn=-0.3,
        delta_in=-0.7,
        baseline=baseline,
        trajectory_shape=trajectory_shape,
        sigmoid_midpoint=sigmoid_midpoint,
        sigmoid_steepness=sigmoid_steepness,
        sigma_bird=sigma_bird,
        sigma_cell=sigma_cell,
        seed=seed,
    )


def generate_null_regime(
    n_birds_per_timepoint: int,
    n_pns_per_bird: int,
    n_ins_per_bird: int,
    timepoints: list[int] = [25, 50, 70, 90],
    baseline: float = 0.7,
    trajectory_shape: Literal["linear", "sigmoidal"] = "sigmoidal",
    sigmoid_midpoint: float = 55.0,
    sigmoid_steepness: float = 10.0,
    sigma_bird: float = 0.3,
    sigma_cell: float = 0.4,
    seed: int | None = None,
) -> pd.DataFrame:
    """Null regime: PN and IN trajectories are identical.

    Sets delta_pn = delta_in = -0.5, so there is no cell-type x timepoint
    interaction (F1 should fail to reject the null).
    """
    return generate_synthetic_dataset(
        n_birds_per_timepoint=n_birds_per_timepoint,
        n_pns_per_bird=n_pns_per_bird,
        n_ins_per_bird=n_ins_per_bird,
        timepoints=timepoints,
        delta_pn=-0.5,
        delta_in=-0.5,
        baseline=baseline,
        trajectory_shape=trajectory_shape,
        sigmoid_midpoint=sigmoid_midpoint,
        sigmoid_steepness=sigmoid_steepness,
        sigma_bird=sigma_bird,
        sigma_cell=sigma_cell,
        seed=seed,
    )


def generate_opposite_regime(
    n_birds_per_timepoint: int,
    n_pns_per_bird: int,
    n_ins_per_bird: int,
    timepoints: list[int] = [25, 50, 70, 90],
    baseline: float = 0.7,
    trajectory_shape: Literal["linear", "sigmoidal"] = "sigmoidal",
    sigmoid_midpoint: float = 55.0,
    sigmoid_steepness: float = 10.0,
    sigma_bird: float = 0.3,
    sigma_cell: float = 0.4,
    seed: int | None = None,
) -> pd.DataFrame:
    """Opposite regime: PNs lose LMAN inputs faster than INs.

    Sets delta_pn = -0.7, delta_in = -0.3, swapping the hypothesis-regime
    slopes. Useful as a directional contrast for power analysis.
    """
    return generate_synthetic_dataset(
        n_birds_per_timepoint=n_birds_per_timepoint,
        n_pns_per_bird=n_pns_per_bird,
        n_ins_per_bird=n_ins_per_bird,
        timepoints=timepoints,
        delta_pn=-0.7,
        delta_in=-0.3,
        baseline=baseline,
        trajectory_shape=trajectory_shape,
        sigmoid_midpoint=sigmoid_midpoint,
        sigmoid_steepness=sigmoid_steepness,
        sigma_bird=sigma_bird,
        sigma_cell=sigma_cell,
        seed=seed,
    )
