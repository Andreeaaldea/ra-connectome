"""Monte Carlo power analysis for the F1 falsifier.

The F1 falsifier asks whether log(LMAN:HVC) ratio trajectories differ between
cell types over development, i.e. whether there is a timepoint x cell_type
interaction. This module fits a linear mixed-effects model

    log_lman_hvc_ratio ~ timepoint * cell_type + (1 | bird_id)

to synthetic data (see :mod:`synthetic.generator`), tests the interaction, and
estimates statistical power by Monte Carlo simulation over a grid of sample
sizes and between-bird variances.

Two timepoint encodings are supported:

- ``"continuous"``: timepoint enters as a numeric covariate, so the
  interaction is a single slope-difference term tested with a Wald test.
- ``"categorical"``: timepoint enters as a categorical factor with P25 as the
  reference level, so the interaction is an omnibus set of terms tested with a
  likelihood ratio test against a nested main-effects-only model.
"""

import warnings
from typing import Literal

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from joblib import Parallel, delayed
from scipy import stats

from synthetic.generator import generate_synthetic_dataset

ALPHA = 0.05

# P25 is the developmental baseline; use it as the categorical reference level
# so each interaction term is "change relative to P25" for that cell type.
_REFERENCE_TIMEPOINT = 25


def fit_lme_and_test_interaction(
    df: pd.DataFrame,
    timepoint_encoding: Literal["continuous", "categorical"],
) -> dict:
    """Fit the LME and test the timepoint x cell_type interaction.

    Parameters
    ----------
    df
        Long-format dataframe as produced by
        :func:`synthetic.generator.generate_synthetic_dataset`, with columns
        ``log_lman_hvc_ratio``, ``timepoint``, ``cell_type``, ``bird_id``.
    timepoint_encoding
        ``"continuous"`` tests the single interaction coefficient with a Wald
        test. ``"categorical"`` runs a likelihood ratio test comparing the
        full model (with interaction) to a nested model (main effects only).

    Returns
    -------
    dict
        ``{'p_value': float, 'converged': bool}``. ``p_value`` is NaN when the
        fit fails to converge or raises.
    """
    if timepoint_encoding == "continuous":
        return _fit_continuous(df)
    if timepoint_encoding == "categorical":
        return _fit_categorical(df)
    raise ValueError(f"Unknown timepoint_encoding: {timepoint_encoding!r}")


def _fit_continuous(df: pd.DataFrame) -> dict:
    """Wald test on the single timepoint:cell_type interaction coefficient."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            # reml=False (ML) for consistency with the LRT path; the Wald test
            # itself is valid under either, but ML keeps the two encodings
            # comparable. Use the default optimiser sequence: forcing "lbfgs"
            # produces singular-Hessian failures on these designs.
            result = smf.mixedlm(
                "log_lman_hvc_ratio ~ timepoint * cell_type",
                df,
                groups=df["bird_id"],
            ).fit(reml=False)
    except Exception:
        return {"p_value": float("nan"), "converged": False}

    interaction_terms = [
        name
        for name in result.pvalues.index
        if ":" in name and "timepoint" in name and "cell_type" in name
    ]
    if not interaction_terms:
        return {"p_value": float("nan"), "converged": False}

    p_value = float(result.pvalues[interaction_terms[0]])
    converged = bool(result.converged and np.isfinite(p_value))
    return {"p_value": p_value, "converged": converged}


def _fit_categorical(df: pd.DataFrame) -> dict:
    """Likelihood ratio test: full (interaction) vs nested (main effects)."""
    ref = _REFERENCE_TIMEPOINT
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            full = smf.mixedlm(
                f"log_lman_hvc_ratio ~ C(timepoint, Treatment({ref})) * cell_type",
                df,
                groups=df["bird_id"],
            ).fit(reml=False)
            null = smf.mixedlm(
                f"log_lman_hvc_ratio ~ C(timepoint, Treatment({ref})) + cell_type",
                df,
                groups=df["bird_id"],
            ).fit(reml=False)
    except Exception:
        return {"p_value": float("nan"), "converged": False}

    # Degrees of freedom for the LRT = number of interaction terms dropped =
    # difference in fixed-effect parameter counts.
    df_diff = int(len(full.fe_params) - len(null.fe_params))
    if df_diff <= 0:
        return {"p_value": float("nan"), "converged": False}

    # Clamp tiny negative stats arising from numerical noise in the optimiser.
    lr_stat = max(0.0, 2.0 * (full.llf - null.llf))
    p_value = float(stats.chi2.sf(lr_stat, df_diff))
    converged = bool(full.converged and null.converged and np.isfinite(p_value))
    return {"p_value": p_value, "converged": converged}


def _simulate_once(
    sim_index: int,
    n_birds_per_timepoint: int,
    n_pns_per_bird: int,
    n_ins_per_bird: int,
    sigma_bird: float,
    sigma_cell: float,
    delta_pn: float,
    delta_in: float,
    timepoint_encoding: str,
    seed_base: int,
) -> dict:
    """Generate one dataset and fit/test it. Seed = seed_base + sim_index."""
    df = generate_synthetic_dataset(
        n_birds_per_timepoint=n_birds_per_timepoint,
        n_pns_per_bird=n_pns_per_bird,
        n_ins_per_bird=n_ins_per_bird,
        delta_pn=delta_pn,
        delta_in=delta_in,
        sigma_bird=sigma_bird,
        sigma_cell=sigma_cell,
        seed=seed_base + sim_index,
    )
    return fit_lme_and_test_interaction(df, timepoint_encoding)


def run_power_simulation(
    n_birds_per_timepoint: int,
    n_pns_per_bird: int,
    n_ins_per_bird: int,
    sigma_bird: float,
    sigma_cell: float,
    delta_pn: float,
    delta_in: float,
    timepoint_encoding: Literal["continuous", "categorical"],
    n_simulations: int = 500,
    seed_base: int = 0,
) -> dict:
    """Estimate power by simulating ``n_simulations`` datasets and tests.

    Each simulation generates a dataset with the given parameters (seeded by
    ``seed_base + index`` for reproducibility), fits the LME, and records
    whether the interaction is significant at ``ALPHA``. Convergence failures
    are counted separately and excluded from the power calculation.

    Returns
    -------
    dict
        ``{'power': float, 'n_converged': int, 'n_significant': int,
        'p_values': list[float]}``. ``power`` is NaN if no simulation
        converged. ``p_values`` holds the p-values from converged fits.
    """
    results = Parallel(n_jobs=-1)(
        delayed(_simulate_once)(
            i,
            n_birds_per_timepoint,
            n_pns_per_bird,
            n_ins_per_bird,
            sigma_bird,
            sigma_cell,
            delta_pn,
            delta_in,
            timepoint_encoding,
            seed_base,
        )
        for i in range(n_simulations)
    )

    converged = [r for r in results if r["converged"]]
    p_values = [r["p_value"] for r in converged]
    n_converged = len(converged)
    n_significant = sum(1 for p in p_values if p < ALPHA)
    power = n_significant / n_converged if n_converged > 0 else float("nan")

    return {
        "power": power,
        "n_converged": n_converged,
        "n_significant": n_significant,
        "p_values": p_values,
    }


def power_grid_sweep(
    n_birds_grid: list[int],
    sigma_bird_grid: list[float],
    regimes: dict[str, tuple[float, float]],
    encodings: list[str],
    n_pns_per_bird: int = 20,
    n_ins_per_bird: int = 15,
    sigma_cell: float = 0.4,
    n_simulations: int = 500,
) -> pd.DataFrame:
    """Sweep power over a grid of sample sizes, variances, regimes, encodings.

    Parameters
    ----------
    n_birds_grid
        Values of ``n_birds_per_timepoint`` to sweep.
    sigma_bird_grid
        Values of the between-bird SD to sweep.
    regimes
        Mapping ``name -> (delta_pn, delta_in)``.
    encodings
        Subset of ``["continuous", "categorical"]``.
    n_pns_per_bird, n_ins_per_bird, sigma_cell
        Held fixed across the sweep.
    n_simulations
        Simulations per grid cell.

    Returns
    -------
    pandas.DataFrame
        Long format with columns: ``regime``, ``encoding``, ``n_birds``,
        ``sigma_bird``, ``power``, ``n_converged``.
    """
    rows: list[dict] = []
    # Vary seed_base per grid cell so cells do not reuse identical datasets.
    seed_base = 0
    for regime_name, (delta_pn, delta_in) in regimes.items():
        for encoding in encodings:
            for n_birds in n_birds_grid:
                for sigma_bird in sigma_bird_grid:
                    result = run_power_simulation(
                        n_birds_per_timepoint=n_birds,
                        n_pns_per_bird=n_pns_per_bird,
                        n_ins_per_bird=n_ins_per_bird,
                        sigma_bird=sigma_bird,
                        sigma_cell=sigma_cell,
                        delta_pn=delta_pn,
                        delta_in=delta_in,
                        timepoint_encoding=encoding,
                        n_simulations=n_simulations,
                        seed_base=seed_base,
                    )
                    seed_base += n_simulations
                    rows.append(
                        {
                            "regime": regime_name,
                            "encoding": encoding,
                            "n_birds": n_birds,
                            "sigma_bird": sigma_bird,
                            "power": result["power"],
                            "n_converged": result["n_converged"],
                        }
                    )

    return pd.DataFrame(
        rows,
        columns=[
            "regime",
            "encoding",
            "n_birds",
            "sigma_bird",
            "power",
            "n_converged",
        ],
    )
