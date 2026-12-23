"""Contracts, legs and positions, with consistent scaling.

Scaling convention: ``quantity`` counts contracts and
``Contract.multiplier`` is shares per contract (100 for standard US
equity options).  Premium, theoretical value, edge, payoff and
Greeks are all scaled by ``quantity * multiplier`` -- the legacy
notebooks stored ``multiple = 100`` but never applied it, so their
totals were per share while reading as per contract.  Delta is
therefore in share equivalents, gamma per $1 spot move, vega per
vol point, theta per calendar day, rho per 1pp of rate.

Sign convention: ``premium_cashflow`` is cash received at entry
(positive for a short leg, negative for a long leg), and
``edge = theoretical_value + premium_cashflow`` is positive when
the position is bought cheap / sold rich versus the model.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date

from .bsm import bsm

__all__ = ["Contract", "Leg", "Position"]


@dataclass(frozen=True)
class Contract:
    expiry: date
    strike: float
    option_type: str  # "call" or "put"
    quoted_price: float  # per share, mid
    multiplier: float = 100.0
    bid: float | None = None  # per share; executable prices if known
    ask: float | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "option_type", self.option_type.lower())
        if self.option_type not in ("call", "put"):
            raise ValueError(
                f"option_type must be 'call' or 'put', got {self.option_type!r}")
        if self.strike <= 0:
            raise ValueError(f"strike must be positive, got {self.strike}")
        if self.quoted_price < 0:
            raise ValueError(f"quoted_price must be >= 0, got {self.quoted_price}")
        if self.multiplier <= 0:
            raise ValueError(f"multiplier must be positive, got {self.multiplier}")
        if (self.bid is None) != (self.ask is None):
            raise ValueError("bid and ask must be given together")
        if self.bid is not None and not 0 <= self.bid <= self.ask:
            raise ValueError(f"need 0 <= bid <= ask, got {self.bid} / {self.ask}")

    def intrinsic(self, spot: float) -> float:
        """Expiry payoff per share at underlying price ``spot``."""
        if self.option_type == "call":
            return max(spot - self.strike, 0.0)
        return max(self.strike - spot, 0.0)

    def __str__(self) -> str:
        return (f"{self.expiry.isoformat()} {self.strike:g} "
                f"{self.option_type} @{self.quoted_price:g}")


@dataclass(frozen=True)
class Leg:
    side: str  # "long" or "short"
    contract: Contract
    quantity: float = 1.0  # contracts

    def __post_init__(self) -> None:
        object.__setattr__(self, "side", self.side.lower())
        if self.side not in ("long", "short"):
            raise ValueError(f"side must be 'long' or 'short', got {self.side!r}")
        if self.quantity <= 0:
            raise ValueError(f"quantity must be positive, got {self.quantity}")

    @property
    def sign(self) -> float:
        return 1.0 if self.side == "long" else -1.0

    @property
    def scale(self) -> float:
        """Signed shares: sign * contracts * multiplier."""
        return self.sign * self.quantity * self.contract.multiplier

    @property
    def premium_cashflow(self) -> float:
        """Cash received at entry at mid (negative = paid)."""
        return -self.scale * self.contract.quoted_price

    @property
    def executable_premium_cashflow(self) -> float:
        """Cash received crossing the bid-ask spread: a long leg pays
        the ask, a short leg receives the bid.  Falls back to mid when
        no bid/ask is quoted on the contract."""
        c = self.contract
        if c.bid is None:
            return self.premium_cashflow
        price = c.ask if self.side == "long" else c.bid
        return -self.scale * price

    @property
    def spread_cost(self) -> float:
        """Mid premium minus executable premium (>= 0): what crossing
        the spread costs this leg at entry."""
        return self.premium_cashflow - self.executable_premium_cashflow

    def years_to_expiry(self, as_of: date) -> float:
        days = (self.contract.expiry - as_of).days
        if days < 0:
            raise ValueError(
                f"contract expired {self.contract.expiry} before {as_of}")
        return days / 365.0

    def _model(self, spot, rate, sigma, dividend_yield, as_of):
        return bsm(self.contract.option_type, spot, self.contract.strike,
                   self.years_to_expiry(as_of), rate, sigma, dividend_yield)

    def theoretical_value(self, spot, rate, sigma,
                          dividend_yield=0.0, as_of=None) -> float:
        as_of = as_of or date.today()
        if as_of >= self.contract.expiry:
            # Expired/settled leg (e.g. the near leg of a calendar spread
            # valued at its expiry): worth its intrinsic value.
            return self.scale * self.contract.intrinsic(spot)
        return self.scale * self._model(spot, rate, sigma, dividend_yield, as_of).price

    def edge(self, spot, rate, sigma, dividend_yield=0.0, as_of=None) -> float:
        return (self.theoretical_value(spot, rate, sigma, dividend_yield, as_of)
                + self.premium_cashflow)

    def greeks(self, spot, rate, sigma, dividend_yield=0.0, as_of=None) -> dict:
        as_of = as_of or date.today()
        if as_of > self.contract.expiry:  # settled and gone
            return {name: 0.0 for name in ("delta", "gamma", "vega", "theta", "rho")}
        m = self._model(spot, rate, sigma, dividend_yield, as_of)
        return {name: self.scale * getattr(m, name)
                for name in ("delta", "gamma", "vega", "theta", "rho")}

    def payoff_at_expiry(self, spot_at_expiry: float) -> float:
        """P&L at expiry including the entry premium."""
        return self.scale * self.contract.intrinsic(spot_at_expiry) \
            + self.premium_cashflow

    def __str__(self) -> str:
        return f"{self.side} {self.quantity:g} x {self.contract}"


@dataclass
class Position:
    legs: list = field(default_factory=list)

    def add_leg(self, leg: Leg) -> "Position":
        self.legs.append(leg)
        return self

    @property
    def premium_cashflow(self) -> float:
        return sum(leg.premium_cashflow for leg in self.legs)

    @property
    def executable_premium_cashflow(self) -> float:
        return sum(leg.executable_premium_cashflow for leg in self.legs)

    @property
    def spread_cost(self) -> float:
        return sum(leg.spread_cost for leg in self.legs)

    def executable_edge(self, spot, rate, sigma,
                        dividend_yield=0.0, as_of=None) -> float:
        """Model edge after crossing bid-ask at entry.  A structure can
        show positive mid edge and negative executable edge; only the
        latter is tradable."""
        return self.theoretical_value(spot, rate, sigma, dividend_yield, as_of) \
            + self.executable_premium_cashflow

    def theoretical_value(self, spot, rate, sigma,
                          dividend_yield=0.0, as_of=None) -> float:
        return sum(leg.theoretical_value(spot, rate, sigma, dividend_yield, as_of)
                   for leg in self.legs)

    def edge(self, spot, rate, sigma, dividend_yield=0.0, as_of=None) -> float:
        return self.theoretical_value(spot, rate, sigma, dividend_yield, as_of) \
            + self.premium_cashflow

    def greeks(self, spot, rate, sigma, dividend_yield=0.0, as_of=None) -> dict:
        total = {name: 0.0 for name in ("delta", "gamma", "vega", "theta", "rho")}
        for leg in self.legs:
            for name, value in leg.greeks(spot, rate, sigma,
                                          dividend_yield, as_of).items():
                total[name] += value
        return total

    def summary(self, spot, rate, sigma, dividend_yield=0.0, as_of=None) -> dict:
        result = {"theoretical_value": self.theoretical_value(
                      spot, rate, sigma, dividend_yield, as_of),
                  "premium_cashflow": self.premium_cashflow,
                  "edge": self.edge(spot, rate, sigma, dividend_yield, as_of)}
        result.update(self.greeks(spot, rate, sigma, dividend_yield, as_of))
        return result

    def payoff_at_expiry(self, spot_at_expiry: float) -> float:
        return sum(leg.payoff_at_expiry(spot_at_expiry) for leg in self.legs)

    def payoff_curve(self, spots) -> list:
        return [(s, self.payoff_at_expiry(s)) for s in spots]

    def _asymptotic_slope(self) -> float:
        """d(payoff)/d(spot) as spot -> infinity (calls only)."""
        return sum(leg.scale for leg in self.legs
                   if leg.contract.option_type == "call")

    def max_profit_loss(self):
        """Exact (max_profit, max_loss) of the expiry payoff.

        The payoff is piecewise linear with kinks only at strikes, so
        extrema occur at spot = 0, at a strike, or at infinity
        (signalled by the asymptotic slope).  ``max_loss`` is <= 0.
        """
        points = [0.0] + sorted({leg.contract.strike for leg in self.legs})
        values = [self.payoff_at_expiry(p) for p in points]
        slope = self._asymptotic_slope()
        max_profit = math.inf if slope > 0 else max(values)
        max_loss = -math.inf if slope < 0 else min(values)
        return max_profit, max_loss

    def breakevens(self, lo: float = 0.0, hi: float | None = None) -> list:
        """Spot prices at expiry where P&L crosses zero (bisection)."""
        if hi is None:
            strikes = [leg.contract.strike for leg in self.legs] or [100.0]
            hi = max(strikes) * 3.0
        # Sample at every kink plus a grid, so no crossing is missed
        # between strikes (payoff is linear there, one crossing max).
        grid = sorted({lo, hi}
                      | {leg.contract.strike for leg in self.legs
                         if lo < leg.contract.strike < hi}
                      | {lo + (hi - lo) * i / 200 for i in range(201)})
        roots = []
        for a, b in zip(grid, grid[1:]):
            fa, fb = self.payoff_at_expiry(a), self.payoff_at_expiry(b)
            if fa == 0.0:
                roots.append(a)
            elif fa * fb < 0:
                for _ in range(80):
                    mid = 0.5 * (a + b)
                    if self.payoff_at_expiry(a) * self.payoff_at_expiry(mid) <= 0:
                        b = mid
                    else:
                        a = mid
                roots.append(round(0.5 * (a + b), 10))
        return roots
