"""Kanobili-like synthetic blazar photometry for Mrk 421 demos."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from abastumani_pipeline.domain.models import TimeSeries


@dataclass(slots=True)
class KanobiliBlazarSyntheticLoader:
    """Simulate night-only R-band monitoring with weather and moon gaps.

    The generator is tuned for Abastumani 70-cm meniscus observing cadence and
    produces Mrk 421–like variability with flares suitable for Bayesian Blocks.
    """

    seed: int = 421
    n_nights: int = 160
    target_name: str = "Mrk 421"
    baseline_mag: float = 13.2
    qpo_period_days: float = 21.0

    def load(self) -> TimeSeries:
        primary, _ = self.load_pair()
        return primary

    def load_pair(self) -> tuple[TimeSeries, TimeSeries]:
        rng = np.random.default_rng(self.seed)
        nights = np.arange(self.n_nights, dtype=float)

        # Weather downtime (~20%) and bright-moon avoidance.
        weather_ok = rng.random(self.n_nights) > 0.20
        moon_phase = (nights % 29.530588) / 29.530588
        moon_ok = (moon_phase > 0.15) & (moon_phase < 0.85)
        retained = nights[weather_ok & moon_ok]

        times: list[float] = []
        for night in retained:
            # Night window roughly 0.65 day length at Caucasus latitudes (simplified).
            n_exp = int(rng.integers(2, 6))
            # Sample near local midnight with small intra-night scatter.
            offsets = rng.uniform(-0.18, 0.18, size=n_exp)
            times.extend((58000.0 + night + offsets).tolist())

        time_mjd = np.sort(np.asarray(times, dtype=float))
        qpo = 0.18 * np.sin(2.0 * np.pi * time_mjd / self.qpo_period_days)
        red_noise = self._red_noise(time_mjd.size, rng, amp=0.08)
        flares = self._flares(time_mjd, rng)
        seeing = rng.uniform(1.2, 2.8, size=time_mjd.size)
        phot_noise = rng.normal(0.0, 0.03 + 0.01 * (seeing - 1.2), size=time_mjd.size)

        # Magnitudes: flares appear as brightenings (smaller mag).
        mag = self.baseline_mag - qpo - red_noise - flares + phot_noise
        err = np.clip(0.02 + 0.015 * (seeing - 1.0), 0.015, 0.08)

        primary = TimeSeries(
            time_mjd=time_mjd,
            values=mag,
            uncertainties=err,
            label=self.target_name,
            unit="mag",
            meta={
                "telescope": "Abastumani 70-cm Meniscus",
                "filter": "R",
                "site": "Mount Kanobili",
                "generator": "KanobiliBlazarSyntheticLoader",
                "seed": self.seed,
                "seeing_arcsec_mean": float(np.mean(seeing)),
            },
        )

        # Synthetic "harder band" proxy for DCF (e.g. X-ray / alternate filter).
        lag_days = 2.5
        secondary_mag = (
            self.baseline_mag
            - 0.18 * np.sin(2.0 * np.pi * (time_mjd - lag_days) / self.qpo_period_days)
            - 0.7 * flares
            + rng.normal(0.0, 0.04, size=time_mjd.size)
        )
        secondary = TimeSeries(
            time_mjd=time_mjd + rng.normal(0.0, 0.005, size=time_mjd.size),
            values=secondary_mag,
            uncertainties=np.full_like(secondary_mag, 0.035),
            label=f"{self.target_name} secondary band",
            unit="mag",
            meta={"lag_days": lag_days, "seed": self.seed},
        )
        return primary, secondary

    @staticmethod
    def _red_noise(n: int, rng: np.random.Generator, amp: float) -> np.ndarray:
        white = rng.normal(0.0, 1.0, size=n)
        kernel = np.exp(-np.arange(n) / 8.0)
        kernel /= np.sum(kernel)
        smooth = np.convolve(white, kernel, mode="same")
        return amp * smooth / (np.std(smooth) + 1e-12)

    @staticmethod
    def _flares(time_mjd: np.ndarray, rng: np.random.Generator) -> np.ndarray:
        flares = np.zeros_like(time_mjd)
        n_flares = int(rng.integers(3, 6))
        centers = rng.choice(time_mjd, size=n_flares, replace=False)
        for center in centers:
            amp = float(rng.uniform(0.35, 0.95))
            rise = float(rng.uniform(0.8, 1.8))
            decay = float(rng.uniform(1.5, 4.0))
            dt = time_mjd - center
            profile = np.where(
                dt < 0.0,
                amp * np.exp(dt / rise),
                amp * np.exp(-dt / decay),
            )
            flares += profile
        return flares
