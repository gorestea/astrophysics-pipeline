"""Analysis ports for segmentation, periodograms, and cross-correlation."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from abastumani_pipeline.domain.models import (
    ActivityEvent,
    CrossCorrelationResult,
    PeriodogramResult,
    TimeSeries,
)


@runtime_checkable
class ActivitySegmenter(Protocol):
    """Detects elevated activity intervals in a cleaned series."""

    def detect(self, series: TimeSeries) -> tuple[ActivityEvent, ...]:
        ...


@runtime_checkable
class PeriodicityAnalyzer(Protocol):
    """Computes a Lomb–Scargle periodogram with FAP metadata."""

    def analyze(self, series: TimeSeries) -> PeriodogramResult:
        ...


@runtime_checkable
class CrossCorrelator(Protocol):
    """Computes a discrete cross-correlation between two series."""

    def correlate(self, primary: TimeSeries, secondary: TimeSeries) -> CrossCorrelationResult:
        ...
