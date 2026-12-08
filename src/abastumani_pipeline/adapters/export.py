"""CSV / Parquet exporters for cleaned series and activity catalogs."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from abastumani_pipeline.domain.models import ActivityEvent, PipelineResult, TimeSeries


@dataclass(slots=True)
class TabularCatalogExporter:
    """Persists analysis products in tabular formats."""

    write_parquet: bool = True

    def export(self, result: PipelineResult, output_dir: Path) -> dict[str, Path]:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        paths: dict[str, Path] = {}

        series_df = self._series_frame(result.cleaned)
        series_csv = output_dir / "cleaned_series.csv"
        series_df.to_csv(series_csv, index=False)
        paths["cleaned_series_csv"] = series_csv
        if self.write_parquet:
            series_parquet = output_dir / "cleaned_series.parquet"
            series_df.to_parquet(series_parquet, index=False)
            paths["cleaned_series_parquet"] = series_parquet

        events_df = self._events_frame(result.events)
        events_csv = output_dir / "activity_catalog.csv"
        events_df.to_csv(events_csv, index=False)
        paths["activity_catalog_csv"] = events_csv
        if self.write_parquet:
            events_parquet = output_dir / "activity_catalog.parquet"
            events_df.to_parquet(events_parquet, index=False)
            paths["activity_catalog_parquet"] = events_parquet

        summary = output_dir / "summary.txt"
        summary.write_text(self._summary_text(result), encoding="utf-8")
        paths["summary"] = summary
        return paths

    @staticmethod
    def _series_frame(series: TimeSeries) -> pd.DataFrame:
        data = {
            "mjd": series.time_mjd,
            "value": series.values,
        }
        if series.uncertainties is not None:
            data["uncertainty"] = series.uncertainties
        return pd.DataFrame(data)

    @staticmethod
    def _events_frame(events: tuple[ActivityEvent, ...]) -> pd.DataFrame:
        rows = [
            {
                "event_id": event.event_id,
                "t_start_mjd": event.t_start_mjd,
                "t_stop_mjd": event.t_stop_mjd,
                "t_peak_mjd": event.t_peak_mjd,
                "peak_value": event.peak_value,
                "baseline": event.baseline,
                "amplitude": event.amplitude,
                "rise_days": event.rise_days,
                "decay_days": event.decay_days,
                "duration_days": event.duration_days,
                "n_points": event.n_points,
            }
            for event in events
        ]
        return pd.DataFrame(rows)

    @staticmethod
    def _summary_text(result: PipelineResult) -> str:
        pg = result.periodogram
        lines = [
            f"label: {result.cleaned.label}",
            f"n_raw: {len(result.series)}",
            f"n_cleaned: {len(result.cleaned)}",
            f"rejected_points: {result.rejected_points}",
            f"n_events: {len(result.events)}",
            f"peak_period_days: {pg.peak_period_days:.6f}",
            f"peak_fap: {pg.false_alarm_probability:.6e}",
        ]
        if result.cross_correlation is not None:
            dcf = result.cross_correlation
            lines.append(f"dcf_lag_at_max_days: {dcf.lag_at_max:.3f}")
            lines.append(f"dcf_max_correlation: {dcf.max_correlation:.3f}")
        return "\n".join(lines) + "\n"
