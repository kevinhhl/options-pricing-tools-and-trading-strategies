"""Strategy constructors matching the notebooks' builders."""

from __future__ import annotations

from datetime import date

from .positions import Contract, Leg, Position

__all__ = ["short_strangle", "long_butterfly"]


def short_strangle(expiry: date, put_strike: float, call_strike: float,
                   put_price: float, call_price: float,
                   quantity: float = 1.0, multiplier: float = 100.0) -> Position:
    """Sell one put and one call (1:1), as in Strategy_Builder_Short_Strangle."""
    if not put_strike < call_strike:
        raise ValueError(
            f"strangle needs put_strike < call_strike, got {put_strike} / {call_strike}")
    return Position([
        Leg("short", Contract(expiry, put_strike, "put", put_price, multiplier),
            quantity),
        Leg("short", Contract(expiry, call_strike, "call", call_price, multiplier),
            quantity),
    ])


def long_butterfly(expiry: date, lower: float, middle: float, upper: float,
                   lower_price: float, middle_price: float, upper_price: float,
                   quantity: float = 1.0, multiplier: float = 100.0) -> Position:
    """Long call butterfly: +1 lower, -2 middle, +1 upper.

    Wings need not be equally spaced; with unequal wings the payoff
    still peaks at ``middle`` but the two breakevens are asymmetric.
    """
    if not lower < middle < upper:
        raise ValueError(
            f"butterfly needs lower < middle < upper, got {lower}/{middle}/{upper}")
    return Position([
        Leg("long", Contract(expiry, lower, "call", lower_price, multiplier),
            quantity),
        Leg("short", Contract(expiry, middle, "call", middle_price, multiplier),
            2 * quantity),
        Leg("long", Contract(expiry, upper, "call", upper_price, multiplier),
            quantity),
    ])
