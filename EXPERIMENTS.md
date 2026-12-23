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
