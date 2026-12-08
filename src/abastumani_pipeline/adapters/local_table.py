"""Local CSV/TXT table loader for generic and Abastumani-like photometry."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from abastumani_pipeline.domain.errors import TimeSeriesValidationError
from abastumani_pipeline.domain.models import TimeSeries

_TIME_ALIASES = ("mjd", "time_mjd", "time", "bjd", "jd")
_VALUE_ALIASES = ("value", "flux", "mag_r", "magnitude_r", "mag", "intensity")
_ERROR_ALIASES = ("err", "error", "mag_err", "err_r", "uncertainty", "sigma")


@dataclass(slots=True)
class LocalTableLoader:
    """Parses a delimited table into a :class:`TimeSeries`."""

    path: Path
    label: str | None = None
    unit: str = "arbitrary"

    def load(self) -> TimeSeries:
        path = Path(self.path)
        if not path.exists():
            raise TimeSeriesValidationError(f"table not found: {path}")

        frame = self._read_frame(path)
        columns = {str(col).strip().lower(): col for col in frame.columns}
        time_col = self._resolve_column(columns, _TIME_ALIASES, "time")
        value_col = self._resolve_column(columns, _VALUE_ALIASES, "value")
        err_col = self._resolve_optional(columns, _ERROR_ALIASES)

        time = pd.to_numeric(frame[time_col], errors="coerce").to_numpy(dtype=float)
        values = pd.to_numeric(frame[value_col], errors="coerce").to_numpy(dtype=float)
        mask = np_isfinite_pair(time, values)
        uncertainties = None
        if err_col is not None:
            err = pd.to_numeric(frame[err_col], errors="coerce").to_numpy(dtype=float)
            mask &= np.isfinite(err)
            uncertainties = err[mask]

        meta = {"source_path": str(path.resolve())}
        for optional in ("seeing", "airmass"):
            if optional in columns:
                meta[optional] = "present"

        return TimeSeries(
            time_mjd=time[mask],
            values=values[mask],
            uncertainties=uncertainties,
            label=self.label or path.stem,
            unit=self.unit,
            meta=meta,
        )

    @staticmethod
    def _read_frame(path: Path) -> pd.DataFrame:
        sep = r"\s+" if path.suffix.lower() in {".txt", ".dat"} else ","
        try:
            return pd.read_csv(path, sep=sep, engine="python")
        except Exception as exc:  # noqa: BLE001 - surface as domain error
            raise TimeSeriesValidationError(f"failed to parse table {path}: {exc}") from exc

    @staticmethod
    def _resolve_column(columns: dict[str, object], aliases: tuple[str, ...], kind: str) -> object:
        for alias in aliases:
            if alias in columns:
                return columns[alias]
        raise TimeSeriesValidationError(f"could not find a {kind} column; looked for {aliases}")

    @staticmethod
    def _resolve_optional(columns: dict[str, object], aliases: tuple[str, ...]) -> object | None:
        for alias in aliases:
            if alias in columns:
                return columns[alias]
        return None


def np_isfinite_pair(a: object, b: object):
    import numpy as np

    return np.isfinite(a) & np.isfinite(b)
