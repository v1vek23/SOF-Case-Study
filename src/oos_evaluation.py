"""Evaluate frozen factor exposures and annualize block Sharpe ratios."""
import numpy as np


def annualized_sharpe(returns):
    if len(returns) < 2 or not np.isfinite(returns).all():
        raise ValueError("incomplete_oos_returns")
    volatility = returns.std(ddof=1)
    if not np.isfinite(volatility) or volatility <= 0:
        raise ValueError("invalid_oos_volatility")
    sharpe = np.sqrt(12) * returns.mean() / volatility
    if not np.isfinite(sharpe):
        raise ValueError("invalid_oos_sharpe")
    return float(sharpe)


def evaluate_returns(oos, exposures):
    held = exposures != 0
    available = np.isfinite(oos[:, held])
    complete = available.all(axis=1)
    portfolio = np.full(len(oos), np.nan)
    portfolio[complete] = oos[complete][:, held] @ exposures[held]
    return portfolio, np.flatnonzero(held), ~available


def score_policy(oos, exposures, policy):
    """Return 36 indexed values and a score, with gaps left blank unless zero-filled."""
    portfolio, held, missing = evaluate_returns(oos, exposures)
    if policy == "zero_contribution":
        affected = missing.any(axis=1)
        observed = oos[affected][:, held]
        portfolio[affected] = np.where(np.isfinite(observed), observed, 0) @ exposures[held]
    elif policy not in {"complete_block", "partial_window"}:
        raise ValueError(f"Unknown OOS policy: {policy}")
    available = int(np.isfinite(portfolio).sum())
    scored_returns = portfolio[np.isfinite(portfolio)] if policy == "partial_window" else portfolio
    try:
        sharpe = annualized_sharpe(scored_returns)
        status = "scored"
    except ValueError as exc:
        sharpe, status = None, str(exc)
    return {"returns": [float(r) if np.isfinite(r) else None for r in portfolio],
            "available_months": available, "scored_months": len(scored_returns) if sharpe is not None else 0,
            "sharpe": sharpe, "status": status}, held, missing
