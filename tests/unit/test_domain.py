"""Domain model validation tests."""

from __future__ import annotations

import numpy as np
import pytest

from abastumani_pipeline.domain.errors import TimeSeriesValidationError
from abastumani_pipeline.domain.models import TimeSeries


def test_time_series_sorts_and_rejects_duplicates() -> None:
    series = TimeSeries(
        time_mjd=np.array([3.0, 1.0, 2.0]),
        values=np.array([30.0, 10.0, 20.0]),
    )
    assert np.allclose(series.time_mjd, [1.0, 2.0, 3.0])
    assert np.allclose(series.values, [10.0, 20.0, 30.0])

    with pytest.raises(TimeSeriesValidationError):
        TimeSeries(time_mjd=np.array([1.0, 1.0]), values=np.array([1.0, 2.0]))
