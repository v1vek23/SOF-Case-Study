"""Unconstrained tangency portfolio in the retained PC basis."""
import numpy as np


def tangency_weights(pc_means, pc_variances):
    if (not np.isfinite(pc_means).all() or not np.isfinite(pc_variances).all()
            or (pc_variances <= 0).any()):
        raise ValueError("invalid_pc_moments")
    if not np.any(pc_means):
        raise ValueError("zero_projected_mean")
    direction = pc_means / pc_variances
    volatility = np.linalg.norm(direction * np.sqrt(pc_variances))
    if not np.isfinite(volatility) or volatility <= 0:
        raise ValueError("invalid_tangency_volatility")
    return direction / volatility


def full_covariance_weights(pc_returns):
    """Tangency in a basis whose projected returns may be correlated."""
    centered = pc_returns - pc_returns.mean(axis=0)
    _, singular_values, vectors = np.linalg.svd(centered, full_matrices=False)
    tolerance = singular_values[0] * max(centered.shape) * np.finfo(centered.dtype).eps
    if np.any(singular_values <= tolerance):
        raise ValueError("singular_projected_covariance")
    variances = singular_values**2 / (len(centered) - 1)
    return vectors.T @ tangency_weights(vectors @ pc_returns.mean(axis=0), variances)
