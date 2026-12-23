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

__all__ = ["simulate_terminal_prices", "payoff_summary",
           "simulate_paths", "delta_hedged_pnl"]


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


def simulate_paths(spot: float, t: float, rate: float, sigma: float,
                   dividend_yield: float = 0.0, drift: float | None = None,
                   steps: int = 85, n: int = 2_000, seed: int = 42) -> list:
    """GBM price paths: list of ``n`` lists of ``steps + 1`` prices."""
    if spot <= 0 or t < 0 or sigma < 0 or steps <= 0 or n <= 0:
        raise ValueError(
            f"need spot>0, t>=0, sigma>=0, steps>0, n>0; got {spot}, {t}, {sigma}, {steps}, {n}")
    mu = (rate - dividend_yield) if drift is None else drift
    dt = t / steps
    drift_term = (mu - 0.5 * sigma ** 2) * dt
    vol_term = sigma * math.sqrt(dt)
    rng = random.Random(seed)
    paths = []
    for _ in range(n):
        path = [spot]
        for _ in range(steps):
            path.append(path[-1] * math.exp(drift_term + vol_term * rng.gauss(0.0, 1.0)))
        paths.append(path)
    return paths


def delta_hedged_pnl(position, spot: float, t: float, rate: float,
                     implied_sigma: float, realised_sigma: float,
                     dividend_yield: float = 0.0, steps: int = 85,
                     n: int = 2_000, seed: int = 42,
                     hedge_cost_per_share: float = 0.0) -> dict:
    """P&L of ``position`` delta-hedged in the underlying to expiry.

    All legs must share one expiry ``t`` years away.  The hedge holds
    ``-delta`` shares, rebalanced each step at the simulated price;
    hedge cash earns no interest (stated simplification — at these
    tenors/rates it is second-order next to gamma P&L).  Greeks are
    computed at ``implied_sigma`` while paths realise
    ``realised_sigma``: the gap between them is the gamma/theta
    trade the legacy sensitivity notebooks pointed at.  Returns the
    hedged and unhedged P&L distributions for comparison.
    """
    from datetime import date, timedelta
    as_of = date(2000, 1, 1)
    expiry = as_of + timedelta(days=round(t * 365))
    if any(leg.contract.expiry != expiry for leg in position.legs):
        # Rebase legs onto the synthetic expiry so years_to_expiry works.
        from dataclasses import replace
        from .positions import Position
        position = Position([replace(leg, contract=replace(
            leg.contract, expiry=expiry)) for leg in position.legs])

    paths = simulate_paths(spot, t, rate, realised_sigma, dividend_yield,
                           steps=steps, n=n, seed=seed)
    dt_days = t * 365 / steps
    hedged, unhedged = [], []
    for path in paths:
        hedge_shares = 0.0
        hedge_cash = 0.0
        for i in range(steps):
            day = as_of + timedelta(days=round(i * dt_days))
            delta = position.greeks(path[i], rate, implied_sigma,
                                    dividend_yield, as_of=day)["delta"]
            target = -delta
            trade = target - hedge_shares
            hedge_cash -= trade * path[i] + abs(trade) * hedge_cost_per_share
            hedge_shares = target
        final = path[-1]
        # Liquidate the hedge at expiry; options settle at intrinsic.
        hedge_cash += hedge_shares * final \
            - abs(hedge_shares) * hedge_cost_per_share
        option_pnl = position.payoff_at_expiry(final)
        hedged.append(option_pnl + hedge_cash)
        unhedged.append(option_pnl)

    def stats(values):
        values = sorted(values)
        return {"mean": statistics.fmean(values),
                "stdev": statistics.pstdev(values),
                "p05": values[int(0.05 * (len(values) - 1))],
                "p95": values[int(0.95 * (len(values) - 1))],
                "prob_profit": sum(1 for v in values if v > 0) / len(values)}

    return {"n": n, "steps": steps, "seed": seed,
            "implied_sigma": implied_sigma, "realised_sigma": realised_sigma,
            "hedged": stats(hedged), "unhedged": stats(unhedged)}
