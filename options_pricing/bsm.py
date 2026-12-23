"""Black-Scholes-Merton pricing, Greeks and implied volatility.

Conventions (explicit, because the legacy notebooks left them implicit):

* ``t`` is time to expiry in years, ``rate`` / ``dividend_yield`` /
  ``sigma`` are annualised decimals (0.05 = 5%).
* Prices and delta/gamma are per share.
* ``vega`` is per 1 volatility point (sigma +0.01).
* ``rho`` is per 1 percentage point of rate (rate +0.01).
* ``theta`` is per calendar day (annual theta / 365).  The legacy
  notebooks used ``0.01 * annual_theta``, which is neither per day
  nor per year; that scaling is intentionally not reproduced.

Only the standard library is used, so the package imports anywhere
the notebooks run, with no scipy dependency.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

__all__ = ["BSMResult", "bsm", "implied_volatility", "norm_cdf", "norm_pdf"]


def norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def norm_pdf(x: float) -> float:
    return math.exp(-0.5 * x * x) / math.sqrt(2.0 * math.pi)


@dataclass(frozen=True)
class BSMResult:
    """Price and Greeks for one European option, per share."""

    option_type: str  # "call" or "put"
    price: float
    delta: float
    gamma: float
    vega: float  # per 1 vol point
    theta: float  # per calendar day
    rho: float  # per 1pp of rate
    d1: float
    d2: float


def _validate(spot: float, strike: float, t: float, sigma: float) -> None:
    if spot <= 0:
        raise ValueError(f"spot must be positive, got {spot}")
    if strike <= 0:
        raise ValueError(f"strike must be positive, got {strike}")
    if t < 0:
        raise ValueError(f"t (years to expiry) must be >= 0, got {t}")
    if sigma < 0:
        raise ValueError(f"sigma must be >= 0, got {sigma}")


def bsm(
    option_type: str,
    spot: float,
    strike: float,
    t: float,
    rate: float,
    sigma: float,
    dividend_yield: float = 0.0,
) -> BSMResult:
    """Black-Scholes-Merton price and Greeks for a European option.

    ``dividend_yield`` is the continuous yield ``q`` (the "Merton"
    extension the legacy notebooks named but did not implement).
    At expiry (``t == 0``) or with ``sigma == 0`` the discounted
    intrinsic value is returned instead of dividing by zero.
    """
    option_type = option_type.lower()
    if option_type not in ("call", "put"):
        raise ValueError(f"option_type must be 'call' or 'put', got {option_type!r}")
    _validate(spot, strike, t, sigma)

    disc_spot = spot * math.exp(-dividend_yield * t)
    disc_strike = strike * math.exp(-rate * t)

    if t == 0 or sigma == 0:
        forward_moneyness = disc_spot - disc_strike
        if option_type == "call":
            price = max(forward_moneyness, 0.0)
            delta = math.exp(-dividend_yield * t) if forward_moneyness > 0 else 0.0
        else:
            price = max(-forward_moneyness, 0.0)
            delta = -math.exp(-dividend_yield * t) if forward_moneyness < 0 else 0.0
        return BSMResult(option_type, price, delta, 0.0, 0.0, 0.0, 0.0,
                         math.inf if forward_moneyness > 0 else -math.inf,
                         math.inf if forward_moneyness > 0 else -math.inf)

    sqrt_t = math.sqrt(t)
    # NOTE: the denominator is (sigma * sqrt(t)).  The legacy notebooks
    # wrote ``(a + b) / sigma * sqrt(t)``, which Python evaluates as
    # ``((a + b) / sigma) * sqrt(t)`` -- wrong for every t != 1.
    d1 = (math.log(spot / strike)
          + (rate - dividend_yield + 0.5 * sigma ** 2) * t) / (sigma * sqrt_t)
    d2 = d1 - sigma * sqrt_t

    pdf_d1 = norm_pdf(d1)
    gamma = math.exp(-dividend_yield * t) * pdf_d1 / (spot * sigma * sqrt_t)
    vega = 0.01 * spot * math.exp(-dividend_yield * t) * pdf_d1 * sqrt_t
    theta_common = (-spot * math.exp(-dividend_yield * t) * pdf_d1 * sigma
                    / (2.0 * sqrt_t))

    if option_type == "call":
        price = disc_spot * norm_cdf(d1) - disc_strike * norm_cdf(d2)
        delta = math.exp(-dividend_yield * t) * norm_cdf(d1)
        theta_annual = (theta_common
                        - rate * disc_strike * norm_cdf(d2)
                        + dividend_yield * disc_spot * norm_cdf(d1))
        rho = 0.01 * strike * t * math.exp(-rate * t) * norm_cdf(d2)
    else:
        price = disc_strike * norm_cdf(-d2) - disc_spot * norm_cdf(-d1)
        delta = -math.exp(-dividend_yield * t) * norm_cdf(-d1)
        theta_annual = (theta_common
                        + rate * disc_strike * norm_cdf(-d2)
                        - dividend_yield * disc_spot * norm_cdf(-d1))
        rho = -0.01 * strike * t * math.exp(-rate * t) * norm_cdf(-d2)

    return BSMResult(option_type, price, delta, gamma, vega,
                     theta_annual / 365.0, rho, d1, d2)


def implied_volatility(
    option_type: str,
    market_price: float,
    spot: float,
    strike: float,
    t: float,
    rate: float,
    dividend_yield: float = 0.0,
    tol: float = 1e-10,
) -> float:
    """Implied volatility by bisection (price is monotone in sigma).

    Raises ``ValueError`` if the market price is outside the
    no-arbitrage bounds, instead of returning a spurious number.
    """
    option_type = option_type.lower()
    if option_type not in ("call", "put"):
        raise ValueError(f"option_type must be 'call' or 'put', got {option_type!r}")
    _validate(spot, strike, t, 0.0)
    if t == 0:
        raise ValueError("implied volatility is undefined at expiry (t == 0)")

    disc_spot = spot * math.exp(-dividend_yield * t)
    disc_strike = strike * math.exp(-rate * t)
    if option_type == "call":
        lower, upper = max(disc_spot - disc_strike, 0.0), disc_spot
    else:
        lower, upper = max(disc_strike - disc_spot, 0.0), disc_strike
    if not lower - 1e-12 <= market_price <= upper + 1e-12:
        raise ValueError(
            f"market price {market_price} outside no-arbitrage bounds "
            f"[{lower:.6f}, {upper:.6f}] for this {option_type}")

    lo, hi = 1e-9, 5.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        price = bsm(option_type, spot, strike, t, rate, mid, dividend_yield).price
        if abs(price - market_price) < tol:
            return mid
        if price < market_price:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)
