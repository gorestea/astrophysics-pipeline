"""Local table loader for solar intensity / velocity-like series."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from abastumani_pipeline.domain.errors import TimeSeriesValidationError
from abastumani_pipeline.domain.models import TimeSeries

_TIME_ALIASES = ("mjd", "time_mjd", "time", "t_days", "jd")
_VALUE_ALIASES = ("value", "intensity", "flux", "dn", "velocity", "v")
_ERROR_ALIASES = ("err", "error", "uncertainty", "sigma")


@dataclass(slots=True)
class SolarSeriesLoader:
    """Parse a solar time-series table without magnitude conversion assumptions."""

    path: Path
    label: str | None = None
    unit: str = "DN/s"

    def load(self) -> TimeSeries:
        path = Path(self.path)
        if not path.exists():
            raise TimeSeriesValidationError(f"solar table not found: {path}")

        sep = r"\s+" if path.suffix.lower() in {".txt", ".dat"} else ","
        try:
            frame = pd.read_csv(path, sep=sep, engine="python", comment="#")
        except Exception as exc:  # noqa: BLE001
            raise TimeSeriesValidationError(f"failed to parse solar table: {exc}") from exc

        columns = {str(c).strip().lower(): c for c in frame.columns}
        time_col = self._require(columns, _TIME_ALIASES, "time")
        value_col = self._require(columns, _VALUE_ALIASES, "value")
        err_col = next((columns[a] for a in _ERROR_ALIASES if a in columns), None)

        time = pd.to_numeric(frame[time_col], errors="coerce").to_numpy(dtype=float)
        values = pd.to_numeric(frame[value_col], errors="coerce").to_numpy(dtype=float)
        mask = np.isfinite(time) & np.isfinite(values)
        uncertainties = None
        if err_col is not None:
            err = pd.to_numeric(frame[err_col], errors="coerce").to_numpy(dtype=float)
            mask &= np.isfinite(err)
            uncertainties = err[mask]

        return TimeSeries(
            time_mjd=time[mask],
            values=values[mask],
            uncertainties=uncertainties,
            label=self.label or path.stem,
            unit=self.unit,
            meta={"source_path": str(path.resolve()), "domain": "solar"},
        )

    @staticmethod
    def _require(columns: dict[str, object], aliases: tuple[str, ...], kind: str) -> object:
        for alias in aliases:
            if alias in columns:
                return columns[alias]
        raise TimeSeriesValidationError(f"missing {kind} column; expected one of {aliases}")
