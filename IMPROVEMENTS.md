# Autonomous improvement log — branch `improve/autonomous-2026-12-24`

Branched from `main` @ `23f6a2e` (2023-07-04). Nothing on `main` was
touched; merge is the owner's call.

## Audit findings (earlier implementation)

1. **Critical: `d1` operator-precedence bug in the earlier `BSM`
   implementation:**

   ```python
   self.d1 = (_a + _b) / self.sigma * math.sqrt(self.t)   # wrong
   ```

   Python evaluates this as `((_a + _b) / sigma) * sqrt(t)`; the
   Black-Scholes formula needs `(_a + _b) / (sigma * sqrt(t))`.
   The two agree only at `t = 1`. Consequences (r = 5%, sigma = 20%):

   | S | K | T (yrs) | Wrong call | Correct call | Error |
   |---|---|---|---|---|---|
   | 100 | 100 | 0.082 | 2.4837 | 2.4934 | −0.4% |
   | 100 | 100 | 0.500 | 6.8464 | 6.8887 | −0.6% |
   | 100 | 100 | 2.000 | 15.0998 | 16.1268 | −6.4% |
   | 120 | 100 | 0.500 | 21.8124 | 22.9525 | −5.0% |
   | 80 | 100 | 0.500 | **−0.2390** | 0.4562 | negative price |
   | 100 | 110 | 0.082 | **−1.8119** | 0.1426 | negative price |

   Out-of-the-money options — exactly what a short strangle sells and
   what Part 1 screens for "theoretical edge" — could be priced
   negative, so earlier edge rankings and Greeks are not reliable.

2. **No dividend yield**, despite the "Merton" name.
3. **Theta scaling** was `0.01 * annual_theta` — neither per day nor
   per year. (Vega/rho at `0.01 *` are per vol point / per 1pp, which
   is a defensible convention; it is now documented.)
4. **Contract multiplier never applied**: `contract.multiple = 100`
   was stored but premium/edge/Greeks were per share while reading as
   per contract.
5. **No input validation**: expiry today or `sigma = 0` divides by
   zero; an invalid side/type left `_coefficient = None` and crashed
   later with a `TypeError` instead of a clear message.
6. **`plot_th_pl` plotted theoretical value, not P&L** (the
   `+ premium` term was commented out).
7. **Monte Carlo was unseeded and used historical drift**, so runs
   were irreproducible and not comparable with the BSM edge.
8. Duplicated `BSM`/`contract`/`leg`/`position` classes across
   notebooks (already drifting: Part 2 vs the strategy builders),
   `.DS_Store` files tracked, no tests, no dependency list.

## What this branch changes

- **`options_pricing/` package** (standard library only):
  - `bsm.py` — correct `d1`, dividend yield `q`, price + Greeks with
    documented units (vega/vol point, rho/1pp, theta/calendar day),
    expiry/`sigma = 0` limits instead of crashes, input validation,
    and `implied_volatility()` with no-arbitrage bound checks.
  - `positions.py` — `Contract` / `Leg` / `Position` dataclasses with
    validation; multiplier applied consistently; exact expiry payoff,
    breakevens, and max profit/loss (including `±inf` for naked legs).
  - `strategies.py` — `short_strangle()` and `long_butterfly()`
    constructors matching the notebooks, with strike-order checks.
  - `monte_carlo.py` — seeded, antithetic GBM; risk-neutral drift by
    default so discounted expected payoff reconciles with model edge
    (checked in tests); explicit `drift=` for real-world scenarios.
- **`tests/test_options_pricing.py`** — 14 offline tests
  (`python -m unittest discover -s tests`): textbook values, the
  `d1` regression at `t != 1`, put-call parity with dividends, Greeks
  vs finite differences, IV round-trip, strangle/butterfly payoff,
  breakevens, MC reproducibility and edge reconciliation.
- **`Notebooks/00_Options_Pricing_Package_Demo.ipynb`** — deterministic,
  offline demo (pricing checks, Greeks, payoff chart,
  implied vol, Monte Carlo), executed end-to-end with outputs embedded.
- **`.gitignore`, `requirements.txt`, `pyproject.toml`**, README updated
  with package usage and conventions.

## Deliberately not changed

- Tracked `.DS_Store` files: `.gitignore` now prevents new ones;
  removing the tracked copies is a separate delete operation.

## Suggested next steps

1. Owner reviews/merges this branch.
2. Migrate one notebook (Short Strangle) to the package with a current
   expiry, re-run it live, and compare edge/Greeks against the earlier implementation.
3. ~~Add a volatility-surface helper~~ — done in round 3 (`surface.py`).


## Round 2 (2026-12-24, owner-directed)

- **Chronological build preserved**: `01_Chronological_Build.ipynb`
  replays the Feb–Mar 2023 component-by-component thinking in git-history
  order (screening → IV/skew → Contract/Leg/Position → sensitivity →
  strangle → butterfly → surface), each step re-implemented on the
  corrected package.
- **More volatility spreads tested**: constructors added for long/short
  straddle, long strangle, iron condor, iron butterfly, calendar,
  diagonal, call/put backspread (19 unit tests total).
  `02_…Payoffs_and_Greeks` (exact) and `03_…Realised_vs_Implied`
  (seeded MC, n=50,000/cell) test them at fair prices. Headlines:
  fair-priced edge ≈ 0 for all; iron-condor wings cost $55 of the $278
  strangle credit to cap loss at −$777; long butterfly is short vega;
  ±10 vol points realised-vs-implied ≈ ±$370 straddle / ±$300 strangle /
  ±$160 condor-butterfly; P(profit) ranks short vol first (71%) exactly
  backwards from tail loss; calendar is +theta/+vega peaking at strike.
  Detail in `EXPERIMENTS.md`.


## Round 3 (2026-12-24, owner-directed iteration)

Plan: (1) audit notebooks 02–03 for weakest assumptions — flat vol, mid
prices, no hedging; (2) add the missing package pieces; (3) test them in
a new notebook with falsifiable hypotheses; (4) polish navigation;
(5) re-execute every new notebook, update logs, push, verify remote.

Done: `options_pricing/surface.py` (parametric skew/curvature/term
structure, sticky-strike delta, butterfly-arbitrage check), bid/ask on
`Contract` with `executable_edge`/`spread_cost`, `simulate_paths` +
`delta_hedged_pnl` (22 tests total). `04_Skew_Costs_and_Hedging.ipynb`:
skew moves strangle credit 278→298 but condor credit 223→213 (wings
taxed); executable edge negative for all fair structures, butterfly
spread cost $48 highest; delta hedging leaves mean ≈ the
realised-vs-implied bet (+225/+3/−297) while sd collapses 508→64 at
fair vol. Navigation footers added to 01–03; all 5 new notebooks
re-executed, zero errors.


## Round 4 (2026-12-24, owner-directed: live data)

`options_pricing/live.py`: Yahoo Finance chain/quote fetch, stdlib
cookie+crumb handshake, parser unit-tested offline (23 tests).
`05_Live_Data_MSFT.ipynb` (MSFT random-picked, expiry 2027-03-19 to
match notebooks 02–04): IV inversion from mid, quadratic smile fit
(ATM 34.7%, skew −0.205, residual sd 0.18 vol pts), executable-edge
screening (none positive after bid-ask), spreads at real quotes.
Snapshot of the execution run in `Notebooks/data/`. Quotes are the
prior US close when fetched outside market hours — stated in-notebook.
