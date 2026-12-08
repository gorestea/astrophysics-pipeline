"""Lomb–Scargle periodogram analysis with false-alarm probability."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from astropy.timeseries import LombScargle

from abastumani_pipeline.adapters.config import AnalysisConfig
from abastumani_pipeline.domain.errors import InsufficientDataError
from abastumani_pipeline.domain.models import PeriodogramResult, TimeSeries


@dataclass(slots=True)
class LombScargleAnalyzer:
    """Computes a normalized Lomb–Scargle periodogram and peak FAP."""

    config: AnalysisConfig | None = None

    def __post_init__(self) -> None:
        self.config = self.config or AnalysisConfig()

    def analyze(self, series: TimeSeries) -> PeriodogramResult:
        if len(series) < 8:
            raise InsufficientDataError("need at least 8 points for Lomb–Scargle analysis")

        dy = series.uncertainties
        ls = LombScargle(series.time_mjd, series.values, dy=dy, normalization="standard")
        frequency, power = ls.autopower(
            minimum_frequency=None,
            maximum_frequency=None,
            samples_per_peak=self.config.lomb_samples_per_peak,
        )
        peak_idx = int(np.argmax(power))
        peak_frequency = float(frequency[peak_idx])
        peak_power = float(power[peak_idx])
        peak_period = float(1.0 / peak_frequency) if peak_frequency > 0 else float("inf")

        fap = float(ls.false_alarm_probability(peak_power, method="baluev"))
        threshold = float(
            ls.false_alarm_level(self.config.lomb_fap_level, method="baluev")
        )

        return PeriodogramResult(
            frequency=np.asarray(frequency, dtype=float),
            power=np.asarray(power, dtype=float),
            peak_frequency=peak_frequency,
            peak_power=peak_power,
            peak_period_days=peak_period,
            false_alarm_probability=fap,
            fap_threshold_power=threshold,
            fap_level=self.config.lomb_fap_level,
        )
