"""Open solar-data fetch stub with synthetic fallback."""

from __future__ import annotations

import logging
from dataclasses import dataclass

from abastumani_pipeline.adapters.solar_synthetic import SolarOscillationSyntheticLoader
from abastumani_pipeline.domain.models import TimeSeries

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class SolarFetchResult:
    """Outcome of a solar remote fetch attempt."""

    primary: TimeSeries
    secondary: TimeSeries | None
    source: str
    used_fallback: bool
    warning: str | None = None


@dataclass(slots=True)
class SolarRemoteLoader:
    """Attempt SDO/AIA-style retrieval; fall back to synthetic dual channels."""

    seed: int = 1711
    prefer: str = "auto"  # auto | sdo | synthetic

    def fetch(self) -> SolarFetchResult:
        if self.prefer == "synthetic":
            return self._fallback("synthetic requested")

        if self.prefer in {"auto", "sdo"}:
            try:
                return self._fetch_sdo()
            except Exception as exc:  # noqa: BLE001
                logger.warning("SDO/AIA fetch failed: %s", exc)
                return self._fallback(str(exc))

        return self._fallback("no remote backend selected")

    def _fallback(self, reason: str) -> SolarFetchResult:
        primary, secondary = SolarOscillationSyntheticLoader(seed=self.seed).load_pair()
        warning = (
            f"Remote solar fetch unavailable ({reason}); "
            "using synthetic dual-channel corona-like series"
        )
        logger.warning(warning)
        return SolarFetchResult(
            primary=primary,
            secondary=secondary,
            source="synthetic-solar",
            used_fallback=True,
            warning=warning,
        )

    def _fetch_sdo(self) -> SolarFetchResult:
        # Optional dependency path: sunpy is not required for offline demos.
        # When available, this hook can be extended to cutout / AIA light curves.
        try:
            import sunpy  # noqa: F401
        except ImportError as exc:
            raise RuntimeError(
                "sunpy is not installed; install optional solar extras to enable SDO fetch"
            ) from exc
        raise RuntimeError("SDO/AIA live cutout wiring is reserved for observatory-specific configs")
