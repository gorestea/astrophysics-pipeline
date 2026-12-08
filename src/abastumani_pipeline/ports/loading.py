"""Loading port for astrophysical time series."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from abastumani_pipeline.domain.models import TimeSeries


@runtime_checkable
class TimeSeriesLoader(Protocol):
    """Loads a primary time series from an external source."""

    def load(self) -> TimeSeries:
        """Return a validated time series."""
        ...
