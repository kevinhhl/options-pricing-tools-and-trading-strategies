"""Strategy constructors: the notebooks' builders plus volatility spreads."""

from __future__ import annotations

from datetime import date

from .positions import Contract, Leg, Position

__all__ = ["short_strangle", "long_strangle", "long_butterfly",
           "long_straddle", "short_straddle", "iron_condor", "iron_butterfly",
           "calendar_spread", "diagonal_spread",
           "call_backspread", "put_backspread"]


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


def _straddle(expiry, strike, call_price, put_price, side, quantity, multiplier):
    return Position([
        Leg(side, Contract(expiry, strike, "call", call_price, multiplier), quantity),
        Leg(side, Contract(expiry, strike, "put", put_price, multiplier), quantity),
    ])


def long_straddle(expiry: date, strike: float, call_price: float, put_price: float,
                  quantity: float = 1.0, multiplier: float = 100.0) -> Position:
    """Buy ATM call + put: long volatility, defined loss (the debit)."""
    return _straddle(expiry, strike, call_price, put_price, "long",
                     quantity, multiplier)


def short_straddle(expiry: date, strike: float, call_price: float, put_price: float,
                   quantity: float = 1.0, multiplier: float = 100.0) -> Position:
    """Sell ATM call + put: short volatility, naked (unbounded loss)."""
    return _straddle(expiry, strike, call_price, put_price, "short",
                     quantity, multiplier)


def long_strangle(expiry: date, put_strike: float, call_strike: float,
                  put_price: float, call_price: float,
                  quantity: float = 1.0, multiplier: float = 100.0) -> Position:
    """Buy OTM put + call: cheaper long volatility than a straddle,
    wider breakevens."""
    if not put_strike < call_strike:
        raise ValueError(
            f"strangle needs put_strike < call_strike, got {put_strike} / {call_strike}")
    return Position([
        Leg("long", Contract(expiry, put_strike, "put", put_price, multiplier),
            quantity),
        Leg("long", Contract(expiry, call_strike, "call", call_price, multiplier),
            quantity),
    ])


def iron_condor(expiry: date, put_wing: float, put_strike: float,
                call_strike: float, call_wing: float,
                put_wing_price: float, put_price: float,
                call_price: float, call_wing_price: float,
                quantity: float = 1.0, multiplier: float = 100.0) -> Position:
    """Short strangle with long wings: defined-risk short volatility.

    Requires put_wing < put_strike < call_strike < call_wing.  Max loss
    is the wider wing width minus the net credit (per share).
    """
    if not put_wing < put_strike < call_strike < call_wing:
        raise ValueError(
            "iron condor needs put_wing < put_strike < call_strike < call_wing, "
            f"got {put_wing}/{put_strike}/{call_strike}/{call_wing}")
    return Position([
        Leg("long", Contract(expiry, put_wing, "put", put_wing_price, multiplier),
            quantity),
        Leg("short", Contract(expiry, put_strike, "put", put_price, multiplier),
            quantity),
        Leg("short", Contract(expiry, call_strike, "call", call_price, multiplier),
            quantity),
        Leg("long", Contract(expiry, call_wing, "call", call_wing_price, multiplier),
            quantity),
    ])


def iron_butterfly(expiry: date, put_wing: float, middle: float, call_wing: float,
                   put_wing_price: float, put_price: float,
                   call_price: float, call_wing_price: float,
                   quantity: float = 1.0, multiplier: float = 100.0) -> Position:
    """Short ATM straddle with long wings: defined-risk, peaks at middle."""
    if not put_wing < middle < call_wing:
        raise ValueError(
            f"iron butterfly needs put_wing < middle < call_wing, "
            f"got {put_wing}/{middle}/{call_wing}")
    return Position([
        Leg("long", Contract(expiry, put_wing, "put", put_wing_price, multiplier),
            quantity),
        Leg("short", Contract(expiry, middle, "put", put_price, multiplier),
            quantity),
        Leg("short", Contract(expiry, middle, "call", call_price, multiplier),
            quantity),
        Leg("long", Contract(expiry, call_wing, "call", call_wing_price, multiplier),
            quantity),
    ])


def calendar_spread(near_expiry: date, far_expiry: date, strike: float,
                    near_price: float, far_price: float,
                    option_type: str = "call",
                    quantity: float = 1.0, multiplier: float = 100.0) -> Position:
    """Short near / long far, same strike: long far volatility and
    long time decay differential.  Value it with
    ``Position.theoretical_value(..., as_of=near_expiry)`` -- the far
    leg still has time value then, so ``payoff_at_expiry`` (which
    treats every leg as expiring) does not describe this spread.
    """
    if not near_expiry < far_expiry:
        raise ValueError(
            f"calendar needs near_expiry < far_expiry, got {near_expiry} / {far_expiry}")
    return Position([
        Leg("short", Contract(near_expiry, strike, option_type, near_price,
                              multiplier), quantity),
        Leg("long", Contract(far_expiry, strike, option_type, far_price,
                             multiplier), quantity),
    ])


def diagonal_spread(near_expiry: date, far_expiry: date,
                    near_strike: float, far_strike: float,
                    near_price: float, far_price: float,
                    option_type: str = "call",
                    quantity: float = 1.0, multiplier: float = 100.0) -> Position:
    """Calendar spread with different strikes (volatility + direction)."""
    if not near_expiry < far_expiry:
        raise ValueError(
            f"diagonal needs near_expiry < far_expiry, got {near_expiry} / {far_expiry}")
    return Position([
        Leg("short", Contract(near_expiry, near_strike, option_type, near_price,
                              multiplier), quantity),
        Leg("long", Contract(far_expiry, far_strike, option_type, far_price,
                             multiplier), quantity),
    ])


def call_backspread(expiry: date, short_strike: float, long_strike: float,
                    short_price: float, long_price: float,
                    quantity: float = 1.0, multiplier: float = 100.0) -> Position:
    """Sell 1 ATM call, buy 2 OTM calls (1x2): long upside volatility,
    loss capped between the strikes, unbounded gain above."""
    if not short_strike < long_strike:
        raise ValueError(
            f"call backspread needs short_strike < long_strike, "
            f"got {short_strike} / {long_strike}")
    return Position([
        Leg("short", Contract(expiry, short_strike, "call", short_price, multiplier),
            quantity),
        Leg("long", Contract(expiry, long_strike, "call", long_price, multiplier),
            2 * quantity),
    ])


def put_backspread(expiry: date, long_strike: float, short_strike: float,
                   long_price: float, short_price: float,
                   quantity: float = 1.0, multiplier: float = 100.0) -> Position:
    """Sell 1 ATM put, buy 2 OTM puts (1x2): long downside volatility."""
    if not long_strike < short_strike:
        raise ValueError(
            f"put backspread needs long_strike < short_strike, "
            f"got {long_strike} / {short_strike}")
    return Position([
        Leg("short", Contract(expiry, short_strike, "put", short_price, multiplier),
            quantity),
        Leg("long", Contract(expiry, long_strike, "put", long_price, multiplier),
            2 * quantity),
    ])
