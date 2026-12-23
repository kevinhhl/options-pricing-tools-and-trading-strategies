"""Parametric implied-volatility surface: skew, curvature, term structure.

The legacy volatility-surface notebook plotted vendor IVs; notebooks
02-03 then priced everything at one flat vol.  This module is the
missing middle step: a stated, testable surface

    sigma(K, T) = atm(T) + skew * m + curvature * m^2,
    m = ln(K / F),  F = spot * exp((rate - dividend_yield) * T)

with ``atm(T)`` linearly interpolated between tenor points (flat
outside).  Equity-index style put skew is ``skew < 0`` (OTM puts,
m < 0, carry higher IV).  It is a quoting convention, not a dynamics
model: ``surface_delta`` uses sticky-strike (sigma re-read at the
same strike after a spot bump, so moneyness — and therefore sigma —
moves), which is the convention that makes skew show up in deltas.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .bsm import bsm

__all__ = ["VolSurface"]


@dataclass(frozen=True)
class VolSurface:
    atm_vols: tuple  # ((t_years, atm_vol), ...), sorted by t
    skew: float = 0.0
    curvature: float = 0.0

    def __post_init__(self) -> None:
        if not self.atm_vols:
            raise ValueError("atm_vols needs at least one (t, vol) point")
        ts = [t for t, _ in self.atm_vols]
        if ts != sorted(ts) or any(t < 0 for t in ts):
            raise ValueError(f"atm_vols tenors must be sorted and >= 0, got {ts}")
        if any(v <= 0 for _, v in self.atm_vols):
            raise ValueError(f"atm vols must be positive, got {self.atm_vols}")

    def atm_vol(self, t: float) -> float:
        pts = self.atm_vols
        if t <= pts[0][0]:
            return pts[0][1]
        if t >= pts[-1][0]:
            return pts[-1][1]
        for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
            if t0 <= t <= t1:
                return v0 + (v1 - v0) * (t - t0) / (t1 - t0)
        raise AssertionError("unreachable")

    def vol(self, spot: float, strike: float, t: float,
            rate: float, dividend_yield: float = 0.0) -> float:
        if spot <= 0 or strike <= 0 or t < 0:
            raise ValueError(f"need spot>0, strike>0, t>=0; got {spot}, {strike}, {t}")
        forward = spot * math.exp((rate - dividend_yield) * t)
        m = math.log(strike / forward)
        sigma = self.atm_vol(t) + self.skew * m + self.curvature * m * m
        if sigma <= 0:
            raise ValueError(
                f"surface vol went non-positive ({sigma:.4f}) at strike {strike}, t {t}")
        return sigma

    def price(self, option_type: str, spot: float, strike: float, t: float,
              rate: float, dividend_yield: float = 0.0) -> float:
        sigma = self.vol(spot, strike, t, rate, dividend_yield)
        return bsm(option_type, spot, strike, t, rate, sigma, dividend_yield).price

    def delta(self, option_type: str, spot: float, strike: float, t: float,
              rate: float, dividend_yield: float = 0.0, bump: float = 0.01) -> float:
        """Sticky-strike delta: central spot bump, sigma re-read each time."""
        up = self.price(option_type, spot + bump, strike, t, rate, dividend_yield)
        down = self.price(option_type, spot - bump, strike, t, rate, dividend_yield)
        return (up - down) / (2 * bump)

    def arbitrage_violations(self, spot: float, strikes, t: float,
                             rate: float, dividend_yield: float = 0.0) -> list:
        """Numerical butterfly-arbitrage check on call prices.

        Call prices must be decreasing and convex in strike.  Returns a
        list of (strike, kind) violations; empty means the surface is
        arbitrage-free on this strike grid (a necessary, not sufficient,
        condition — it says nothing about calendar arbitrage).
        """
        strikes = sorted(strikes)
        prices = [self.price("call", spot, k, t, rate, dividend_yield)
                  for k in strikes]
        violations = []
        for i in range(len(strikes) - 1):
            if prices[i + 1] > prices[i] + 1e-10:
                violations.append((strikes[i + 1], "call price increases with strike"))
        for i in range(1, len(strikes) - 1):
            k0, k1, k2 = strikes[i - 1], strikes[i], strikes[i + 1]
            # Convexity: price at k1 below the chord between neighbours.
            chord = prices[i - 1] + (prices[i + 1] - prices[i - 1]) \
                * (k1 - k0) / (k2 - k0)
            if prices[i] > chord + 1e-10:
                violations.append((k1, "call price not convex in strike"))
        return violations
