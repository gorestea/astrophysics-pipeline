"""Immutable domain models for astrophysical time-series analysis."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np
from numpy.typing import NDArray

from abastumani_pipeline.domain.errors import TimeSeriesValidationError


@dataclass(frozen=True, slots=True)
class TimeSeries:
    """Unevenly sampled astrophysical time series in Modified Julian Date."""

    time_mjd: NDArray[np.floating[Any]]
    values: NDArray[np.floating[Any]]
    uncertainties: NDArray[np.floating[Any]] | None = None
    label: str = "series"
    unit: str = "arbitrary"
    meta: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        time = np.asarray(self.time_mjd, dtype=float)
        values = np.asarray(self.values, dtype=float)

        if time.ndim != 1 or values.ndim != 1:
            raise TimeSeriesValidationError("time and values must be one-dimensional")
        if time.size != values.size:
            raise TimeSeriesValidationError("time and values must have equal length")
        if time.size == 0:
            raise TimeSeriesValidationError("time series must contain at least one sample")
        if not np.all(np.isfinite(time)) or not np.all(np.isfinite(values)):
            raise TimeSeriesValidationError("time series contains non-finite values")

        order = np.argsort(time)
        time_sorted = time[order]
        values_sorted = values[order]

        if time_sorted.size > 1 and np.any(np.diff(time_sorted) == 0):
            raise TimeSeriesValidationError("duplicate MJD timestamps are not allowed")

        uncertainties: NDArray[np.floating[Any]] | None
        if self.uncertainties is None:
            uncertainties = None
        else:
            err = np.asarray(self.uncertainties, dtype=float)
            if err.shape != values.shape:
                raise TimeSeriesValidationError("uncertainties must match values shape")
            if not np.all(np.isfinite(err)):
                raise TimeSeriesValidationError("uncertainties contain non-finite values")
            uncertainties = err[order]

        object.__setattr__(self, "time_mjd", time_sorted)
        object.__setattr__(self, "values", values_sorted)
        object.__setattr__(self, "uncertainties", uncertainties)

    def __len__(self) -> int:
        return int(self.time_mjd.size)

    @property
    def span_days(self) -> float:
        """Temporal baseline in days."""
        if len(self) < 2:
            return 0.0
        return float(self.time_mjd[-1] - self.time_mjd[0])

    def with_mask(self, mask: NDArray[np.bool_], *, label: str | None = None) -> TimeSeries:
        """Return a filtered copy keeping only points where ``mask`` is True."""
        mask_arr = np.asarray(mask, dtype=bool)
        if mask_arr.shape != self.values.shape:
            raise TimeSeriesValidationError("mask shape must match series length")
        return TimeSeries(
            time_mjd=self.time_mjd[mask_arr],
            values=self.values[mask_arr],
            uncertainties=None if self.uncertainties is None else self.uncertainties[mask_arr],
            label=label or self.label,
            unit=self.unit,
            meta=dict(self.meta),
        )


@dataclass(frozen=True, slots=True)
class ActivityEvent:
    """Contiguous elevated-activity interval derived from Bayesian Blocks."""

    event_id: int
    t_start_mjd: float
    t_stop_mjd: float
    t_peak_mjd: float
    peak_value: float
    baseline: float
    amplitude: float
    rise_days: float
    decay_days: float
    n_points: int

    @property
    def duration_days(self) -> float:
        return float(self.t_stop_mjd - self.t_start_mjd)


@dataclass(frozen=True, slots=True)
class PeriodogramResult:
    """Lomb–Scargle periodogram with false-alarm probability for the peak."""

    frequency: NDArray[np.floating[Any]]
    power: NDArray[np.floating[Any]]
    peak_frequency: float
    peak_power: float
    peak_period_days: float
    false_alarm_probability: float
    fap_threshold_power: float
    fap_level: float = 0.01


@dataclass(frozen=True, slots=True)
class CrossCorrelationResult:
    """Discrete cross-correlation function between two uneven series."""

    lags_days: NDArray[np.floating[Any]]
    correlation: NDArray[np.floating[Any]]
    lag_at_max: float
    max_correlation: float


@dataclass(frozen=True, slots=True)
class PipelineResult:
    """Aggregate products of a full analysis run."""

    series: TimeSeries
    cleaned: TimeSeries
    events: tuple[ActivityEvent, ...]
    periodogram: PeriodogramResult
    cross_correlation: CrossCorrelationResult | None
    rejected_points: int
    secondary: TimeSeries | None = None
