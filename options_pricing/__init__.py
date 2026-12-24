"""Options pricing tools and trading strategies.

Black-Scholes-Merton pricing, positions, strategies, volatility
surface and Monte Carlo, with scaling/unit conventions explicit.
See IMPROVEMENTS.md.
"""

from .bsm import BSMResult, bsm, implied_volatility
from .live import fetch_option_chain, fetch_quote
from .monte_carlo import (delta_hedged_pnl, payoff_summary,
                          simulate_paths, simulate_terminal_prices)
from .surface import VolSurface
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
    "VolSurface",
    "bsm",
    "calendar_spread",
    "call_backspread",
    "delta_hedged_pnl",
    "diagonal_spread",
    "fetch_option_chain",
    "fetch_quote",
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
    "simulate_paths",
    "simulate_terminal_prices",
]
