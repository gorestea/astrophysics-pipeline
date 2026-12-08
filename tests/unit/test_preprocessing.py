"""Unit tests for preprocessing."""

from __future__ import annotations

import numpy as np

from abastumani_pipeline.adapters.config import AnalysisConfig, TelescopeConfig
from abastumani_pipeline.domain.models import TimeSeries
from abastumani_pipeline.services.preprocessing import PreprocessingService


def test_mad_clip_rejects_outliers() -> None:
    time = np.arange(20, dtype=float)
    values = np.ones(20, dtype=float)
    values[10] = 50.0
    series = TimeSeries(time_mjd=time, values=values, label="t")
    service = PreprocessingService(AnalysisConfig(clip_method="mad", clip_threshold=3.0))
    result = service.clean(series)
    assert result.rejected_points == 1
    assert len(result.cleaned) == 19


def test_magnitude_to_flux_conversion() -> None:
    series = TimeSeries(
        time_mjd=np.array([1.0, 2.0]),
        values=np.array([0.0, 5.0]),
        uncertainties=np.array([0.01, 0.02]),
        unit="mag",
    )
    service = PreprocessingService(
        AnalysisConfig(clip_method="mad", clip_threshold=100.0, convert_mag_to_flux=True),
        TelescopeConfig(zero_point_flux_mjy=3631.0),
    )
    cleaned = service.clean(series).cleaned
    assert cleaned.unit == "mJy"
    assert np.isclose(cleaned.values[0], 3631.0)
    assert cleaned.values[1] < cleaned.values[0]
