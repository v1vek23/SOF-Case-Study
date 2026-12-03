"""Fit correlation PCA on a complete training matrix."""
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class CorrelationPCA:
    means: np.ndarray
    scales: np.ndarray
    loadings: np.ndarray
    eigenvalues: np.ndarray
    rank: int
    eigenvalue_threshold: float

    def raw_loadings(self, components):
        """Map PC exposures to factor units, with no return offset."""
        return self.loadings[:, :components] / self.scales[:, None]


def fit_correlation_pca(returns):
    means = returns.mean(axis=0)
    scales = returns.std(axis=0, ddof=1)
    if not np.isfinite(returns).all() or not np.isfinite(scales).all() or (scales <= 0).any():
        raise ValueError("invalid_pca_inputs")
    standardized = (returns - means) / scales
    _, singular_values, vectors = np.linalg.svd(standardized, full_matrices=False)
    tolerance = singular_values[0] * max(standardized.shape) * np.finfo(standardized.dtype).eps
    loadings = vectors.T
    # Orient each loading by its largest absolute entry for easier audit comparisons.
    pivots = np.argmax(np.abs(loadings), axis=0)
    loadings = loadings * np.sign(loadings[pivots, np.arange(loadings.shape[1])])
    return CorrelationPCA(means, scales, loadings, singular_values**2 / (len(returns) - 1),
                          int(np.count_nonzero(singular_values > tolerance)),
                          float(tolerance**2 / (len(returns) - 1)))
