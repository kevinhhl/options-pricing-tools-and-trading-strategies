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

New notebooks (deterministic, offline, executed with outputs), in reading order:

| Notebook | Contents |
|---|---|
| [01_Chronological_Build](Notebooks/01_Chronological_Build.ipynb) | The original Feb–Mar 2023 step-by-step build replayed in order: BSM screening → IV/ATM skew → Contract/Leg/Position → sensitivity → first strangle → butterfly protection → volatility surface → package extraction |
| [02_Volatility_Spreads_Payoffs_and_Greeks](Notebooks/02_Volatility_Spreads_Payoffs_and_Greeks.ipynb) | Straddle/strangle/iron condor/iron butterfly/long butterfly/backspread at fair prices: Greeks, breakevens, what the wings cost |
| [03_Volatility_Spreads_Realised_vs_Implied](Notebooks/03_Volatility_Spreads_Realised_vs_Implied.ipynb) | Seeded Monte Carlo: realised vs implied vol, P(profit) vs tail loss, calendar & diagonal spreads |
| [04_Skew_Costs_and_Hedging](Notebooks/04_Skew_Costs_and_Hedging.ipynb) | Put-skew surface repricing, bid-ask executable edge, delta-hedged short strangle |
| [00_Options_Pricing_Package_Demo](Notebooks/00_Options_Pricing_Package_Demo.ipynb) | Package tour: legacy-vs-correct pricing, Greeks, payoff chart, IV, Monte Carlo |

All pre-2026 notebooks are in [Notebooks/Legacy/](Notebooks/Legacy/README.md),
moved byte-identical.

Tests (offline, no extra dependencies):

```bash
python -m unittest discover -s tests -v
```

<br>

**Legacy notebooks (in `Notebooks/Legacy/`):**


Strategy builders:
|Section| File (Link) | Remarks |
|--|--|--|
|Strategy builder |[Short Strangle](Notebooks/Legacy/Strategy_Builder_Short_Strangle.ipynb) | Short strangle. Selling calls and puts at a 1:1 ratio. |
|" |[Long Butterfly](Notebooks/Legacy/Strategy_Builder_Long_Butterfly.ipynb) | Long Butterfly is similar to a Short Strangle but it has protection against the downsides.  |


Building blocks:

|Section| File (Link) | Remarks |
|--|--|--|
|Black Scholes Model (BSM)| [BSM Part 1](Notebooks/Legacy/Black_Scholes_Merton_Model_Part1_Screening_YF_for_theoretical_edges.ipynb) | Options screening. Criteria (A) strike price is within a reasonable range, and (B) sorting down output according to theoretical edge values. |
|" |[BSM Part 2](Notebooks/Legacy/Black_Scholes_Merton_Model_Part2_Position_Analysis.ipynb) | Implementation of data structures for storing Contracts, Legs, and Positions.|
|Implied volatility studies |[Volatility_Surface](Notebooks/Legacy/Volatility_Surface.ipynb) | Observing volatility smiles. |
