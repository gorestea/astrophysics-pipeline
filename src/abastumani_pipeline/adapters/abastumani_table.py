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

        meta: dict[str, object] = {
            "source_path": str(path.resolve()),
            "format": "abastumani_photometry",
            "filter": "R",
            "telescope": "Abastumani 70-cm Meniscus",
        }
        if "seeing" in data:
            meta["seeing_median"] = float(np.nanmedian(data["seeing"][mask]))
        if "airmass" in data:
            meta["airmass_median"] = float(np.nanmedian(data["airmass"][mask]))

        return TimeSeries(
            time_mjd=data["mjd"][mask],
            values=data["mag_r"][mask],
            uncertainties=None if err is None else err[mask],
            label=self.target_name or path.stem,
            unit="mag",
            meta=meta,
        )

    @staticmethod
    def _read(path: Path) -> pd.DataFrame:
        sep = r"\s+" if path.suffix.lower() in {".txt", ".dat"} else ","
        try:
            return pd.read_csv(path, sep=sep, engine="python", comment="#")
        except Exception as exc:  # noqa: BLE001
            raise TimeSeriesValidationError(f"failed to parse Abastumani table: {exc}") from exc
