"""Seeded Monte Carlo for expiry payoffs.

The legacy notebooks simulated with the *historical* drift and no
seed, so results were neither reproducible nor comparable with the
BSM theoretical edge.  Here the drift is risk-neutral
(``rate - dividend_yield``) by default -- under it, the discounted
expected payoff of a position equals its model value, which the
tests check -- and every run takes an explicit ``seed``.  Pass
``drift=`` to run a real-world scenario instead, and say so when
reporting it: probability of profit under the risk-neutral measure
is a pricing statement, not a forecast.
"""

from __future__ import annotations

import math
import random
import statistics

__all__ = ["simulate_terminal_prices", "payoff_summary"]


def simulate_terminal_prices(spot: float, t: float, rate: float, sigma: float,
                             dividend_yield: float = 0.0, drift: float | None = None,
                             n: int = 10_000, seed: int = 42,
                             antithetic: bool = True) -> list:
    """GBM terminal prices. Antithetic pairs halve the variance for free."""
    if spot <= 0 or t < 0 or sigma < 0 or n <= 0:
        raise ValueError(f"need spot>0, t>=0, sigma>=0, n>0; got {spot}, {t}, {sigma}, {n}")
    mu = (rate - dividend_yield) if drift is None else drift
    rng = random.Random(seed)
    drift_term = (mu - 0.5 * sigma ** 2) * t
    vol_term = sigma * math.sqrt(t)
    prices = []
    while len(prices) < n:
        z = rng.gauss(0.0, 1.0)
        prices.append(spot * math.exp(drift_term + vol_term * z))
        if antithetic and len(prices) < n:
            prices.append(spot * math.exp(drift_term - vol_term * z))
    return prices


def payoff_summary(position, spot: float, t: float, rate: float, sigma: float,
                   dividend_yield: float = 0.0, drift: float | None = None,
                   n: int = 10_000, seed: int = 42) -> dict:
    """Expiry P&L distribution of ``position`` under GBM.

    ``mean_pnl`` is undiscounted; ``discounted_mean_pnl`` is the
    quantity that should match the position's model edge when the
    drift is risk-neutral (within ``std_error``).
    """
    prices = simulate_terminal_prices(spot, t, rate, sigma, dividend_yield,
                                      drift, n, seed)
    pnls = sorted(position.payoff_at_expiry(p) for p in prices)
    mean = statistics.fmean(pnls)
    stdev = statistics.pstdev(pnls)
    discount = math.exp(-rate * t)
    return {
        "n": n,
        "seed": seed,
        "mean_pnl": mean,
        "discounted_mean_pnl": discount * mean,
        "std_error": discount * stdev / math.sqrt(n),
        "stdev_pnl": stdev,
        "prob_profit": sum(1 for p in pnls if p > 0) / n,
        "p05": pnls[int(0.05 * (n - 1))],
        "p50": pnls[int(0.50 * (n - 1))],
        "p95": pnls[int(0.95 * (n - 1))],
        "min_pnl": pnls[0],
        "max_pnl": pnls[-1],
    }
