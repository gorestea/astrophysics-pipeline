"""Remote open-data fetch for Mrk 421 with synthetic fallback."""

from __future__ import annotations

import logging
from dataclasses import dataclass

from abastumani_pipeline.adapters.blazar_synthetic import KanobiliBlazarSyntheticLoader
from abastumani_pipeline.domain.models import TimeSeries

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class Mrk421FetchResult:
    """Outcome of a remote fetch attempt."""

    series: TimeSeries
    secondary: TimeSeries | None
    source: str
    used_fallback: bool
    warning: str | None = None


@dataclass(slots=True)
class Mrk421RemoteLoader:
    """Try ZTF / TESS open data; fall back to Kanobili-like synthetic photometry."""

    seed: int = 421
    prefer: str = "auto"  # auto | ztf | tess | synthetic

    def fetch(self) -> Mrk421FetchResult:
        if self.prefer == "synthetic":
            return self._fallback("synthetic requested")

        errors: list[str] = []
        if self.prefer in {"auto", "ztf"}:
            try:
                series = self._fetch_ztf()
                return Mrk421FetchResult(
                    series=series,
                    secondary=None,
                    source="ZTF",
                    used_fallback=False,
                )
            except Exception as exc:  # noqa: BLE001 - intentional remote resilience
                errors.append(f"ZTF: {exc}")
                logger.warning("ZTF fetch failed: %s", exc)

        if self.prefer in {"auto", "tess"}:
            try:
                series = self._fetch_tess()
                return Mrk421FetchResult(
                    series=series,
                    secondary=None,
                    source="TESS",
                    used_fallback=False,
                )
            except Exception as exc:  # noqa: BLE001
                errors.append(f"TESS: {exc}")
                logger.warning("TESS fetch failed: %s", exc)

        detail = "; ".join(errors) if errors else "no remote backend selected"
        return self._fallback(detail)

    def _fallback(self, reason: str) -> Mrk421FetchResult:
        primary, secondary = KanobiliBlazarSyntheticLoader(seed=self.seed).load_pair()
        warning = f"Remote fetch unavailable ({reason}); using Kanobili synthetic Mrk 421 series"
        logger.warning(warning)
        return Mrk421FetchResult(
            series=primary,
            secondary=secondary,
            source="synthetic-kanobili",
            used_fallback=True,
            warning=warning,
        )

    def _fetch_ztf(self) -> TimeSeries:
        from astroquery.ztf import ZTFClass

        ztf = ZTFClass()
        # Mrk 421 coordinates (J2000).
        table = ztf.query_region(
            coordinates="11h04m27.31s +38d12m31.8s",
            radius="0.05deg",
            programid=1,
        )
        if table is None or len(table) == 0:
            raise RuntimeError("empty ZTF result")

        frame = table.to_pandas()
        r_band = frame[frame["filtercode"].astype(str).str.contains("zr", case=False, na=False)]
        if r_band.empty:
            r_band = frame
        return TimeSeries(
            time_mjd=r_band["mjd"].to_numpy(dtype=float),
            values=r_band["mag"].to_numpy(dtype=float),
            uncertainties=r_band["magerr"].to_numpy(dtype=float)
            if "magerr" in r_band.columns
            else None,
            label="Mrk 421",
            unit="mag",
            meta={"source": "ZTF", "filter": "r"},
        )

    def _fetch_tess(self) -> TimeSeries:
        import lightkurve as lk

        search = lk.search_lightcurve("Mrk 421", mission="TESS")
        if search is None or len(search) == 0:
            raise RuntimeError("empty TESS search")
        lc = search[0].download()
        if lc is None:
            raise RuntimeError("TESS download returned no light curve")
        lc = lc.remove_nans()
        time = lc.time.value
        # Convert BTJD-ish times to a relative MJD-like axis for analysis demos.
        # Absolute conversion can be refined when sector metadata is available.
        time_mjd = time + 2457000.0 - 2400000.5
        flux = lc.flux.value.astype(float)
        # Convert normalized flux to a magnitude-like relative scale for shared tools.
        mag = -2.5 * np_log10_safe(flux / float(np_nanmedian(flux)))
        return TimeSeries(
            time_mjd=time_mjd.astype(float),
            values=mag,
            uncertainties=None,
            label="Mrk 421",
            unit="mag",
            meta={"source": "TESS"},
        )


def np_log10_safe(values):
    import numpy as np

    arr = np.asarray(values, dtype=float)
    return np.log10(np.clip(arr, 1e-12, None))


def np_nanmedian(values) -> float:
    import numpy as np

    return float(np.nanmedian(np.asarray(values, dtype=float)))
