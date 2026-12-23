"""Options pricing tools and trading strategies.

Extracted from the notebooks on the ``improve/autonomous-2026-12-24``
branch, with the legacy ``d1`` operator-precedence bug fixed and the
scaling/unit conventions made explicit.  See IMPROVEMENTS.md.
"""

from .bsm import BSMResult, bsm, implied_volatility
from .monte_carlo import payoff_summary, simulate_terminal_prices
from .positions import Contract, Leg, Position
from .strategies import (
    calendar_spread, call_backspread, diagonal_spread, iron_butterfly,
    iron_condor, long_butterfly, long_straddle, long_strangle,
    put_backspread, short_straddle, short_strangle,
)

__all__ = [
    "BSMResult",
    "Contract",
    "Leg",
    "Position",
    "bsm",
    "calendar_spread",
    "call_backspread",
    "diagonal_spread",
    "implied_volatility",
    "iron_butterfly",
    "iron_condor",
    "long_butterfly",
    "long_straddle",
    "long_strangle",
    "payoff_summary",
    "put_backspread",
    "short_straddle",
    "short_strangle",
    "simulate_terminal_prices",
]
