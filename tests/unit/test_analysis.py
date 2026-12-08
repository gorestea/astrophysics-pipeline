"""Unit tests for Bayesian Blocks, Lomb–Scargle, and DCF."""

from __future__ import annotations

import numpy as np

from abastumani_pipeline.adapters.config import AnalysisConfig
from abastumani_pipeline.analysis.dcf import DiscreteCrossCorrelator
from abastumani_pipeline.analysis.flares import BayesianBlocksSegmenter
from abastumani_pipeline.analysis.lomb_scargle import LombScargleAnalyzer
from abastumani_pipeline.domain.models import TimeSeries


def _periodic_series(n: int = 200, period: float = 12.0, seed: int = 0) -> TimeSeries:
    rng = np.random.default_rng(seed)
    t = np.sort(rng.uniform(0.0, 120.0, size=n))
    y = 10.0 + 0.8 * np.sin(2.0 * np.pi * t / period) + rng.normal(0.0, 0.05, size=n)
    return TimeSeries(time_mjd=t, values=y, uncertainties=np.full(n, 0.05), label="periodic")


def test_lomb_scargle_recovers_injected_period() -> None:
    period = 12.0
    series = _periodic_series(period=period)
    result = LombScargleAnalyzer(AnalysisConfig()).analyze(series)
    assert abs(result.peak_period_days - period) / period < 0.15
    assert result.false_alarm_probability < 0.05


def test_dcf_peak_near_injected_lag() -> None:
    rng = np.random.default_rng(1)
    t = np.sort(rng.uniform(0.0, 80.0, size=160))
    lag = 4.0
    primary = TimeSeries(
        time_mjd=t,
        values=np.sin(2.0 * np.pi * t / 15.0) + rng.normal(0, 0.05, size=t.size),
        label="a",
    )
    secondary = TimeSeries(
        time_mjd=t + rng.normal(0, 0.01, size=t.size),
        values=np.sin(2.0 * np.pi * (t - lag) / 15.0) + rng.normal(0, 0.05, size=t.size),
        label="b",
    )
    cfg = AnalysisConfig(
        dcf_min_lag_days=-15,
        dcf_max_lag_days=15,
        dcf_lag_step_days=0.5,
        dcf_bin_width_days=1.5,
    )
    result = DiscreteCrossCorrelator(cfg).correlate(primary, secondary)
    assert abs(result.lag_at_max - lag) <= 2.0


def test_bayesian_blocks_finds_elevated_interval() -> None:
    t = np.linspace(0.0, 40.0, 200)
    y = np.full_like(t, 10.0)
    y[(t > 18.0) & (t < 24.0)] = 12.5
    y += np.random.default_rng(2).normal(0.0, 0.05, size=t.size)
    series = TimeSeries(time_mjd=t, values=y, uncertainties=np.full_like(t, 0.05))
    events = BayesianBlocksSegmenter(AnalysisConfig(bayesian_ncp_prior=0.5)).detect(series)
    assert len(events) >= 1
    assert any(ev.amplitude > 1.0 for ev in events)
