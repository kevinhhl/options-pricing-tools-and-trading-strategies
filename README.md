# options-pricing-tools-and-trading-strategies
In this project, I'll be developing scripts that can be used for performing analysis on options for spreading/hedging strategies.

The objective is to build tools to draw plots so that we can better visualize risk parameters associated with options.

> **Warning — legacy notebooks:** the `BSM` class copied into the
> notebooks below computes `d1 = (_a + _b) / sigma * sqrt(t)`, which
> Python evaluates as `((_a + _b) / sigma) * sqrt(t)` instead of
> `(_a + _b) / (sigma * sqrt(t))`. Prices/Greeks/edges from those
> notebooks are wrong for every `t != 1` (out-of-the-money options can
> price negative). Use the `options_pricing` package instead; see
> [IMPROVEMENTS.md](IMPROVEMENTS.md) for the full audit.

## `options_pricing` package

Standard-library-only pricing core extracted from the notebooks, with
the `d1` bug fixed, dividend yield, documented units (vega per vol
point, rho per 1pp, theta per calendar day), contract multiplier
applied consistently, and seeded Monte Carlo.

```python
from datetime import date
from options_pricing import bsm, implied_volatility, short_strangle, payoff_summary

bsm("call", spot=100, strike=110, t=30/365, rate=0.05, sigma=0.20)
# BSMResult(price=0.1426, delta=0.0592, ...)

implied_volatility("call", market_price=0.1426, spot=100, strike=110,
                   t=30/365, rate=0.05)   # ≈ 0.20

pos = short_strangle(date(2027, 1, 15), put_strike=90, call_strike=110,
                     put_price=0.30, call_price=0.30)
pos.summary(spot=100, rate=0.05, sigma=0.20, as_of=date(2026, 12, 16))
pos.breakevens()          # expiry P&L zero crossings
pos.max_profit_loss()     # exact, ±inf for naked legs
payoff_summary(pos, spot=100, t=30/365, rate=0.05, sigma=0.20, seed=42)
```

Demo: [Notebooks/00_Options_Pricing_Package_Demo.ipynb](Notebooks/00_Options_Pricing_Package_Demo.ipynb)
(deterministic, offline, executed with outputs).

Tests (offline, no extra dependencies):

```bash
python -m unittest discover -s tests -v
```

<br>

**In this repository (legacy notebooks):**


Strategy builders:
|Section| File (Link) | Remarks |
|--|--|--|
|Strategy builder |[Short Strangle](https://github.com/kevinhhl/options-pricing-tools-and-trading-strategies/blob/main/Notebooks/Strategy_Builder_Short_Strangle.ipynb) | Short strangle. Selling calls and puts at a 1:1 ratio. |
|" |[Long Butterfly](https://github.com/kevinhhl/options-pricing-tools-and-trading-strategies/blob/main/Notebooks/Strategy_Builder_Long_Butterfly.ipynb) | Long Butterfly is similar to a Short Strangle but it has protection against the downsides.  |


Building blocks:

|Section| File (Link) | Remarks |
|--|--|--|
|Black Scholes Model (BSM)| [BSM Part 1](https://github.com/kevinhhl/options-pricing-tools-and-trading-strategies/blob/main/Notebooks/Black_Scholes_Merton_Model_Part1_Screening_YF_for_theoretical_edges.ipynb) | Options screening. Criteria (A) strike price is within a reasonable range, and (B) sorting down output according to theoretical edge values. |
|" |[BSM Part 2](https://github.com/kevinhhl/options-pricing-tools-and-trading-strategies/blob/main/Notebooks/Black_Scholes_Merton_Model_Part2_Position_Analysis.ipynb) | Implementation of data structures for storing Contracts, Legs, and Positions.|
|Implied volatility studies |[Volatility_Surface](https://github.com/kevinhhl/options-pricing-tools-and-trading-strategies/blob/main/Notebooks/Volatility_Surface.ipynb) | Observing volatility smiles. |
