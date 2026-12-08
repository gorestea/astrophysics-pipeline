"""Cleaning and optional photometric scaling of uneven time series."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from abastumani_pipeline.adapters.config import AnalysisConfig, TelescopeConfig
from abastumani_pipeline.domain.models import TimeSeries


@dataclass(frozen=True, slots=True)
class CleaningResult:
    """Outcome of a preprocessing pass."""

    cleaned: TimeSeries
    rejected_points: int


class PreprocessingService:
    """Applies robust outlier rejection and optional magnitude-to-flux conversion."""

    def __init__(
        self,
        analysis: AnalysisConfig | None = None,
        telescope: TelescopeConfig | None = None,
    ) -> None:
        self._analysis = analysis or AnalysisConfig()
        self._telescope = telescope or TelescopeConfig()

    def clean(self, series: TimeSeries) -> CleaningResult:
        mask = self._build_keep_mask(series.values)
        cleaned = series.with_mask(mask)
        if self._analysis.convert_mag_to_flux:
            cleaned = self._magnitudes_to_flux(cleaned)
        rejected = len(series) - len(cleaned)
        return CleaningResult(cleaned=cleaned, rejected_points=rejected)

    def _build_keep_mask(self, values: np.ndarray) -> np.ndarray:
        threshold = self._analysis.clip_threshold
        if self._analysis.clip_method == "sigma":
            center = float(np.mean(values))
            scale = float(np.std(values, ddof=1)) if values.size > 1 else 0.0
            if scale == 0.0:
                return np.ones(values.shape, dtype=bool)
            return np.abs(values - center) <= threshold * scale

        median = float(np.median(values))
        abs_dev = np.abs(values - median)
        mad = float(np.median(abs_dev))
        # Consistency constant for asymptotic normality of MAD.
        sigma = 1.4826 * mad
        # Plateaus yield MAD=0 even when sparse spikes exist; fall back to STD.
        if sigma == 0.0:
            sigma = float(np.std(values, ddof=1)) if values.size > 1 else 0.0
        if sigma == 0.0:
            return np.ones(values.shape, dtype=bool)
        return abs_dev <= threshold * sigma

    def _magnitudes_to_flux(self, series: TimeSeries) -> TimeSeries:
        zp = self._telescope.zero_point_flux_mjy
        flux = zp * 10.0 ** (-0.4 * series.values)
        uncertainties: np.ndarray | None = None
        if series.uncertainties is not None:
            # Standard photometric error propagation: dF/F = 0.4 * ln(10) * dmag
            uncertainties = flux * 0.4 * np.log(10.0) * series.uncertainties
        meta = dict(series.meta)
        meta["converted_from"] = "magnitude"
        meta["zero_point_flux_mjy"] = zp
        return TimeSeries(
            time_mjd=series.time_mjd,
            values=flux,
            uncertainties=uncertainties,
            label=series.label,
            unit="mJy",
            meta=meta,
        )
