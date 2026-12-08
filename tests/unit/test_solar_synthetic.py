"""Tests for solar synthetic dual-channel generator."""

from __future__ import annotations

from abastumani_pipeline.adapters.config import AnalysisConfig
from abastumani_pipeline.adapters.solar_synthetic import SolarOscillationSyntheticLoader
from abastumani_pipeline.analysis.dcf import DiscreteCrossCorrelator
from abastumani_pipeline.analysis.lomb_scargle import LombScargleAnalyzer


def test_solar_generator_deterministic_and_qpo_recoverable() -> None:
    a1, b1 = SolarOscillationSyntheticLoader(seed=1711).load_pair()
    a2, _ = SolarOscillationSyntheticLoader(seed=1711).load_pair()
    assert (a1.values == a2.values).all()

    periodogram = LombScargleAnalyzer(
        AnalysisConfig(
            lomb_samples_per_peak=12,
            lomb_min_period_days=4.0 / (24.0 * 60.0),
            lomb_max_period_days=60.0 / (24.0 * 60.0),
        )
    ).analyze(a1)
    period_min = periodogram.peak_period_days * 24.0 * 60.0
    assert abs(period_min - 15.0) / 15.0 < 0.25

    cfg = AnalysisConfig(
        dcf_min_lag_days=-12.0 / (24.0 * 60.0),
        dcf_max_lag_days=12.0 / (24.0 * 60.0),
        dcf_lag_step_days=0.5 / (24.0 * 60.0),
        dcf_bin_width_days=1.5 / (24.0 * 60.0),
    )
    dcf = DiscreteCrossCorrelator(cfg).correlate(a1, b1)
    lag_min = dcf.lag_at_max * 24.0 * 60.0
    assert abs(lag_min - 6.0) <= 2.5
