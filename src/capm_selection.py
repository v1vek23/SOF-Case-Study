"""Training-only factor eligibility and signed CAPM intercept screen."""
import numpy as np


def eligibility(returns):
    complete = np.isfinite(returns).all(axis=0)
    varying = np.zeros(returns.shape[1], dtype=bool)
    observed = returns[:, complete]
    varying[complete] = (np.ptp(observed, axis=0) > 0) & (np.var(observed, axis=0, ddof=1) > 0)
    return complete, varying


def alpha_t_statistics(returns, market):
    """Vectorized OLS with intercept and homoskedastic residual variance."""
    if not np.isfinite(returns).all() or not np.isfinite(market).all() or len(market) <= 2:
        raise ValueError("invalid_capm_inputs")
    centered_market = market - market.mean()
    market_ss = centered_market @ centered_market
    if market_ss <= 0:
        raise ValueError("zero_market_variance")
    means = returns.mean(axis=0)
    beta = centered_market @ (returns - means) / market_ss
    alpha = means - market.mean() * beta
    residuals = returns - means - centered_market[:, None] * beta
    residual_variance = np.sum(residuals**2, axis=0) / (len(market) - 2)
    se = np.sqrt(residual_variance * (1 / len(market) + market.mean()**2 / market_ss))
    t = np.full_like(alpha, np.nan)
    np.divide(alpha, se, out=t, where=se > 0)
    return t


def passing_alphas(t_statistics):
    return np.isfinite(t_statistics) & (t_statistics >= 3.0)
