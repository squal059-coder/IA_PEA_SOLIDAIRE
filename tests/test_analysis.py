import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ia_pea import analysis  # noqa: E402
from ia_pea.pea import pea_status  # noqa: E402


def _series(values):
    return pd.Series(values, index=pd.date_range("2024-01-01", periods=len(values)))


def test_simulate_zero_rate_equals_contributions():
    df = analysis.simulate(100, 10, 0)
    assert df.iloc[-1]["Capital"] == df.iloc[-1]["Versé"] == 12000


def test_simulate_matches_v1_formula():
    capital = 0
    for _ in range(240):
        capital = (capital + 50) * (1 + 0.07 / 12)
    assert abs(analysis.simulate(50, 20, 7).iloc[-1]["Capital"] - round(capital, 2)) < 0.01


def test_rsi_bounds_and_trend():
    up = analysis.rsi(_series(np.arange(1, 100, dtype=float)))
    assert up.iloc[-1] > 99
    noisy = analysis.rsi(_series(100 + np.random.default_rng(0).normal(0, 1, 300).cumsum()))
    assert noisy.dropna().between(0, 100).all()


def test_drawdown_and_performance():
    s = _series([100, 120, 60, 90])
    assert analysis.max_drawdown(s) == -50
    assert analysis.performance(s, 1) == 50
    assert analysis.performance(s, 10) is None


def test_summary_and_observations():
    s = _series(np.linspace(50, 100, 300))
    summary = analysis.technical_summary(s)
    assert summary["mm200"] < summary["dernier_cours"]
    pos, neg = analysis.observations(summary)
    assert any("200 jours" in p for p in pos) and neg


def test_pea_status():
    assert pea_status("CW8.PA", "ETF", "PAR").startswith("Éligible")
    assert pea_status("AAPL", "EQUITY", "NMS").startswith("Probablement non")
    assert pea_status("AI.PA", "EQUITY", "PAR").startswith("À vérifier")
