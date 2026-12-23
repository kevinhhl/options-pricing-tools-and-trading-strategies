# Legacy notebooks

All pre-2026 notebooks, moved here unchanged (byte-identical) on
2026-12-24 so `Notebooks/` holds only the new, package-based notebooks.

> **Do not trust their numbers.** The `BSM` class copied into five of
> these computes `d1 = (_a + _b) / sigma * sqrt(t)` instead of
> `(_a + _b) / (sigma * sqrt(t))` — wrong for every `t != 1`, with
> out-of-the-money options pricing negative. See `../../IMPROVEMENTS.md`.
> They also fetch live Yahoo Finance chains for 2023 expiries, so they
> no longer run end-to-end as written.

| File | Was | Remarks |
|---|---|---|
| `Black_Scholes_Merton_Model_Part1_Screening_YF_for_theoretical_edges.ipynb` | `Notebooks/` | Screening by theoretical edge (affected by the `d1` bug) |
| `Black_Scholes_Merton_Model_Part2_Position_Analysis.ipynb` | `Notebooks/` | Contract/Leg/Position data structures |
| `Strategy_Builder_Short_Strangle.ipynb` | `Notebooks/` | Short strangle builder |
| `Strategy_Builder_Long_Butterfly.ipynb` | `Notebooks/` | Long butterfly builder |
| `Volatility_Surface.ipynb` | `Notebooks/` | Volatility smiles from vendor IVs |
| `Implied_Volatility_Term_Structure_(ATM_Skew).ipynb` | `Notebooks/Archived/` | Already archived before the move |
| `Strategy_Builder_Strangle.ipynb` | `Notebooks/Archived/` | Already archived before the move |

New work goes in `Notebooks/` (`00_…`, `01_…`, …) importing the
`options_pricing` package.
