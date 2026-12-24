# Options Pricing Tools and Trading Strategies

Tools for analysing options spreading and hedging strategies: pricing,
Greeks, payoff visualisation, volatility-surface fitting, Monte Carlo,
and live option-chain screening.

## `options_pricing` package

Standard-library-only pricing core with documented units (vega per vol
point, rho per 1pp, theta per calendar day), dividend yield, contract
multiplier applied consistently, input validation, and seeded Monte
Carlo.

- `bsm` / `implied_volatility` — Black-Scholes-Merton price and Greeks;
  IV inversion with no-arbitrage bounds
- `Contract` / `Leg` / `Position` — premium cashflow (mid and
  executable after bid-ask), theoretical value, edge, Greeks, exact
  expiry payoff, breakevens, and max profit/loss
- Strategy constructors — straddle, strangle, butterfly, iron condor,
  iron butterfly, calendar, diagonal, backspreads
- `VolSurface` — parametric skew/curvature/term-structure surface with
  sticky-strike delta and a butterfly-arbitrage check
- Monte Carlo — seeded antithetic terminal prices, GBM paths, and
  delta-hedged P&L
- `fetch_option_chain` / `fetch_quote` — live Yahoo Finance quotes
  (stdlib only, no extra dependency)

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

## Notebooks

Executed with outputs embedded, in reading order. Notebooks 01–04 are
deterministic and offline; 05 fetches live quotes (a snapshot of its
execution run is in `Notebooks/data/`).

| Notebook | Contents |
|---|---|
| [01_Chronological_Build](Notebooks/01_Chronological_Build.ipynb) | The original Feb–Mar 2023 step-by-step build replayed in order: BSM screening → IV/ATM skew → Contract/Leg/Position → sensitivity → first strangle → butterfly protection → volatility surface → package extraction |
| [02_Volatility_Spreads_Payoffs_and_Greeks](Notebooks/02_Volatility_Spreads_Payoffs_and_Greeks.ipynb) | Straddle/strangle/iron condor/iron butterfly/long butterfly/backspread at fair prices: Greeks, breakevens, what the wings cost |
| [03_Volatility_Spreads_Realised_vs_Implied](Notebooks/03_Volatility_Spreads_Realised_vs_Implied.ipynb) | Seeded Monte Carlo: realised vs implied vol, P(profit) vs tail loss, calendar & diagonal spreads |
| [04_Skew_Costs_and_Hedging](Notebooks/04_Skew_Costs_and_Hedging.ipynb) | Put-skew surface repricing, bid-ask executable edge, delta-hedged short strangle |
| [05_Live_Data_MSFT](Notebooks/05_Live_Data_MSFT.ipynb) | Live Yahoo Finance chain: IV inversion, fitted smile, executable-edge screening, spreads at real quotes |
| [00_Options_Pricing_Package_Demo](Notebooks/00_Options_Package_Demo.ipynb) | Package tour: pricing checks, Greeks, payoff chart, IV, Monte Carlo |

Research notes and the experiment log are in `IMPROVEMENTS.md` and
`EXPERIMENTS.md`.

## Tests

Offline, no extra dependencies:

```bash
python -m unittest discover -s tests -v
```

CI (`.github/workflows/ci.yml`) runs the unit tests on Python 3.10
and 3.12 on every push, and re-executes the offline notebooks 00–04
end-to-end (`python scripts/check_notebooks.py`, needs `matplotlib`,
`nbclient`, `nbformat`, `ipykernel`). Notebook 05 is excluded from
that check because it fetches live quotes.

## Notes

- Pricing is European-style; American early-exercise premium is not
  modelled (noted where live chains are used).
- Live quotes outside US market hours are the previous close.
