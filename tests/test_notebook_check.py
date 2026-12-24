"""Tests for scripts/check_notebooks.py discovery and error reporting.

Offline and standard-library only: execution itself needs nbclient and
is exercised by CI / manual runs, not here.
"""

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location(
    "check_notebooks", ROOT / "scripts" / "check_notebooks.py"
)
check_notebooks = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_notebooks)


class TestDiscovery(unittest.TestCase):
    def test_offline_notebooks_in_reading_order(self):
        names = [p.name for p in check_notebooks.discover_notebooks(ROOT)]
        self.assertEqual(
            names,
            [
                "00_Options_Pricing_Package_Demo.ipynb",
                "01_Chronological_Build.ipynb",
                "02_Volatility_Spreads_Payoffs_and_Greeks.ipynb",
                "03_Volatility_Spreads_Realised_vs_Implied.ipynb",
                "04_Skew_Costs_and_Hedging.ipynb",
            ],
        )

    def test_live_notebook_excluded_with_reason(self):
        names = [p.name for p in check_notebooks.discover_notebooks(ROOT)]
        self.assertNotIn("05_Live_Data_MSFT.ipynb", names)
        self.assertIn("05_Live_Data_MSFT.ipynb", check_notebooks.LIVE_NOTEBOOKS)

    def test_only_top_level_notebooks(self):
        for path in check_notebooks.discover_notebooks(ROOT):
            self.assertEqual(path.parent, ROOT / "Notebooks")


class TestNotebookErrors(unittest.TestCase):
    def test_no_errors(self):
        notebook = {"cells": [{"outputs": [{"output_type": "stream"}]}]}
        self.assertEqual(check_notebooks.notebook_errors(notebook), [])

    def test_collects_error_outputs(self):
        notebook = {
            "cells": [
                {"outputs": []},
                {
                    "outputs": [
                        {
                            "output_type": "error",
                            "ename": "ValueError",
                            "evalue": "bad input",
                        }
                    ]
                },
            ]
        }
        self.assertEqual(
            check_notebooks.notebook_errors(notebook), ["ValueError: bad input"]
        )


if __name__ == "__main__":
    unittest.main()
