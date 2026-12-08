"""Deterministic synthetic time-series generators for offline demos."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from abastumani_pipeline.adapters.config import AnalysisConfig
from abastumani_pipeline.domain.models import TimeSeries


@dataclass(slots=True)
class SyntheticSeriesLoader:
    """Generates a generic uneven series with flares and a quasi-period."""

    seed: int = 42
    n_nights: int = 120
    label: str = "synthetic-demo"
    include_secondary: bool = True

    def load(self) -> TimeSeries:
        primary, _ = self.load_pair()
        return primary

    def load_pair(self) -> tuple[TimeSeries, TimeSeries | None]:
        rng = np.random.default_rng(self.seed)
        # Nightly sampling with weather dropouts.
        night_starts = np.arange(self.n_nights, dtype=float)
        keep = rng.random(self.n_nights) > 0.18
        # Soft full-moon suppression every ~29.5 days.
        moon_phase = (night_starts % 29.5) / 29.5
        keep &= moon_phase > 0.12
        nights = night_starts[keep]

        # Multiple samples per retained night around local midnight.
        times: list[float] = []
        for night in nights:
            n_exp = int(rng.integers(2, 5))
            offsets = rng.uniform(-0.15, 0.15, size=n_exp)
            times.extend((night + offsets).tolist())
        time_mjd = np.sort(np.asarray(times, dtype=float))

        baseline = 12.0
        period_days = 17.0
        signal = 0.25 * np.sin(2.0 * np.pi * time_mjd / period_days)
        flares = self._inject_flares(time_mjd, rng)
        noise = rng.normal(0.0, 0.05, size=time_mjd.size)
        values = baseline + signal + flares + noise
        uncertainties = np.full_like(values, 0.04)

        primary = TimeSeries(
            time_mjd=time_mjd,
            values=values,
            uncertainties=uncertainties,
            label=self.label,
            unit="mag",
            meta={"generator": "SyntheticSeriesLoader", "seed": self.seed},
        )
        if not self.include_secondary:
            return primary, None

        # Lagged secondary channel for DCF demos (~3 day lag).
        lag = 3.0
        secondary_values = baseline + 0.25 * np.sin(
            2.0 * np.pi * (time_mjd - lag) / period_days
        )
        secondary_values = secondary_values + 0.6 * flares + rng.normal(0.0, 0.06, size=time_mjd.size)
        secondary = TimeSeries(
            time_mjd=time_mjd + rng.normal(0.0, 0.01, size=time_mjd.size),
            values=secondary_values,
            uncertainties=np.full_like(secondary_values, 0.05),
            label=f"{self.label}-secondary",
            unit="mag",
            meta={"generator": "SyntheticSeriesLoader", "lag_days": lag, "seed": self.seed},
        )
        return primary, secondary

    @staticmethod
    def _inject_flares(time_mjd: np.ndarray, rng: np.random.Generator) -> np.ndarray:
        flares = np.zeros_like(time_mjd)
        centers = rng.choice(time_mjd, size=min(4, max(1, time_mjd.size // 40)), replace=False)
        for center in centers:
            amp = float(rng.uniform(0.4, 1.1))
            width = float(rng.uniform(1.5, 3.5))
            flares += amp * np.exp(-0.5 * ((time_mjd - center) / width) ** 2)
        return flares


def default_demo_loader(config: AnalysisConfig | None = None) -> SyntheticSeriesLoader:
    """Factory for the shared-core offline demo generator."""
    seed = config.random_seed if config is not None else 42
    return SyntheticSeriesLoader(seed=seed, label="shared-core-demo")
