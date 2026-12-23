"""Offline, deterministic tests. Run: python -m unittest discover -s tests -v"""

import math
import unittest
from datetime import date, timedelta

from options_pricing import (
    Contract, Leg, Position, bsm, implied_volatility, long_butterfly,
    payoff_summary, short_strangle, simulate_terminal_prices,
)

EXPIRY = date(2027, 1, 15)
AS_OF = EXPIRY - timedelta(days=30)


class TestBSM(unittest.TestCase):
    def test_textbook_value(self):
        # S=K=100, T=1, r=5%, sigma=20%: call 10.4506, put 5.5735.
        self.assertAlmostEqual(bsm("call", 100, 100, 1, 0.05, 0.20).price,
                               10.4506, places=4)
        self.assertAlmostEqual(bsm("put", 100, 100, 1, 0.05, 0.20).price,
                               5.5735, places=4)

    def test_d1_regression_t_not_one(self):
        # Legacy notebooks: d1 = (a+b)/sigma*sqrt(t)  (wrong unless t=1).
        # At t=0.5 that prices this call at 6.8464; correct is 6.8887.
        result = bsm("call", 100, 100, 0.5, 0.05, 0.20)
        self.assertAlmostEqual(result.d1, 0.2475, places=4)
        self.assertAlmostEqual(result.price, 6.8887, places=4)
        self.assertNotAlmostEqual(result.price, 6.8464, places=3)

    def test_put_call_parity_with_dividends(self):
        for q in (0.0, 0.03):
            call = bsm("call", 120, 110, 0.75, 0.04, 0.25, q).price
            put = bsm("put", 120, 110, 0.75, 0.04, 0.25, q).price
            parity = 120 * math.exp(-q * 0.75) - 110 * math.exp(-0.04 * 0.75)
            self.assertAlmostEqual(call - put, parity, places=10)

    def test_greeks_match_finite_differences(self):
        args = dict(spot=100, strike=105, t=0.4, rate=0.03, sigma=0.22,
                    dividend_yield=0.01)
        for kind in ("call", "put"):
            m = bsm(kind, **args)
            h = 1e-5
            delta_fd = (bsm(kind, **{**args, "spot": 100 + h}).price
                        - bsm(kind, **{**args, "spot": 100 - h}).price) / (2 * h)
            hg = 1e-3  # larger step: gamma FD cancels catastrophically at 1e-5
            gamma_fd = (bsm(kind, **{**args, "spot": 100 + hg}).price
                        - 2 * m.price
                        + bsm(kind, **{**args, "spot": 100 - hg}).price) / hg ** 2
            # Central differences over 1 vol point / 1pp of rate.
            vega_fd = (bsm(kind, **{**args, "sigma": 0.225}).price
                       - bsm(kind, **{**args, "sigma": 0.215}).price)
            theta_fd = (bsm(kind, **{**args, "t": 0.4 - 1 / 365}).price
                        - m.price)  # one day passing
            rho_fd = (bsm(kind, **{**args, "rate": 0.035}).price
                      - bsm(kind, **{**args, "rate": 0.025}).price)
            self.assertAlmostEqual(m.delta, delta_fd, places=5)
            self.assertAlmostEqual(m.gamma, gamma_fd, places=5)
            self.assertAlmostEqual(m.vega, vega_fd, delta=2e-3)
            self.assertAlmostEqual(m.theta, theta_fd, delta=2e-3)
            self.assertAlmostEqual(m.rho, rho_fd, delta=2e-3)

    def test_expiry_and_zero_vol_do_not_crash(self):
        self.assertEqual(bsm("call", 110, 100, 0, 0.05, 0.2).price, 10.0)
        self.assertEqual(bsm("put", 110, 100, 0, 0.05, 0.2).price, 0.0)
        self.assertAlmostEqual(bsm("call", 100, 100, 1, 0.05, 0.0).price,
                               100 - 100 * math.exp(-0.05), places=10)

    def test_invalid_inputs_raise(self):
        for bad in [("call", -1, 100, 1, 0.05, 0.2),
                    ("call", 100, 0, 1, 0.05, 0.2),
                    ("call", 100, 100, -1, 0.05, 0.2),
                    ("call", 100, 100, 1, 0.05, -0.2),
                    ("straddle", 100, 100, 1, 0.05, 0.2)]:
            with self.assertRaises(ValueError):
                bsm(*bad)

    def test_implied_volatility_round_trip_and_bounds(self):
        price = bsm("put", 95, 100, 0.3, 0.02, 0.35, 0.01).price
        self.assertAlmostEqual(
            implied_volatility("put", price, 95, 100, 0.3, 0.02, 0.01),
            0.35, places=6)
        with self.assertRaises(ValueError):  # above no-arbitrage upper bound
            implied_volatility("call", 101, 100, 100, 0.3, 0.02)


class TestPositions(unittest.TestCase):
    def test_multiplier_and_signs(self):
        leg = Leg("short", Contract(EXPIRY, 110, "call", 2.0), quantity=3)
        self.assertEqual(leg.premium_cashflow, 3 * 100 * 2.0)  # received
        self.assertEqual(leg.payoff_at_expiry(110), 600.0)
        self.assertEqual(leg.payoff_at_expiry(120), 600.0 - 3 * 100 * 10)
        greeks = leg.greeks(100, 0.05, 0.2, as_of=AS_OF)
        self.assertLess(greeks["delta"], 0)   # short call
        self.assertLess(greeks["vega"], 0)
        self.assertGreater(greeks["theta"], 0)

    def test_invalid_leg_raises_instead_of_none_crash(self):
        with self.assertRaises(ValueError):
            Leg("flat", Contract(EXPIRY, 110, "call", 2.0))
        with self.assertRaises(ValueError):
            Contract(EXPIRY, 110, "future", 2.0)

    def test_short_strangle_payoff(self):
        pos = short_strangle(EXPIRY, 90, 110, 1.5, 1.5)
        self.assertEqual(pos.premium_cashflow, 300.0)
        self.assertEqual(pos.payoff_at_expiry(100), 300.0)
        self.assertEqual(pos.breakevens(), [87.0, 113.0])
        max_profit, max_loss = pos.max_profit_loss()
        self.assertEqual(max_profit, 300.0)
        self.assertEqual(max_loss, -math.inf)  # naked short call

    def test_long_butterfly_payoff(self):
        # Pay 3.0 - 2*1.5 + 0.5 = 0.5/share = $50; width 10 => max $950.
        pos = long_butterfly(EXPIRY, 90, 100, 110, 3.0, 1.5, 0.5)
        self.assertEqual(pos.premium_cashflow, -50.0)
        self.assertEqual(pos.max_profit_loss(), (950.0, -50.0))
        self.assertEqual(pos.breakevens(), [90.5, 109.5])
        with self.assertRaises(ValueError):
            long_butterfly(EXPIRY, 100, 90, 110, 3.0, 1.5, 0.5)

    def test_edge_is_value_plus_premium(self):
        pos = short_strangle(EXPIRY, 90, 110, 1.5, 1.5)
        summary = pos.summary(100, 0.05, 0.2, as_of=AS_OF)
        self.assertAlmostEqual(
            summary["edge"],
            summary["theoretical_value"] + summary["premium_cashflow"],
            places=10)


class TestMonteCarlo(unittest.TestCase):
    def test_seeded_reproducible_and_forward_mean(self):
        a = simulate_terminal_prices(100, 0.5, 0.05, 0.2, n=20_000, seed=7)
        b = simulate_terminal_prices(100, 0.5, 0.05, 0.2, n=20_000, seed=7)
        self.assertEqual(a, b)
        forward = 100 * math.exp(0.05 * 0.5)
        self.assertAlmostEqual(sum(a) / len(a), forward, delta=0.5)

    def test_discounted_mc_matches_model_edge(self):
        # Risk-neutral MC of a fairly priced strangle: edge ~ 0.
        t = 30 / 365
        put_px = bsm("put", 100, 90, t, 0.05, 0.2).price
        call_px = bsm("call", 100, 110, t, 0.05, 0.2).price
        pos = short_strangle(EXPIRY, 90, 110, put_px, call_px)
        summary = payoff_summary(pos, 100, t, 0.05, 0.2, n=50_000, seed=42)
        self.assertLess(abs(summary["discounted_mean_pnl"]),
                        4 * summary["std_error"] + 1e-9)
        self.assertGreater(summary["prob_profit"], 0.5)


if __name__ == "__main__":
    unittest.main()
