"""Options pricing tools and trading strategies.

Extracted from the notebooks on the ``improve/autonomous-2026-12-24``
branch, with the legacy ``d1`` operator-precedence bug fixed and the
scaling/unit conventions made explicit.  See IMPROVEMENTS.md.
"""

from .bsm import BSMResult, bsm, implied_volatility
from .monte_carlo import payoff_summary, simulate_terminal_prices
from .positions import Contract, Leg, Position
from .strategies import long_butterfly, short_strangle

__all__ = [
    "BSMResult",
    "Contract",
    "Leg",
    "Position",
    "bsm",
    "implied_volatility",
    "long_butterfly",
    "payoff_summary",
    "short_strangle",
    "simulate_terminal_prices",
]
