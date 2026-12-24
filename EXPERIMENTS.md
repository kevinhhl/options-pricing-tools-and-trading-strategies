# Experiment log

One entry per run: date, runtime, hypothesis, configuration, seed/count,
result, and what it motivates next. Exact derivation and Monte Carlo are
labelled separately; never present one as the other.

## 2026-12-24 — Volatility spreads at fair prices (notebooks 02–03)

- **Hypothesis:** at model-fair prices every volatility spread has ≈0
  edge; structures differ only in risk shape. Long-vol expected P&L is
  positive iff realised vol > implied, short-vol the reverse, and
  P(profit) ranking reverses tail-loss ranking.
- **Environment:** spot 100, rate 4%, dividend yield 1%, implied vol 25%,
  expiry 2027-03-19 (T=0.2329y), 1 contract/structure (×100), legs at
  model price rounded to cents. Structures: long/short straddle, long/
  short strangle 90/110, iron condor 80/90/110/120, iron butterfly
  90/100/110, long butterfly 90/100/110, call backspread 100/110,
  calendar 100/100 and diagonal 100/110 (near 2027-03-19, far +60d).
- **Method:** exact payoff/Greeks (02, runtime 2.1s); Monte Carlo GBM,
  risk-neutral drift, antithetic, n=50,000 per structure per realised-vol
  scenario (15/25/35%), seed 42 (03, runtime 6.4s). All notebooks
  executed end-to-end, zero errors, charts embedded.
- **Result:** hypothesis holds. Max |fair edge| < $1 (rounding). Iron
  condor wings cost $55 of $278 strangle credit, cap loss −$777 vs
  unbounded, breakevens 87.77/112.23 vs 87.22/112.78. Long butterfly
  vega −11.1 (short vol), Greeks ≈ iron butterfly (parity). Discounted
  E[P&L] at realised 15/25/35%: straddle −373/+8/+389, short strangle
  +218/−1/−299, iron condor +166/−3/−155; 25% column reconciles with
  exact edge within 4 SE. P(win) short strangle 0.709 (p05 −1,088) vs
  long strangle 0.291 (loss capped −278). Calendar +theta/+vega, P&L at
  near expiry/spot 100 = +98/+259/+419 for IV 15/25/35%.
- **Next:** real chain quotes vs model (edge ≠ 0) and skew-aware pricing
  instead of flat 25% vol; that is where a tradable edge could exist.


## 2026-12-24 — Skew, bid-ask costs, delta hedging (notebook 04)

- **Hypotheses:** put skew raises short-strangle credit but lowers
  iron-condor credit; executable edge after bid-ask is negative for all
  fair structures, worst for multi-leg ITM structures; delta hedging
  leaves mean P&L unchanged but collapses dispersion.
- **Environment:** spot 100, rate 4%, q 1%, expiry 2027-03-19.
  Surface ATM 28/25/23% (30/85/180d), skew −0.35, curvature 0.6
  (stated synthetic, arbitrage-checked on 60–140 grid: no violations).
  Half-spread max($0.02, 2% of mid). Hedging: GBM daily rebalance,
  85 steps, n=2,000 paths, seed 42, Greeks at implied 25%.
- **Result:** all three hold. IV 36.2% at K=80 → 20.7% at K=120;
  premiums flat→skew: strangle +278→+298, condor +223→+213, butterfly
  −310→−322, straddle −958→−967. Spread costs: strangle $6, condor
  $10, straddle $19, butterfly $48. Hedged short strangle mean
  +225/+3/−297 at realised 15/25/35% (≈ unhedged means), sd 53/64/123
  vs unhedged 180/508/852; 1¢/share hedge cost moves mean +3→−2.
  Runtime 12.6s, zero errors.
- **Next:** calibrate surface to a real chain; jump/vol-of-vol paths
  where daily hedging leaks.


## 2026-12-24 — Live chain: MSFT 2027-03-19 (notebook 05)

- **Setup:** symbol random-picked (seeded) from liquid large caps →
  MSFT. Yahoo Finance chain fetched live via `options_pricing.live`
  2026-12-24 00:02 UTC; quotes are 2026-12-23 US close (spot 460.21,
  dividend yield 0.89%, rate ^IRX 4.335%). Snapshot committed in
  `Notebooks/data/`. American options priced European — stated caveat.
- **Result:** OTM mid IVs 41.9% (K=350 put) → 31.6% (K=570 call);
  quadratic surface fit ATM 34.7%, skew −0.205, curvature 0.212,
  residual sd 0.18 vol points. No contract showed positive executable
  edge vs the fitted surface after bid-ask (best short edge −$0.09/sh,
  best long −$0.05/sh). Real spreads: short strangle 410/510 credit
  $2,428 mid / $2,370 executable; iron condor 380/410/510/540
  $1,158/$1,055, max loss −$1,842; butterfly 410/460/510 debit
  $1,318/$1,565 (spread cost $248, again the most expensive to put on);
  straddle 460 debit $6,120/$6,240. Runtime 5.2s, zero errors.
- **Next:** multi-expiry term structure; American pricing for ITM legs.
