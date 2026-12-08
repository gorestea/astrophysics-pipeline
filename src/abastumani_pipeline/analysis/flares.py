"""Bayesian Blocks activity segmentation for uneven time series."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from astropy.stats import bayesian_blocks

from abastumani_pipeline.adapters.config import AnalysisConfig
from abastumani_pipeline.domain.errors import InsufficientDataError
from abastumani_pipeline.domain.models import ActivityEvent, TimeSeries


@dataclass(slots=True)
class BayesianBlocksSegmenter:
    """Segments elevated activity using Bayesian Blocks edge finding."""

    config: AnalysisConfig | None = None

    def __post_init__(self) -> None:
        self.config = self.config or AnalysisConfig()

    def detect(self, series: TimeSeries) -> tuple[ActivityEvent, ...]:
        if len(series) < self.config.min_block_points * 2:
            raise InsufficientDataError(
                f"need at least {self.config.min_block_points * 2} points for segmentation"
            )

        edges = bayesian_blocks(
            series.time_mjd,
            series.values,
            fitness="measures",
            ncp_prior=self.config.bayesian_ncp_prior,
        )
        baseline = float(np.median(series.values))
        events: list[ActivityEvent] = []
        event_id = 1

        for left, right in zip(edges[:-1], edges[1:], strict=True):
            mask = (series.time_mjd >= left) & (series.time_mjd < right)
            # Include the final edge point in the last block.
            if np.isclose(right, edges[-1]):
                mask = (series.time_mjd >= left) & (series.time_mjd <= right)
            n_points = int(np.count_nonzero(mask))
            if n_points < self.config.min_block_points:
                continue

            block_time = series.time_mjd[mask]
            block_values = series.values[mask]
            peak_idx = int(np.argmax(block_values))
            peak_value = float(block_values[peak_idx])
            amplitude = peak_value - baseline

            # Retain only elevated blocks relative to the global baseline.
            if amplitude <= 0:
                continue
            block_mean = float(np.mean(block_values))
            if block_mean <= baseline:
                continue

            t_peak = float(block_time[peak_idx])
            rise = float(t_peak - block_time[0])
            decay = float(block_time[-1] - t_peak)
            events.append(
                ActivityEvent(
                    event_id=event_id,
                    t_start_mjd=float(block_time[0]),
                    t_stop_mjd=float(block_time[-1]),
                    t_peak_mjd=t_peak,
                    peak_value=peak_value,
                    baseline=baseline,
                    amplitude=amplitude,
                    rise_days=rise,
                    decay_days=decay,
                    n_points=n_points,
                )
            )
            event_id += 1

        return tuple(events)
