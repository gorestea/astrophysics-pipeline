"""Matplotlib renderer for the canonical three-panel science figure."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from abastumani_pipeline.domain.models import PipelineResult


@dataclass(slots=True)
class MatplotlibFigureRenderer:
    """Writes a publication-style three-panel figure to PNG and/or PDF."""

    dpi: int = 160

    def render(self, result: PipelineResult, output_path: Path) -> Path:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        fig, axes = plt.subplots(3, 1, figsize=(10.5, 11.0), constrained_layout=True)
        self._plot_series(axes[0], result)
        self._plot_periodogram(axes[1], result)
        self._plot_dcf(axes[2], result)

        fig.suptitle(
            f"Abastumani Time-Series Analysis — {result.cleaned.label}",
            fontsize=13,
            fontweight="bold",
        )
        fig.savefig(output_path, dpi=self.dpi)
        if output_path.suffix.lower() == ".png":
            pdf_path = output_path.with_suffix(".pdf")
            fig.savefig(pdf_path, dpi=self.dpi)
        plt.close(fig)
        return output_path

    def _plot_series(self, ax, result: PipelineResult) -> None:
        series = result.cleaned
        ax.errorbar(
            series.time_mjd,
            series.values,
            yerr=series.uncertainties,
            fmt="o",
            ms=3.0,
            color="#1f4e79",
            ecolor="#9bb4cc",
            alpha=0.85,
            label="cleaned series",
        )
        ylim = ax.get_ylim()
        for event in result.events:
            ax.axvspan(event.t_start_mjd, event.t_stop_mjd, color="#d9480f", alpha=0.18)
            ax.axvline(event.t_peak_mjd, color="#d9480f", lw=0.8, alpha=0.7)
        ax.set_ylim(ylim)
        ax.set_xlabel("MJD")
        ax.set_ylabel(series.unit)
        ax.set_title("Light curve / time series with activity blocks")
        ax.grid(True, alpha=0.25)
        ax.legend(loc="best", fontsize=8)

    def _plot_periodogram(self, ax, result: PipelineResult) -> None:
        pg = result.periodogram
        ax.plot(pg.frequency, pg.power, color="#2b8a3e", lw=1.2)
        ax.axhline(
            pg.fap_threshold_power,
            color="#c92a2a",
            ls="--",
            lw=1.0,
            label=f"FAP={pg.fap_level:g} threshold",
        )
        ax.axvline(pg.peak_frequency, color="#862e9c", ls=":", lw=1.0, label="peak frequency")
        ax.set_xlabel("Frequency [1/day]")
        ax.set_ylabel("Lomb–Scargle power")
        ax.set_title(
            f"Periodogram (P_peak={pg.peak_period_days:.2f} d, FAP={pg.false_alarm_probability:.2e})"
        )
        ax.grid(True, alpha=0.25)
        ax.legend(loc="best", fontsize=8)

    def _plot_dcf(self, ax, result: PipelineResult) -> None:
        if result.cross_correlation is None:
            ax.text(0.5, 0.5, "DCF unavailable (single series)", ha="center", va="center")
            ax.set_axis_off()
            return
        dcf = result.cross_correlation
        ax.plot(dcf.lags_days, dcf.correlation, color="#0b7285", lw=1.3)
        ax.axvline(dcf.lag_at_max, color="#e67700", ls="--", label=f"lag@max={dcf.lag_at_max:.1f} d")
        ax.axhline(0.0, color="black", lw=0.6)
        finite = dcf.correlation[np.isfinite(dcf.correlation)]
        if finite.size:
            ax.set_ylim(float(np.nanmin(finite)) - 0.1, float(np.nanmax(finite)) + 0.1)
        ax.set_xlabel("Lag [days]")
        ax.set_ylabel("DCF")
        ax.set_title(f"Discrete cross-correlation (max={dcf.max_correlation:.2f})")
        ax.grid(True, alpha=0.25)
        ax.legend(loc="best", fontsize=8)
