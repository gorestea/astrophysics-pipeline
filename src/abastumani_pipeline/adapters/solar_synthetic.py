"""Synthetic uneven solar / coronal oscillation series for offline demos."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from abastumani_pipeline.domain.models import TimeSeries


@dataclass(slots=True)
class SolarOscillationSyntheticLoader:
    """Generate dual-channel corona-like intensity series with gaps and QPOs.

    Channel A and B share a common quasi-period with a configured propagation lag,
    matching the DCF-focused workflow used in solar wave studies.
    """

    seed: int = 1711
    duration_days: float = 0.75
    cadence_minutes: float = 1.0
    qpo_period_minutes: float = 15.0
    lag_minutes: float = 6.0
    gap_fraction: float = 0.12

    def load(self) -> TimeSeries:
        primary, _ = self.load_pair()
        return primary

    def load_pair(self) -> tuple[TimeSeries, TimeSeries]:
        rng = np.random.default_rng(self.seed)
        dt_days = self.cadence_minutes / (24.0 * 60.0)
        n = int(self.duration_days / dt_days)
        time = np.arange(n, dtype=float) * dt_days

        keep = rng.random(n) > self.gap_fraction
        # Occasional larger downlink / eclipse style gaps.
        for _ in range(2):
            start = int(rng.integers(0, max(n - 40, 1)))
            keep[start : start + int(rng.integers(8, 20))] = False
        time = time[keep]

        period_days = self.qpo_period_minutes / (24.0 * 60.0)
        lag_days = self.lag_minutes / (24.0 * 60.0)
        carrier = 100.0
        amp = 12.0
        qpo_a = amp * np.sin(2.0 * np.pi * time / period_days)
        # Mild activity bursts keep Bayesian Blocks useful without drowning the QPO.
        bursts = 0.25 * self._bursts(time, rng)
        noise_a = rng.normal(0.0, 0.25, size=time.size)
        values_a = carrier + qpo_a + bursts + noise_a

        # Exact delayed copy of the coherent component + independent noise.
        qpo_b = amp * np.sin(2.0 * np.pi * (time - lag_days) / period_days)
        values_b = carrier + qpo_b + 0.15 * bursts + rng.normal(0.0, 0.25, size=time.size)

        primary = TimeSeries(
            time_mjd=58000.0 + time,
            values=values_a,
            uncertainties=np.full_like(values_a, 0.6),
            label="SDO/AIA-like channel A",
            unit="DN/s",
            meta={
                "generator": "SolarOscillationSyntheticLoader",
                "qpo_period_minutes": self.qpo_period_minutes,
                "seed": self.seed,
            },
        )
        # Keep an identical time grid so DCF isolates the injected lag cleanly.
        secondary = TimeSeries(
            time_mjd=58000.0 + time,
            values=values_b,
            uncertainties=np.full_like(values_b, 0.7),
            label="SDO/AIA-like channel B",
            unit="DN/s",
            meta={
                "lag_minutes": self.lag_minutes,
                "seed": self.seed,
            },
        )
        return primary, secondary

    @staticmethod
    def _bursts(time: np.ndarray, rng: np.random.Generator) -> np.ndarray:
        bursts = np.zeros_like(time)
        centers = rng.choice(time, size=3, replace=False)
        for center in centers:
            amp = float(rng.uniform(6.0, 14.0))
            width = float(rng.uniform(0.02, 0.06))
            bursts += amp * np.exp(-0.5 * ((time - center) / width) ** 2)
        return bursts
