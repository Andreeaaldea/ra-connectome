"""Smoke test: confirms the testing infrastructure works."""


def test_arithmetic_works():
    """Sanity check that Python and pytest are functional."""
    assert 1 + 1 == 2


def test_import_numpy():
    """Confirms numpy installed and importable."""
    import numpy as np

    assert np.array([1, 2, 3]).sum() == 6