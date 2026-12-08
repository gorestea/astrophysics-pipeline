"""Discrete Cross-Correlation Function (Edelson & Krolik style)."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from abastumani_pipeline.adapters.config import AnalysisConfig
from abastumani_pipeline.domain.errors import InsufficientDataError
from abastumani_pipeline.domain.models import CrossCorrelationResult, TimeSeries


@dataclass(slots=True)
class DiscreteCrossCorrelator:
    """Estimates lagged correlation between two unevenly sampled series."""

    config: AnalysisConfig | None = None

    def __post_init__(self) -> None:
        self.config = self.config or AnalysisConfig()

    def correlate(self, primary: TimeSeries, secondary: TimeSeries) -> CrossCorrelationResult:
        if len(primary) < 5 or len(secondary) < 5:
            raise InsufficientDataError("need at least 5 points in each series for DCF")

        x = primary.values - float(np.mean(primary.values))
        y = secondary.values - float(np.mean(secondary.values))
        sx = float(np.std(primary.values, ddof=1))
        sy = float(np.std(secondary.values, ddof=1))
        if sx == 0.0 or sy == 0.0:
            raise InsufficientDataError("series variance must be non-zero for DCF")

        tx = primary.time_mjd
        ty = secondary.time_mjd
        scale = sx * sy

        lags = np.arange(
            self.config.dcf_min_lag_days,
            self.config.dcf_max_lag_days + 0.5 * self.config.dcf_lag_step_days,
            self.config.dcf_lag_step_days,
            dtype=float,
        )
        half_bin = 0.5 * self.config.dcf_bin_width_days
        corr = np.full(lags.shape, np.nan, dtype=float)

        # Chunked vectorized UDCF to remain tractable for dense solar cadences.
        chunk = 256
        for i, lag in enumerate(lags):
            weighted_sum = 0.0
            count = 0
            for start in range(0, tx.size, chunk):
                stop = min(start + chunk, tx.size)
                dt = ty[None, :] - tx[start:stop, None]
                mask = np.abs(dt - lag) <= half_bin
                if not np.any(mask):
                    continue
                products = (x[start:stop, None] * y[None, :]) / scale
                selected = products[mask]
                weighted_sum += float(np.sum(selected))
                count += int(selected.size)
            if count:
                corr[i] = weighted_sum / count

        finite = np.isfinite(corr)
        if not np.any(finite):
            raise InsufficientDataError("DCF produced no finite lag bins")

        peak_idx = int(np.nanargmax(corr))
        return CrossCorrelationResult(
            lags_days=lags,
            correlation=corr,
            lag_at_max=float(lags[peak_idx]),
            max_correlation=float(corr[peak_idx]),
        )
