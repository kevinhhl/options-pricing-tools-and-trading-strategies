# Development roadmap — 10 daily iterations

Agreed 2026-12-24. One iteration per day at 21:00 Hong Kong time on
branch `iterations/daily-development`. Each run: complete exactly one
iteration, tick it off here with date + commit, push, report briefly.
Merging to `main` remains the owner's call; no live trading at any stage.

Standing rules: hypothesis stated before experiments; tests before
push; notebooks executed end-to-end with outputs embedded before
upload; exact results and simulation results labelled separately;
seed, sample size and runtime recorded in `EXPERIMENTS.md`.

- [ ] **1. Land and lock in** — CI running unit tests on push;
  notebook-execution check; verify a fresh clone passes. (PR #2 merge
  and tagging are the owner's step, not the scheduled run's.)
- [ ] **2. Data layer** — dated multi-symbol/multi-expiry chain
  snapshots with quote time and staleness; notebooks reproducible
  offline from a snapshot.
- [ ] **3. Full surface** — skew + term structure across all expiries;
  calendar-arbitrage checks; residuals reported per expiry.
- [ ] **4. American pricing** — binomial/BAW pricer beside European;
  early-exercise premium by moneyness/dividend; converges to European
  at zero dividends.
- [ ] **5. Realised vol forecasting** — close-to-close, Parkinson,
  EWMA/GARCH vs implied, out-of-sample on a small basket.
- [ ] **6. Strategy backtest** — short strangle vs iron condor vs
  butterfly under stated rules, bid-ask costs, assignment, margin;
  results by vol regime with worst drawdown.
- [ ] **7. Portfolio risk** — aggregate Greeks, margin estimate,
  spot/vol/time stress grid, VaR/expected shortfall; stress P&L
  reconciled to full repricing.
- [ ] **8. Hedging under realistic dynamics** — jump/vol-of-vol paths,
  hedge bands vs daily rebalancing, gamma-scalping attribution vs the
  GBM baseline.
- [ ] **9. Screening engine** — watchlist scan ranking executable edge
  vs fitted surface with liquidity filters; dated report, no orders.
- [ ] **10. Paper trading** — broker paper account: multi-leg orders,
  fill/slippage reconciliation against model edge, one full cycle
  reconciled before any discussion of real money.

After iteration 10: stop, summarise, and wait for the owner.
