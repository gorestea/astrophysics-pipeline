"""Parser for Abastumani Observatory photometric tables."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from abastumani_pipeline.domain.errors import TimeSeriesValidationError
from abastumani_pipeline.domain.models import TimeSeries


@dataclass(slots=True)
class AbastumaniPhotometryLoader:
    """Load tables shaped as (MJD, Magnitude_R, Mag_Err[, Seeing, Airmass])."""

    path: Path
    target_name: str | None = None

    def load(self) -> TimeSeries:
        path = Path(self.path)
        if not path.exists():
            raise TimeSeriesValidationError(f"Abastumani table not found: {path}")

        frame = self._read(path)
        rename_map = {
            "mjd": "mjd",
            "jd": "mjd",
            "bjd": "mjd",
            "magnitude_r": "mag_r",
            "mag_r": "mag_r",
            "mag": "mag_r",
            "mag_err": "err_r",
            "err_r": "err_r",
            "err": "err_r",
            "seeing": "seeing",
            "airmass": "airmass",
        }
        normalized = {str(c).strip().lower(): c for c in frame.columns}
        data: dict[str, np.ndarray] = {}
        for alias, canonical in rename_map.items():
            if alias in normalized and canonical not in data:
                col = normalized[alias]
                data[canonical] = pd.to_numeric(frame[col], errors="coerce").to_numpy(dtype=float)

        if "mjd" not in data or "mag_r" not in data:
            raise TimeSeriesValidationError(
                "Abastumani table requires MJD and Magnitude_R (or Mag_R) columns"
            )

        mask = np.isfinite(data["mjd"]) & np.isfinite(data["mag_r"])
        err = data.get("err_r")
        if err is not None:
            mask &= np.isfinite(err)

        mjd = data["mjd"][mask]
        mag = data["mag_r"][mask]
        err_masked = None if err is None else err[mask]

        # Survey exports often repeat the same MJD; average those epochs.
        mjd, mag, err_masked, n_dup_groups = self._average_duplicate_epochs(mjd, mag, err_masked)

        meta: dict[str, object] = {
            "source_path": str(path.resolve()),
            "format": "abastumani_photometry",
            "filter": "R",
            "telescope": "Abastumani 70-cm Meniscus",
            "duplicate_epochs_averaged": n_dup_groups,
        }
        if "seeing" in data:
            meta["seeing_median"] = float(np.nanmedian(data["seeing"][mask]))
        if "airmass" in data:
            meta["airmass_median"] = float(np.nanmedian(data["airmass"][mask]))

        return TimeSeries(
            time_mjd=mjd,
            values=mag,
            uncertainties=err_masked,
            label=self.target_name or path.stem,
            unit="mag",
            meta=meta,
        )

    @staticmethod
    def _average_duplicate_epochs(
        mjd: np.ndarray,
        mag: np.ndarray,
        err: np.ndarray | None,
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray | None, int]:
        order = np.argsort(mjd)
        mjd_s = mjd[order]
        mag_s = mag[order]
        err_s = None if err is None else err[order]

        uniq_mjd: list[float] = []
        uniq_mag: list[float] = []
        uniq_err: list[float] = []
        n_groups = 0
        i = 0
        while i < mjd_s.size:
            j = i + 1
            while j < mjd_s.size and mjd_s[j] == mjd_s[i]:
                j += 1
            if j - i > 1:
                n_groups += 1
            uniq_mjd.append(float(mjd_s[i]))
            uniq_mag.append(float(np.mean(mag_s[i:j])))
            if err_s is not None:
                # Root-mean-square of uncertainties for the averaged epoch.
                uniq_err.append(float(np.sqrt(np.mean(np.square(err_s[i:j])))))
            i = j

        return (
            np.asarray(uniq_mjd, dtype=float),
            np.asarray(uniq_mag, dtype=float),
            None if err is None else np.asarray(uniq_err, dtype=float),
            n_groups,
        )

    @staticmethod
    def _read(path: Path) -> pd.DataFrame:
        sep = r"\s+" if path.suffix.lower() in {".txt", ".dat"} else ","
        try:
            return pd.read_csv(path, sep=sep, engine="python", comment="#")
        except Exception as exc:  # noqa: BLE001
            raise TimeSeriesValidationError(f"failed to parse Abastumani table: {exc}") from exc
